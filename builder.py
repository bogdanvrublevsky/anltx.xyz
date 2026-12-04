import html
import http.server
import json
import posixpath
import re
import shutil
import sys
import threading
import time
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

from knowledge import Generated, Site, scaffold
from lint import lint
from markup import BuildError

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PAGES = SRC / "pages"
ASSETS = SRC / "assets"
INCLUDES = SRC / "includes"
TEMPLATES = SRC / "templates"
OUT = ROOT / "build"
TMP = ROOT / "tmp_build"
CONFIG = ROOT / "builder.config.json"

ATTRIBUTES = r"""((?:\s+[\w-]+\s*=\s*(?:"[^"]*"|'[^']*'))*)"""
INCLUDE = re.compile(r"""<builder\.include\s+(['"])([\w./-]+)\1""" + ATTRIBUTES + r"\s*/>")
ATTRIBUTE = re.compile(r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
VAR = re.compile(r"""<builder\.var\s+(['"])([\w-]+)\1\s*/>""")
LEFTOVER = re.compile(r"</?builder\.[^>]*>")

META = re.compile(r"<builder\.meta" + ATTRIBUTES + r"\s*/>")
EACH = re.compile(r"""<builder\.each\s+(['"])([\w./-]+)\1""" + ATTRIBUTES + r"\s*>(.*?)</builder\.each>", re.S)
EACH_OPTIONS = {"sort", "limit"}

ASSET = re.compile(r"<builder\.asset" + ATTRIBUTES + r"\s*/>")
HEAD_END = re.compile(r"</head>")
ASSET_TAGS = {
    "style": '<link rel="stylesheet" href="/{src}">',
    "script": '<script src="/{src}" defer></script>',
}

USE = re.compile(r"""<builder\.template\s+(['"])([\w./-]+)\1\s*/>""")
SLOT = re.compile(r"<builder\.template\.([\w-]+)>(.*?)</builder\.template\.\1>", re.S)
PLACEHOLDER = re.compile(r"<builder\.template\.([\w-]+)\s*/>")

CODE_BLOCK = re.compile(r"""(<code\b[^>]*\bclass=["'](?:[^"']*\s)?language-([\w-]+)(?:\s[^"']*)?["'][^>]*>)(.*?)(</code>)""", re.S)

CODE_CLASSES = {
    "keyword": "hljs-keyword",
    "function": "hljs-built_in",
    "string": "hljs-string",
    "number": "hljs-number",
    "comment": "hljs-comment",
    "operator": "hljs-operator",
}

SQL_KEYWORDS = {
    "ADD", "ALL", "ALTER", "AND", "ANY", "AS", "ASC", "BETWEEN", "BY", "CASE", "CAST", "CHECK",
    "COLUMN", "CONSTRAINT", "CREATE", "CROSS", "CURRENT_DATE", "CURRENT_TIMESTAMP", "DATABASE",
    "DEFAULT", "DELETE", "DESC", "DISTINCT", "DROP", "ELSE", "END", "EXCEPT", "EXISTS", "FALSE",
    "FETCH", "FILTER", "FIRST", "FOLLOWING", "FOREIGN", "FROM", "FULL", "GROUP", "HAVING", "IF",
    "ILIKE", "IN", "INDEX", "INNER", "INSERT", "INTERSECT", "INTERVAL", "INTO", "IS", "JOIN", "KEY",
    "LAST", "LATERAL", "LEFT", "LIKE", "LIMIT", "NOT", "NULL", "NULLS", "OFFSET", "ON", "OR", "ORDER",
    "OUTER", "OVER", "PARTITION", "PRECEDING", "PRIMARY", "RANGE", "RECURSIVE", "REFERENCES",
    "RETURNING", "RIGHT", "ROW", "ROWS", "SELECT", "SET", "TABLE", "THEN", "TRUE", "UNBOUNDED",
    "UNION", "UNIQUE", "UPDATE", "USING", "VALUES", "VIEW", "WHEN", "WHERE", "WINDOW", "WITH",
}

SQL = re.compile(
    r"""(?P<comment>--[^\n]*|/\*.*?\*/)"""
    r"""|(?P<string>'(?:[^']|'')*')"""
    r"""|(?P<number>\b\d+(?:\.\d+)?\b)"""
    r"""|(?P<word>[A-Za-z_][\w$]*)(?P<call>\s*\()?"""
    r"""|(?P<operator><>|!=|<=|>=|\|\||::|[=<>+\-*/%])""",
    re.S,
)

LINK = re.compile(r"""<[a-zA-Z][^<>]*?\s(?:href|src)\s*=\s*(["'])(.*?)\1""", re.S)
EXTERNAL = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//|#")

VERSION = "/__builder/version"
RELOAD_SCRIPT = (
    "<script>(function(){var seen=null;setInterval(function(){"
    'fetch("' + VERSION + '").then(function(r){return r.text()}).then(function(v){'
    "if(seen===null){seen=v}else if(seen!==v){location.reload()}"
    "}).catch(function(){})},700)})()</script>"
)
ERROR_PAGE = (
    '<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Build error</title></head>'
    '<body style="margin:0;padding:32px;background:#1b1b1b;color:#f2f2f2;font-family:monospace">'
    '<h1 style="font-size:18px;color:#ff6b6b">Build error</h1>'
    '<pre style="white-space:pre-wrap;font-size:15px">{message}</pre></body></html>'
)


@dataclass
class Page:
    path: Path
    rel: Path
    target: Path
    origin: str
    url: str
    html: str = ""
    variables: dict = field(default_factory=dict)
    assets: list = field(default_factory=list)


def load_config(path):
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise BuildError(f"{path.name} is not valid json: {error}")
    if not isinstance(data, dict) or not all(isinstance(key, str) and isinstance(value, str) for key, value in data.items()):
        raise BuildError(f"{path.name} must be an object with string values")
    bad = sorted(key for key in data if not re.fullmatch(r"[\w-]+", key))
    if bad:
        raise BuildError(f"{path.name} has invalid key(s): {', '.join(bad)}")
    return data


def attributes(source):
    return {m.group(1): m.group(2) if m.group(2) is not None else m.group(3) for m in ATTRIBUTE.finditer(source)}


def substitute(markup, variables, origin):
    def var(match):
        name = match.group(2)
        if name not in variables:
            raise BuildError(f"var '{name}' is not defined for {origin}")
        return variables[name]

    return VAR.sub(var, markup)


def expand_includes(markup, includes, stack, shared):
    def include(match):
        name = match.group(2)
        origin = f"includes/{name}.html"
        if name in stack:
            raise BuildError(f"cyclic include: {' -> '.join(stack + [name])}")
        path = includes / f"{name}.html"
        if not path.is_file():
            raise BuildError(f"include not found: {origin} (from {stack[-1]})")
        body = path.read_text(encoding="utf-8")
        variables = attributes(match.group(3))
        unused = sorted(variables.keys() - {m.group(2) for m in VAR.finditer(body)})
        if unused:
            raise BuildError(f"{origin} does not use var(s) passed from {stack[-1]}: {', '.join(unused)}")
        body = substitute(body, {**shared, **variables}, origin)
        return expand_includes(body, includes, stack + [name], shared)

    return INCLUDE.sub(include, markup)


def render(markup, variables, includes, origin, shared):
    markup = expand_includes(substitute(markup, variables, origin), includes, [origin], shared)
    leftover = LEFTOVER.search(markup)
    if leftover:
        raise BuildError(f"unknown tag {leftover.group(0)} in {origin}")
    return markup


def read_meta(markup, origin):
    found = META.findall(markup)
    if len(found) > 1:
        raise BuildError(f"more than one builder.meta in {origin}")
    return META.sub("", markup), attributes(found[0]) if found else {}


def collection_items(name, options, pages, directory, origin):
    if not (directory / name).is_dir():
        raise BuildError(f"collection '{name}' not found: pages/{name}/ (from {origin})")
    unknown = sorted(options.keys() - EACH_OPTIONS)
    if unknown:
        raise BuildError(f"unknown option(s) of builder.each in {origin}: {', '.join(unknown)}")
    found = [page for page in pages if page.target.parent.parent.as_posix() == name]
    sort = options.get("sort")
    if sort:
        key = sort.lstrip("-")
        for page in found:
            if key not in page.variables:
                raise BuildError(f"{page.origin} has no '{key}' in builder.meta, collection '{name}' is sorted by it (from {origin})")
        found.sort(key=lambda page: page.variables[key], reverse=sort.startswith("-"))
    limit = options.get("limit")
    if limit is not None:
        if not limit.isdigit():
            raise BuildError(f"limit of builder.each must be a number in {origin}")
        found = found[: int(limit)]
    return found


def expand_collections(markup, pages, directory, origin):
    def each(match):
        name = match.group(2).strip("/")
        found = collection_items(name, attributes(match.group(3)), pages, directory, origin)
        return "".join(substitute(match.group(4), page.variables, f"{page.origin} (listed in {origin})") for page in found)

    return EACH.sub(each, markup)


def read_assets(markup, origin):
    found = []
    for match in ASSET.finditer(markup):
        options = attributes(match.group(1))
        unknown = sorted(options.keys() - {"type", "src"})
        if unknown:
            raise BuildError(f"unknown attribute(s) of builder.asset in {origin}: {', '.join(unknown)}")
        kind, src = options.get("type"), options.get("src")
        if kind not in ASSET_TAGS:
            raise BuildError(f"builder.asset in {origin} needs type: {', '.join(sorted(ASSET_TAGS))}")
        if not src:
            raise BuildError(f"builder.asset in {origin} needs src")
        asset = (kind, src.lstrip("/"))
        if asset not in found:
            found.append(asset)
    return ASSET.sub("", markup), found


def inject_assets(markup, assets, origin):
    if not assets:
        return markup
    if not HEAD_END.search(markup):
        raise BuildError(f"{origin} uses builder.asset but has no head")
    tags = "".join(f"    {ASSET_TAGS[kind].format(src=src)}\n" for kind, src in assets)
    return HEAD_END.sub(lambda _: tags + "</head>", markup, count=1)


def slots_of(markup, origin):
    slots = {}
    for match in SLOT.finditer(markup):
        name = match.group(1)
        if name in slots:
            raise BuildError(f"slot '{name}' filled twice in {origin}")
        slots[name] = match.group(2).strip()
    return slots


def apply_template(markup, templates, origin):
    uses = USE.findall(markup)
    if not uses:
        return markup
    if len(uses) > 1:
        raise BuildError(f"more than one template in {origin}")
    name = uses[0][1]
    path = templates / f"{name}.html"
    if not path.is_file():
        raise BuildError(f"template not found: templates/{name}.html (from {origin})")
    template = path.read_text(encoding="utf-8")
    slots = slots_of(markup, origin)
    outside = SLOT.sub("", USE.sub("", markup)).strip()
    if outside:
        raise BuildError(f"content outside slots in {origin}: {outside.splitlines()[0][:60]}")
    placeholders = set(PLACEHOLDER.findall(template))
    missing = sorted(placeholders - slots.keys())
    if missing:
        raise BuildError(f"{origin} does not fill slot(s) of templates/{name}.html: {', '.join(missing)}")
    unknown = sorted(slots.keys() - placeholders)
    if unknown:
        raise BuildError(f"{origin} fills slot(s) missing in templates/{name}.html: {', '.join(unknown)}")
    return PLACEHOLDER.sub(lambda match: slots[match.group(1)], template)


def classify_sql(match):
    kind = match.lastgroup
    if kind in ("word", "call"):
        word = match.group("word")
        if word.upper() in SQL_KEYWORDS:
            return "keyword", word
        return ("function" if match.group("call") else None), word
    return kind, match.group()


PYTHON_KEYWORDS = {
    "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class", "continue", "def",
    "del", "elif", "else", "except", "finally", "for", "from", "global", "if", "import", "in", "is",
    "lambda", "nonlocal", "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
}

PYTHON = re.compile(
    r"(?P<comment>#[^\n]*)"
    r"|(?P<string>[rbfuRBFU]{0,2}(?:\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'))"
    r"|(?P<number>\b\d+(?:\.\d+)?(?:e-?\d+)?\b)"
    r"|(?P<word>[A-Za-z_]\w*)(?P<call>\s*\()?"
    r"|(?P<operator>==|!=|<=|>=|\*\*|//|[=<>+\-*/%@])",
)


def classify_python(match):
    kind = match.lastgroup
    if kind in ("word", "call"):
        word = match.group("word")
        if word in PYTHON_KEYWORDS:
            return "keyword", word
        return ("function" if match.group("call") else None), word
    return kind, match.group()


LANGUAGES = {
    "sql": (SQL, classify_sql),
    "clickhouse": (SQL, classify_sql),
    "sql-template": (SQL, classify_sql),
    "python": (PYTHON, classify_python),
    "text": None,
    "bash": None,
}


def escape(text):
    return html.escape(text, quote=False)


def tokenize(code, pattern, classify):
    result = []
    position = 0
    for match in pattern.finditer(code):
        kind, text = classify(match)
        result.append(escape(code[position:match.start()]))
        result.append(f'<span class="{CODE_CLASSES[kind]}">{escape(text)}</span>' if kind else escape(text))
        position = match.start() + len(text)
    result.append(escape(code[position:]))
    return "".join(result)


def highlight(markup, origin):
    def block(match):
        name = match.group(2)
        if name not in LANGUAGES:
            raise BuildError(f"unknown code language '{name}' in {origin}, known: {', '.join(sorted(LANGUAGES))}")
        language = LANGUAGES[name]
        if language is None:
            return match.group(0)
        code = html.unescape(match.group(3))
        return match.group(1) + tokenize(code, *language) + match.group(4)

    return CODE_BLOCK.sub(block, markup)


def resolve_link(link, url):
    link = link.strip()
    if not link or EXTERNAL.match(link):
        return None
    path = link.split("#")[0].split("?")[0]
    if not path:
        return None
    base = url if url.endswith("/") else posixpath.dirname(url)
    return posixpath.normpath(posixpath.join(base, path)).lstrip("/")


def link_exists(path, produced):
    return path in produced or posixpath.join(path, "index.html") in produced


def check_links(rendered, produced):
    broken = {}
    for page, markup in rendered:
        for match in LINK.finditer(markup):
            link = match.group(2)
            path = resolve_link(link, page.url)
            if path is not None and not link_exists(path, produced):
                origins = broken.setdefault(link, [])
                if page.origin not in origins:
                    origins.append(page.origin)
    warnings = []
    for link, origins in sorted(broken.items()):
        more = f" (+{len(origins) - 1} more)" if len(origins) > 1 else ""
        warnings.append(f"broken link {link} in {origins[0]}{more}")
    return warnings


def files(directory):
    return sorted(p for p in directory.rglob("*") if p.is_file()) if directory.is_dir() else []


def target_of(rel):
    if rel.stem == "index" or rel.as_posix() == "404.html":
        return rel
    return rel.with_suffix("") / "index.html"


def url_of(target):
    path = target.as_posix()
    if path == "index.html":
        return "/"
    if path.endswith("/index.html"):
        return "/" + path[: -len("index.html")]
    return "/" + path


def collect_pages(directory):
    targets = {}
    for path in files(directory):
        rel = path.relative_to(directory)
        if rel.suffix != ".html":
            raise BuildError(f"pages/{rel.as_posix()} is not a page, move it to assets/")
        target = target_of(rel)
        if target in targets:
            raise BuildError(f"url conflict {url_of(target)}: {targets[target].origin} and pages/{rel.as_posix()}")
        targets[target] = Page(path, rel, target, f"pages/{rel.as_posix()}", url_of(target))
    return list(targets.values())


def collect_assets(directory, pages):
    taken = {page.target: page.origin for page in pages}
    assets = []
    for path in files(directory):
        rel = path.relative_to(directory)
        if rel in taken:
            raise BuildError(f"path conflict {url_of(rel)}: {taken[rel]} and assets/{rel.as_posix()}")
        assets.append((path, rel))
    return assets


def copy_file(path, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination)


def write_page(markup, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(markup, encoding="utf-8")


def persist(action):
    for delay in (0.1, 0.3, 1.0, 2.0, None):
        try:
            return action()
        except OSError:
            if delay is None:
                raise
            time.sleep(delay)


def clean(directory):
    if directory.exists():
        persist(lambda: shutil.rmtree(directory) if directory.exists() else None)


def replace(source, destination):
    def swap():
        clean(destination)
        source.rename(destination)
    persist(swap)


VERBOSE = False


class State:
    version = 0
    error = None


def attempt(build_site, state):
    try:
        build_site()
        state.error = None
    except (BuildError, OSError) as error:
        state.error = str(error)
        print(f"error: {error}", file=sys.stderr, flush=True)
    state.version += 1


def snapshot(directory):
    return {p: p.stat().st_mtime for p in files(directory)}


def watch(build_site, state, directory):
    seen = snapshot(directory)
    while True:
        time.sleep(0.5)
        current = snapshot(directory)
        if current != seen:
            seen = current
            attempt(build_site, state)


def inject_reload(markup):
    position = markup.rfind("</body>")
    if position == -1:
        return markup + RELOAD_SCRIPT
    return markup[:position] + RELOAD_SCRIPT + markup[position:]


class Handler(http.server.SimpleHTTPRequestHandler):
    state = None
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".js": "text/javascript", ".data": "application/octet-stream"}

    def respond(self, status, content, kind="text/html"):
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = self.path.split("?")[0].split("#")[0]
        if route == VERSION:
            self.respond(200, str(self.state.version), "text/plain")
            return
        path = Path(self.translate_path(self.path))
        if path.is_dir():
            if not route.endswith("/"):
                super().do_GET()
                return
            path = path / "index.html"
        if self.state.error and path.suffix in ("", ".html"):
            self.respond(500, inject_reload(ERROR_PAGE.format(message=html.escape(self.state.error))))
        elif path.is_file() and path.suffix == ".html":
            self.respond(200, inject_reload(path.read_text(encoding="utf-8")))
        else:
            super().do_GET()

    def log_message(self, format, *args):
        if VERSION not in str(args[0] if args else ""):
            super().log_message(format, *args)


def serve(build_site, source, output, port):
    state = State()
    Handler.state = state
    attempt(build_site, state)
    threading.Thread(target=watch, args=(build_site, state, source), daemon=True).start()
    handler = partial(Handler, directory=str(output))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"serving http://127.0.0.1:{port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def generated_pages(site, shared, taken):
    pages = []
    for item in site.pages():
        if item.target in taken:
            raise BuildError(f"url conflict {item.url}: {taken[item.target]} and {item.origin}")
        taken[item.target] = item.origin
        variables = {**shared, **item.variables, "url": item.url}
        pages.append(Page(item.path, item.target, item.target, item.origin, item.url, item.html, variables, item.assets))
    return pages


def build():
    config = load_config(CONFIG)
    site = Site(SRC, config)
    shared = {**config, **site.globals()}
    entries = collect_pages(PAGES)
    for page in entries:
        page.html, meta = read_meta(page.path.read_text(encoding="utf-8"), page.origin)
        page.html, page.assets = read_assets(page.html, page.origin)
        page.variables = {**shared, **meta, "url": page.url}
    entries += generated_pages(site, shared, {page.target: page.origin for page in entries})
    assets = collect_assets(ASSETS, entries)
    clean(TMP)
    rendered = []
    for page in entries:
        markup = apply_template(page.html, TEMPLATES, page.origin)
        markup = expand_collections(markup, entries, PAGES, page.origin)
        markup = render(markup, page.variables, INCLUDES, page.origin, config)
        markup = inject_assets(markup, page.assets, page.origin)
        markup = highlight(markup, page.origin)
        write_page(markup, TMP / page.target)
        rendered.append((page, markup))
    for path, rel in assets:
        copy_file(path, TMP / rel)
    extra = site.files(page.url for page in entries if page.target.as_posix() != "404.html")
    for name, text in extra.items():
        write_page(text, TMP / name)
    produced = {page.target.as_posix() for page in entries} | {rel.as_posix() for _, rel in assets} | set(extra)
    warnings = site.warnings + check_links(rendered, produced)
    replace(TMP, OUT)
    if VERBOSE:
        for url in sorted(page.url for page in entries):
            print(f"  {url}")
    for warning in warnings:
        print(f"warning: {warning}")
    print(f"built {len(entries)} page(s) -> {OUT.relative_to(ROOT)}/", flush=True)


USAGE = """usage:
  python builder.py                 build the site into build/
  python builder.py serve [port]    build, watch src/ and serve with live reload
  python builder.py plan            coverage by section and the most wanted planned pages
  python builder.py review          review status of written pages and the queues to check and to read
  python builder.py lint [id ...]   run the Python of every page and check typography; exits 1 on findings
  python builder.py new <id> [type] create content/<id>.md from a scaffold (type: reference by default)"""


def main(args):
    global VERBOSE
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args[:1] == ["serve"]:
            serve(build, SRC, OUT, int(args[1]) if len(args) > 1 else 8080)
        elif args[:1] == ["plan"]:
            print(Site(SRC, load_config(CONFIG)).plan())
        elif args[:1] == ["review"]:
            print(Site(SRC, load_config(CONFIG)).review())
        elif args[:1] == ["lint"]:
            findings, notes, checked = lint(SRC / "content", args[1:])
            for finding in findings:
                print(finding)
            for note in notes:
                print(f"note: {note}")
            print(f"linted {checked} page(s), {len(findings)} finding(s)")
            if findings:
                sys.exit(1)
        elif args[:1] == ["new"] and len(args) in (2, 3):
            path = scaffold(SRC, args[1], args[2] if len(args) == 3 else "reference")
            print(f"created {path.relative_to(ROOT)}")
        elif args[:1] in (["-v"], []):
            VERBOSE = bool(args)
            build()
        else:
            print(USAGE)
    except BuildError as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    main(sys.argv[1:])
