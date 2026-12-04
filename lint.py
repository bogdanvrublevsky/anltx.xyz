import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from markup import BuildError, CODE_SPAN, FENCE, HTML_BLOCK, INLINE_MATH, LINK, WIKI, frontmatter

TIMEOUT = 300
DATABASE = "ANLTX_DATABASE_URL"
LOCAL_DATABASE = "postgresql://anltx:anltx@127.0.0.1:5433/anltx"
PENDING = "42P01"
MARKER = re.compile(r"^[\s>]*(?:[-*+]|\d+[.)])\s")
URL = re.compile(r"https?://\S+")
MATH_DECIMAL = re.compile(r"\d\.\d")
PROSE = {
    "десятичная точка, в тексте нужна запятая": re.compile(r"(?<![\w.])\d+\.\d+(?![\w.])"),
    "прямые кавычки, нужны «ёлочки»": re.compile(r"\""),
    "английские кавычки, нужны «ёлочки»": re.compile("[“”„]"),
    "дефис вместо тире": re.compile(r"(?<=[^\s>])\s-{1,2}\s"),
    "слово повторяется подряд": re.compile(r"(?i)(?<!\w)(\w+)\s+\1(?!\w)"),
    "кириллица и латиница в одном слове": re.compile(r"\b(?=\w*[а-яё])(?=\w*[a-z])\w+\b", re.I),
    "незакрытая пометка": re.compile(r"\b(?:TODO|FIXME|TBD|XXX)\b"),
}


def split(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    _, body = frontmatter(text, str(path))
    return body, text.count("\n") - body.count("\n")


def excerpt(text, match):
    return text[max(0, match.start() - 30): match.end() + 30].strip()


def typography(body, offset):
    found = []
    fence = math = html = False
    for number, line in enumerate(body.split("\n"), start=offset + 1):
        opened = FENCE.match(line)
        if fence:
            if opened and line.strip().startswith(fence):
                fence = False
            continue
        if opened:
            fence = opened.group(1)
            continue
        if line.strip() == "$$":
            math = not math
            continue
        if math:
            if MATH_DECIMAL.search(line):
                found.append((number, "десятичная точка в формуле, пишите 0{,}05", line.strip()))
            continue
        if html:
            html = bool(line.strip())
            continue
        if HTML_BLOCK.match(line):
            html = True
            continue
        text = CODE_SPAN.sub(" ", MARKER.sub(" ", line))
        for formula in INLINE_MATH.finditer(text):
            if MATH_DECIMAL.search(formula.group(1)):
                found.append((number, "десятичная точка в формуле, пишите 0{,}05", formula.group(0)))
        text = INLINE_MATH.sub(" ", text)
        text = LINK.sub(lambda link: link.group(1), text)
        text = URL.sub(" ", WIKI.sub(" ", text))
        for rule, pattern in PROSE.items():
            for match in pattern.finditer(text):
                found.append((number, rule, excerpt(text, match)))
    return found


def code_blocks(body, language):
    blocks, current, fence = [], None, None
    for line in body.split("\n"):
        opened = FENCE.match(line)
        if fence:
            if opened and not opened.group(2) and line.strip().startswith(fence):
                if current is not None:
                    blocks.append("\n".join(current))
                fence, current = None, None
            elif current is not None:
                current.append(line)
            continue
        if opened:
            fence = opened.group(1)
            current = [] if opened.group(2) == language else None
    return blocks


def execute(code):
    environment = dict(os.environ, MPLBACKEND="Agg", PYTHONIOENCODING="utf-8")
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, encoding="utf-8", timeout=TIMEOUT, env=environment,
        )
    except subprocess.TimeoutExpired:
        return f"код не уложился в {TIMEOUT} с"
    if result.returncode:
        lines = result.stderr.strip().splitlines()
        return f"код падает: {lines[-1] if lines else result.returncode}"
    return None


def database():
    url = os.environ.get(DATABASE)
    try:
        import psycopg
        with psycopg.connect(url or LOCAL_DATABASE, connect_timeout=3):
            pass
    except Exception as error:
        if url:
            raise BuildError(f"cannot reach Postgres at {DATABASE}: {error}")
        return None
    return url or LOCAL_DATABASE


def query(url, code):
    import psycopg
    with psycopg.connect(url) as connection:
        connection.execute("SET statement_timeout = '30s'")
        try:
            connection.execute(code)
        except psycopg.Error as error:
            return error.sqlstate, (error.diag.message_primary or str(error)).strip()
        finally:
            connection.rollback()
    return None


def check(path, origin, url):
    body, offset = split(path)
    findings = [f"{origin}:{number}: {rule}: {text}" for number, rule, text in typography(body, offset)]
    pending = 0
    blocks = code_blocks(body, "python")
    if blocks:
        error = execute("\n\n".join(blocks))
        if error:
            findings.append(f"{origin}: {error}")
    if url:
        for number, code in enumerate(code_blocks(body, "sql"), start=1):
            failure = query(url, code)
            if failure and failure[0] == PENDING:
                pending += 1
            elif failure:
                findings.append(f"{origin}: SQL-блок {number} падает: {failure[1]}")
    return findings, pending


def lint(content, identifiers):
    paths = sorted(content.rglob("*.md"))
    if identifiers:
        wanted = {content / f"{identifier}.md" for identifier in identifiers}
        missing = sorted(path for path in wanted if not path.is_file())
        if missing:
            raise BuildError(f"no such page: {', '.join(path.relative_to(content.parent).as_posix() for path in missing)}")
        paths = [path for path in paths if path in wanted]
    origins = [f"content/{path.relative_to(content).as_posix()}" for path in paths]
    url = database()
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        results = list(pool.map(check, paths, origins, [url] * len(paths)))
    findings = [finding for found, _ in results for finding in found]
    notes = []
    if not url:
        notes.append(f"SQL skipped: no Postgres at {LOCAL_DATABASE}, start it with 'docker compose up -d' or set {DATABASE}")
    pending = sum(count for _, count in results)
    if pending:
        notes.append(f"{pending} SQL block(s) query tables that are not in the database yet")
    return findings, notes, len(paths)
