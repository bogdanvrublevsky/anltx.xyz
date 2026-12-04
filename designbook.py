import base64
import html
import mimetypes
import re
import sys
from pathlib import Path

import builder
from knowledge import Site
from markup import CALLOUTS, BuildError, markdown

ROOT = builder.ROOT
DESIGN = ROOT / "design"
TEMPLATE = DESIGN / "book.html"
CHROME = DESIGN / "book.css"
SAMPLE = DESIGN / "sample.md"
OUT = DESIGN / "design-book.html"
CSS = builder.ASSETS / "css"
MAIN = CSS / "main.css"
SCRIPTS = ("math.js", "diagram.js", "stats.js", "mean-median.js")
INLINE_LIMIT = 100_000
DARK = "@media (prefers-color-scheme: dark)"

SPECIMEN = re.compile(r"<book\.specimen" + builder.ATTRIBUTES + r"\s*>(.*?)</book\.specimen>", re.S)
SECTION = re.compile(r'<h2 class="db-title" id="([\w-]+)">(.*?)</h2>')
CLASS_ATTR = re.compile(r'class="([^"]*)"')
SELECTOR_CLASS = re.compile(r"\.(-?[_a-zA-Z][\w-]*)")
VAR_REF = re.compile(r"var\((--[\w-]+)(?:,\s*([^)]*))?\)")
CSS_URL = re.compile(r"""url\((['"]?)/([\w./-]+)\1\)""")
SRC_URL = re.compile(r'(\ssrc=")/([\w./-]+)"')
HREF_URL = re.compile(r'(\shref=")/(?!/)')
FRAGMENT = re.compile(r"(<header class=\"site-header\">.*?</header>)", re.S)
FOOTER = re.compile(r"(<footer class=\"site-footer\">.*?</footer>)", re.S)

GROUPS = (
    ("--c-", "Базовая палитра", "Сырые цвета бренда. Напрямую в компонентах почти не используются, только через семантические токены."),
    ("--color-", "Семантические цвета", "Роли: фон, текст, ссылки, линии, статусы, графики. Переопределяются в тёмной теме."),
    ("--badge-", "Фоны бейджей типов страниц", "По одному на тип из vocabulary.json."),
    ("--map-", "Фоны карточек карты разделов", "Темы, практика, подборки."),
)


def strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css):
    found = []
    position = 0
    while True:
        brace = css.find("{", position)
        if brace == -1:
            return found
        prelude = css[position:brace]
        if ";" in prelude:
            prelude = prelude.rsplit(";", 1)[1]
        depth, index = 1, brace + 1
        while depth:
            if index >= len(css):
                raise BuildError(f"unbalanced braces in {MAIN.name}")
            depth += {"{": 1, "}": -1}.get(css[index], 0)
            index += 1
        found.append((" ".join(prelude.split()), css[brace + 1:index - 1]))
        position = index


def declarations(body):
    result = {}
    for part in body.split(";"):
        key, _, value = part.partition(":")
        if value.strip():
            result[key.strip()] = " ".join(value.split())
    return result


def flatten(top):
    for prelude, body in top:
        if prelude.startswith("@media") or prelude.startswith("@supports"):
            for inner, inner_body in rules(body):
                yield prelude, inner, inner_body
        elif not prelude.startswith("@"):
            yield None, prelude, body


def resolve(value, scope, depth=0):
    if depth > 10:
        return value
    def swap(match):
        name, fallback = match.group(1), match.group(2)
        if name in scope:
            return resolve(scope[name], scope, depth + 1)
        return fallback or match.group(0)
    return VAR_REF.sub(swap, value)


def is_color(value):
    return bool(re.fullmatch(r"#[0-9a-fA-F]{3,8}|rgba?\(.*\)|hsla?\(.*\)|transparent", value))


def scoped(prelude, theme):
    parts = []
    for selector in prelude.split(","):
        selector = selector.strip()
        root = f':root[data-theme="{theme}"]'
        parts.append(root if selector == ":root" else f"{root} {selector}")
    return ", ".join(parts)


def theme_css(top):
    base = {}
    for media, prelude, body in flatten(top):
        if media is None:
            base.setdefault(prelude, {}).update(declarations(body))
    light, dark = [], []
    for prelude, body in top:
        if prelude != DARK:
            continue
        for inner, inner_body in rules(body):
            values = declarations(inner_body)
            dark.append(f"{scoped(inner, 'dark')} {{ {'; '.join(f'{k}: {v}' for k, v in values.items())}; }}")
            original = {key: base.get(inner, {}).get(key) for key in values}
            if inner == ":root":
                original["color-scheme"] = "light"
            original = {key: value for key, value in original.items() if value is not None}
            if original:
                light.append(f"{scoped(inner, 'light')} {{ {'; '.join(f'{k}: {v}' for k, v in original.items())}; }}")
    return "\n".join(light + dark)


def tokens(top):
    light, dark = {}, {}
    for prelude, body in top:
        if prelude == ":root":
            light.update(declarations(body))
        elif prelude == DARK:
            for inner, inner_body in rules(body):
                if inner == ":root":
                    dark.update(declarations(inner_body))
    dark.pop("color-scheme", None)
    return light, dark


def chip(value):
    return f'<span class="db-chip" style="background:{html.escape(value)}"></span>'


def swatch(name, light, dark):
    light_value = resolve(light[name], light)
    dark_scope = {**light, **dark}
    dark_value = resolve(dark_scope[name], dark_scope)
    raw = html.escape(light[name])
    raw_dark = html.escape(dark[name]) if name in dark else "—"
    return (
        f'<div class="db-swatch"><span class="db-swatch__live" style="background:var({name})"></span>'
        f'<div class="db-swatch__info"><code class="db-swatch__name">{name}</code>'
        f'<span class="db-swatch__row">{chip(light_value)}<span>светлая</span><code>{raw}</code></span>'
        f'<span class="db-swatch__row">{chip(dark_value)}<span>тёмная</span><code>{raw_dark}</code></span>'
        f"</div></div>"
    )


def color_tokens(light, dark):
    blocks = []
    for prefix, title, text in GROUPS:
        names = [name for name in light if name.startswith(prefix) and is_color(resolve(light[name], light))]
        if not names:
            continue
        cells = "".join(swatch(name, light, dark) for name in names)
        blocks.append(f'<h3 class="db-subtitle">{title}</h3><p class="db-note">{text}</p><div class="db-swatches">{cells}</div>')
    return "".join(blocks)


def px(value, light):
    resolved = resolve(value, light)
    match = re.fullmatch(r"([\d.]+)rem", resolved)
    if match:
        base = float(re.match(r"[\d.]+", light.get("--font-base", "16px")).group())
        return f"{float(match.group(1)) * base:g}px"
    return resolved


def spacing_tokens(light):
    rows = []
    for name, value in light.items():
        if name.startswith("--space-"):
            rows.append(
                f'<div class="db-scale__row"><code>{name}</code><span class="db-scale__value">{value}</span>'
                f'<span class="db-bar" style="width:var({name})"></span></div>'
            )
    return f'<div class="db-scale">{"".join(rows)}</div>'


def type_tokens(light):
    rows = []
    names = ["--font-base"] + [name for name in light if name.startswith("--text-")]
    for name in names:
        if name not in light:
            continue
        rows.append(
            f'<div class="db-type__row"><div class="db-type__meta"><code>{name}</code>'
            f'<span>{html.escape(light[name])} · {px(light[name], light)}</span></div>'
            f'<p class="db-type__sample" style="font-size:var({name})">Статистика простым языком</p></div>'
        )
    families = []
    for name in (n for n in light if n.startswith("--font-") and n != "--font-base"):
        families.append(
            f'<div class="db-family"><code>{name}</code><span class="db-note">{html.escape(light[name])}</span>'
            f'<p style="font-family:var({name})">Аа Бб Вв · Aa Bb Cc · 0123456789 · p-value ≤ 0,05</p>'
            f'<p style="font-family:var({name});font-weight:700">Аа Бб Вв · Aa Bb Cc · 0123456789 · bold</p></div>'
        )
    return f'<div class="db-type">{"".join(rows)}</div><div class="db-families">{"".join(families)}</div>'


def other_tokens(light, dark):
    known = {name for name in light if name.startswith(("--space-", "--text-", "--font-"))}
    for prefix, _, _ in GROUPS:
        known |= {name for name in light if name.startswith(prefix) and is_color(resolve(light[name], light))}
    rows = []
    for name, value in light.items():
        if name in known:
            continue
        demo = ""
        if name == "--radius":
            demo = f'<span class="db-demo-box" style="border-radius:var({name})"></span>'
        elif name == "--border":
            demo = f'<span class="db-demo-box" style="border:var({name});background:none"></span>'
        rows.append(
            f"<tr><td><code>{name}</code></td><td><code>{html.escape(value)}</code></td>"
            f"<td><code>{html.escape(dark.get(name, '—'))}</code></td><td>{demo}</td></tr>"
        )
    return (
        '<div class="table"><table><thead><tr><th>Токен</th><th>Светлая</th><th>Тёмная</th><th></th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def breakpoints(top):
    rows = []
    for prelude, body in top:
        if prelude.startswith("@media"):
            selectors = [inner for inner, _ in rules(body)]
            preview = ", ".join(html.escape(s) for s in selectors[:6]) + (" …" if len(selectors) > 6 else "")
            rows.append(f"<tr><td><code>{html.escape(prelude[7:])}</code></td><td>{len(selectors)}</td><td><code>{preview}</code></td></tr>")
    return (
        '<div class="table"><table><thead><tr><th>Условие</th><th>Правил</th><th>Селекторы</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def stylesheets():
    sources = [path for folder in (builder.INCLUDES, builder.PAGES, builder.TEMPLATES) for path in builder.files(folder)]
    rows = []
    for path in sorted(CSS.glob("*.css")):
        href = f"/css/{path.name}"
        users = sorted(source.relative_to(builder.SRC).as_posix() for source in sources if href in source.read_text(encoding="utf-8"))
        where = ", ".join(f"<code>{user}</code>" for user in users) if users else "<b>нигде не подключён</b>"
        covered = "эта книга" if path == MAIN else "—"
        lines = path.read_text(encoding="utf-8").count("\n") + 1
        rows.append(f"<tr><td><code>{path.name}</code></td><td>{lines}</td><td>{where}</td><td>{covered}</td></tr>")
    return (
        '<div class="table"><table><thead><tr><th>Файл</th><th>Строк</th><th>Подключён в</th><th>Описан</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def css_classes(top):
    found = {}
    for media, prelude, _ in flatten(top):
        if prelude.startswith("@"):
            continue
        for name in SELECTOR_CLASS.findall(re.sub(r"\[[^\]]*\]", "", prelude)):
            found.setdefault(name, set())
            if media:
                found[name].add(media[7:])
    return found


def classes_in(markup):
    return {name for value in CLASS_ATTR.findall(markup) for name in value.split()}


def specimens(markup):
    index = {}

    def specimen(match):
        options = builder.attributes(match.group(1))
        anchor, title = options["id"], options["title"]
        body = match.group(2).strip()
        used = sorted(classes_in(body))
        for name in used:
            index.setdefault(name, []).append((anchor, title))
        note = f'<p class="db-note">{options["note"]}</p>' if options.get("note") else ""
        stage = f' {options["stage"]}' if options.get("stage") else ""
        code = ""
        if options.get("code") != "no":
            code = f'<details class="db-code"><summary>HTML</summary><pre><code>{html.escape(body)}</code></pre></details>'
        tags = "".join(f"<code>.{name}</code>" for name in used if not name.startswith("db-"))
        return (
            f'<figure class="db-specimen" id="{anchor}"><figcaption class="db-specimen__head">'
            f'<a class="db-specimen__title" href="#{anchor}">{title}</a>{note}'
            f'<div class="db-specimen__classes">{tags}</div></figcaption>'
            f'<div class="db-stage{stage}">{body}</div>{code}</figure>'
        )

    return SPECIMEN.sub(specimen, markup), index


def class_index(defined, index):
    rows, missing = [], []
    for name in sorted(defined, key=lambda item: item.lstrip("-")):
        places = index.get(name, [])
        links = ", ".join(f'<a href="#{anchor}">{title}</a>' for anchor, title in dict.fromkeys(places)) or '<span class="db-missing">не показан</span>'
        media = ", ".join(f"<code>{html.escape(m)}</code>" for m in sorted(defined[name]))
        rows.append(f'<tr><td><code>.{name}</code></td><td>{links}</td><td>{media}</td></tr>')
        if not places:
            missing.append(name)
    table = (
        '<div class="table"><table><thead><tr><th>Класс</th><th>Где показан</th><th>Медиазапросы</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )
    return table, missing


def navigation(markup):
    items = "".join(f'<li><a href="#{anchor}">{title}</a></li>' for anchor, title in SECTION.findall(markup))
    return f'<ol class="db-nav__list">{items}</ol>'


def data_uri(path):
    kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def embed(text, pattern, domain, wrap):
    def swap(match):
        path = builder.ASSETS / match.group(2)
        if path.is_file() and path.stat().st_size <= INLINE_LIMIT:
            return wrap(match, data_uri(path))
        return wrap(match, f"{domain}/{match.group(2)}")
    return pattern.sub(swap, text)


def prose(site):
    text = SAMPLE.read_text(encoding="utf-8")
    callouts = "\n\n".join(f"> [!{kind}]\n> Блок `[!{kind}]` с заголовком по умолчанию «{title}»." for kind, title in CALLOUTS.items())
    text = text.replace("{{callouts}}", callouts)
    document = markdown(text, site.link, SAMPLE.name)
    return document.html, html.escape(text)


def header_footer():
    head = (builder.INCLUDES / "site-head.html").read_text(encoding="utf-8")
    foot = (builder.INCLUDES / "site-foot.html").read_text(encoding="utf-8")
    return FRAGMENT.search(head).group(1), FOOTER.search(foot).group(1)


def badges(site):
    types = "".join(f'<span class="badge badge--{key}">{label}</span>' for key, label in site.types.items())
    levels = "".join(f'<span class="badge badge--level">{label}</span>' for label in site.levels.values())
    return types, levels


def build_book():
    config = builder.load_config(builder.CONFIG)
    site = Site(builder.SRC, config)
    raw_css = MAIN.read_text(encoding="utf-8")
    top = rules(strip_comments(raw_css))
    light, dark = tokens(top)
    header, footer = header_footer()
    types, levels = badges(site)
    prose_html, prose_source = prose(site)
    domain = config.get("domain", "")
    variables = {
        "colors": color_tokens(light, dark),
        "spacing": spacing_tokens(light),
        "typography": type_tokens(light),
        "other-tokens": other_tokens(light, dark),
        "breakpoints": breakpoints(top),
        "stylesheets": stylesheets(),
        "site-header": header,
        "site-footer": footer,
        "type-badges": types,
        "level-badges": levels,
        "prose": prose_html,
        "prose-source": prose_source,
        "sections-map": site.sections_map(),
        "latest": site.latest_list(),
        "callout-kinds": ", ".join(f"<code>{kind}</code>" for kind in CALLOUTS),
    }
    shared = {**config, **site.globals()}
    markup = builder.render(TEMPLATE.read_text(encoding="utf-8"), {**shared, **variables}, builder.INCLUDES, "design/book.html", shared)
    markup, index = specimens(markup)
    defined = css_classes(top)
    table, missing = class_index(defined, index)
    shown = len(defined) - len(missing)
    markup = markup.replace("<book.class-index />", table)
    markup = markup.replace("<book.coverage />", f"{shown} из {len(defined)}")
    markup = markup.replace("<book.navigation />", navigation(markup))
    markup = builder.highlight(markup, "design/book.html")
    styles = embed(raw_css, CSS_URL, domain, lambda match, url: f"url('{url}')")
    styles += "\n" + theme_css(top) + "\n" + CHROME.read_text(encoding="utf-8")
    scripts = "\n".join(f"<script>{(builder.ASSETS / 'js' / name).read_text(encoding='utf-8')}</script>" for name in SCRIPTS)
    markup = markup.replace("<book.styles />", f"<style>\n{styles}\n</style>")
    markup = markup.replace("<book.scripts />", scripts)
    markup = embed(markup, SRC_URL, domain, lambda match, url: f'{match.group(1)}{url}"')
    markup = HREF_URL.sub(lambda match: f"{match.group(1)}{domain}/", markup)
    leftover = re.search(r"</?book\.[^>]*>", markup)
    if leftover:
        raise BuildError(f"unknown tag {leftover.group(0)} in design/book.html")
    OUT.write_text(markup, encoding="utf-8")
    for name in missing:
        print(f"warning: .{name} from {MAIN.name} is not shown in the design book")
    print(f"design book -> {OUT.relative_to(ROOT)} ({shown}/{len(defined)} classes shown)", flush=True)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        build_book()
    except BuildError as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    main()
