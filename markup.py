import html
import re
from dataclasses import dataclass, field


class BuildError(Exception):
    pass


FENCE = re.compile(r"^(```+|~~~+)\s*([\w+-]*)\s*$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
RULE = re.compile(r"^(?:-{3,}|\*{3,}|_{3,})\s*$")
BULLET = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TABLE_DIVIDER = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
HTML_BLOCK = re.compile(r"^\s*(?:<(?:[a-zA-Z][\w.-]*|/[a-zA-Z][\w.-]*)(?:[\s/>]|$)|<!--)")
CALLOUT = re.compile(r"^\[!(\w+)\]\s*(.*)$")

CODE_SPAN = re.compile(r"(`+)(.+?)\1", re.S)
INLINE_MATH = re.compile(r"(?<![\\\w$])\$(?=\S)(.+?)(?<=\S)\$(?![\w$])")
WIKI = re.compile(r"\[\[([\w/.-]+)(?:\|([^\]]+))?\]\]")
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
STRONG = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*")
EMPHASIS = re.compile(r"(?<![*\w])\*(?=\S)(.+?)(?<=\S)\*(?![*\w])")
STRIKE = re.compile(r"~~(?=\S)(.+?)(?<=\S)~~")
INLINE_TAG = re.compile(r"&lt;(/?(?:sub|sup|br|kbd|mark|small|abbr|span|wbr)\b[^<>]*?)&gt;")
HARD_BREAK = re.compile(r"(?:  |\\)\n")
PLACEHOLDER = "\x00{}\x00"
TOKEN = re.compile(r"\x00(\d+)\x00")

CALLOUTS = {
    "note": "Заметка",
    "tip": "Совет",
    "warning": "Осторожно",
    "example": "Пример",
    "definition": "Определение",
}


def escape(text):
    return html.escape(text, quote=False)


def attribute(text):
    return html.escape(text, quote=True)


def slugify(text):
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).lower().replace("ё", "е")
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[\s_-]+", "-", text).strip("-") or "section"


@dataclass
class Document:
    html: str = ""
    headings: list = field(default_factory=list)
    math: bool = False
    diagram: bool = False
    links: list = field(default_factory=list)


class Renderer:
    def __init__(self, resolve, origin):
        self.resolve = resolve
        self.origin = origin
        self.document = Document()
        self.ids = set()

    def unique_id(self, text):
        base = slugify(text)
        candidate, number = base, 2
        while candidate in self.ids:
            candidate = f"{base}-{number}"
            number += 1
        self.ids.add(candidate)
        return candidate

    def inline(self, text):
        stash = []

        def keep(value):
            stash.append(value)
            return PLACEHOLDER.format(len(stash) - 1)

        def code(match):
            return keep(f"<code>{escape(match.group(2).strip())}</code>")

        def math(match):
            self.document.math = True
            return keep(f'<span class="math">{escape(match.group(1))}</span>')

        def wiki(match):
            target, label = match.group(1), match.group(2)
            self.document.links.append(target)
            return keep(self.resolve(target, label and self.inline(label)))

        def image(match):
            return keep(f'<img src="{attribute(match.group(2))}" alt="{attribute(match.group(1))}" loading="lazy">')

        def link(match):
            label, href = match.group(1), match.group(2)
            extra = ' target="_blank" rel="noopener noreferrer"' if re.match(r"https?://", href) else ""
            return keep(f'<a href="{attribute(href)}"{extra}>{self.inline(label)}</a>')

        text = text.replace("\\$", keep("$")).replace("\\*", keep("*"))
        text = CODE_SPAN.sub(code, text)
        text = INLINE_MATH.sub(math, text)
        text = escape(text)
        text = WIKI.sub(wiki, text)
        text = IMAGE.sub(image, text)
        text = LINK.sub(link, text)
        text = STRONG.sub(r"<strong>\1</strong>", text)
        text = EMPHASIS.sub(r"<em>\1</em>", text)
        text = STRIKE.sub(r"<s>\1</s>", text)
        text = INLINE_TAG.sub(r"<\1>", text)
        text = HARD_BREAK.sub("<br>\n", text)
        while TOKEN.search(text):
            text = TOKEN.sub(lambda match: stash[int(match.group(1))], text)
        return text

    def starts_block(self, line):
        stripped = line.strip()
        return bool(
            FENCE.match(stripped)
            or HEADING.match(stripped)
            or stripped == "$$"
            or stripped.startswith(">")
            or BULLET.match(line)
            or RULE.match(stripped)
            or HTML_BLOCK.match(line)
        )

    def blocks(self, lines):
        out = []
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            if not stripped:
                i += 1
                continue
            fence = FENCE.match(stripped)
            if fence:
                i = self.fence(lines, i, fence, out)
                continue
            if stripped == "$$":
                i = self.math_block(lines, i, out)
                continue
            heading = HEADING.match(stripped)
            if heading:
                self.heading(heading, out)
                i += 1
                continue
            if RULE.match(stripped):
                out.append("<hr>")
                i += 1
                continue
            if stripped.startswith("|") and i + 1 < len(lines) and TABLE_DIVIDER.match(lines[i + 1]):
                i = self.table(lines, i, out)
                continue
            if stripped.startswith(">"):
                i = self.quote(lines, i, out)
                continue
            if BULLET.match(line):
                i = self.list(lines, i, out)
                continue
            if HTML_BLOCK.match(line):
                i = self.raw(lines, i, out)
                continue
            i = self.paragraph(lines, i, out)
        return "\n".join(out)

    def fence(self, lines, i, match, out):
        marker, language = match.group(1), match.group(2) or "text"
        body = []
        i += 1
        while i < len(lines) and not lines[i].strip().startswith(marker):
            body.append(lines[i])
            i += 1
        if i >= len(lines):
            raise BuildError(f"unclosed code block in {self.origin}")
        code = escape("\n".join(dedent(body)))
        if language == "mermaid":
            self.document.diagram = True
            out.append(f'<pre class="mermaid">{code}</pre>')
            return i + 1
        out.append(f'<pre class="code"><code class="language-{language}">{code}</code></pre>')
        return i + 1

    def math_block(self, lines, i, out):
        body = []
        i += 1
        while i < len(lines) and lines[i].strip() != "$$":
            body.append(lines[i])
            i += 1
        if i >= len(lines):
            raise BuildError(f"unclosed $$ block in {self.origin}")
        self.document.math = True
        out.append(f'<div class="math math--block">{escape(chr(10).join(body).strip())}</div>')
        return i + 1

    def heading(self, match, out):
        level = len(match.group(1))
        content = self.inline(match.group(2))
        anchor = self.unique_id(content)
        if level == 2:
            self.document.headings.append((anchor, content))
        out.append(f'<h{level} id="{anchor}"><a class="anchor" href="#{anchor}">{content}</a></h{level}>')

    def table(self, lines, i, out):
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            rows.append(lines[i])
            i += 1
        header, divider, body = cells(rows[0]), cells(rows[1]), [cells(row) for row in rows[2:]]
        aligns = [alignment(cell) for cell in divider]

        def row(values, tag):
            items = []
            for index, value in enumerate(values):
                align = aligns[index] if index < len(aligns) else ""
                style = f' style="text-align:{align}"' if align else ""
                items.append(f"<{tag}{style}>{self.inline(value)}</{tag}>")
            return "<tr>" + "".join(items) + "</tr>"

        head = row(header, "th")
        rows_html = "\n".join(row(values, "td") for values in body)
        out.append(f'<div class="table"><table>\n<thead>{head}</thead>\n<tbody>\n{rows_html}\n</tbody>\n</table></div>')
        return i

    def quote(self, lines, i, out):
        body = []
        while i < len(lines) and lines[i].strip().startswith(">"):
            body.append(re.sub(r"^\s*>\s?", "", lines[i]))
            i += 1
        callout = CALLOUT.match(body[0].strip()) if body else None
        if callout:
            kind = callout.group(1).lower()
            if kind not in CALLOUTS:
                raise BuildError(f"unknown callout [!{kind}] in {self.origin}, known: {', '.join(CALLOUTS)}")
            title = callout.group(2).strip() or CALLOUTS[kind]
            inner = self.blocks(body[1:])
            out.append(f'<aside class="callout callout--{kind}"><p class="callout__title">{self.inline(title)}</p>\n{inner}\n</aside>')
        else:
            out.append(f"<blockquote>\n{self.blocks(body)}\n</blockquote>")
        return i

    def list(self, lines, i, out):
        first = BULLET.match(lines[i])
        indent = len(first.group(1))
        ordered = first.group(2)[0].isdigit()
        items = []
        loose = False
        while i < len(lines):
            line = lines[i]
            match = BULLET.match(line)
            if match and len(match.group(1)) == indent and match.group(2)[0].isdigit() == ordered:
                items.append([match.group(3)])
                i += 1
                continue
            if not line.strip():
                following = next((l for l in lines[i + 1:] if l.strip()), None)
                if following is None:
                    break
                nested = len(following) - len(following.lstrip())
                same = BULLET.match(following)
                if nested > indent or (same and len(same.group(1)) == indent and same.group(2)[0].isdigit() == ordered):
                    loose = loose or nested <= indent or not BULLET.match(following)
                    items[-1].append("")
                    i += 1
                    continue
                break
            if len(line) - len(line.lstrip()) > indent:
                items[-1].append(line)
                i += 1
                continue
            if self.starts_block(line):
                break
            items[-1].append(line)
            i += 1
        rendered = []
        for item in items:
            content = [item[0]] + dedent(item[1:])
            while content and not content[-1].strip():
                content.pop()
            if loose:
                rendered.append(f"<li>{self.blocks(content)}</li>")
                continue
            split = 1
            while split < len(content) and content[split].strip() and not self.starts_block(content[split]):
                split += 1
            head = self.inline("\n".join(line.strip() for line in content[:split]))
            tail = self.blocks(content[split:]) if split < len(content) else ""
            rendered.append(f"<li>{head}{chr(10) + tail if tail else ''}</li>")
        tag = "ol" if ordered else "ul"
        start = int(re.match(r"\d+", first.group(2)).group()) if ordered else 1
        opening = f'<{tag} start="{start}">' if ordered and start != 1 else f"<{tag}>"
        out.append(opening + "\n" + "\n".join(rendered) + f"\n</{tag}>")
        return i

    def raw(self, lines, i, out):
        body = []
        while i < len(lines) and lines[i].strip():
            body.append(lines[i])
            i += 1
        out.append("\n".join(body))
        return i

    def paragraph(self, lines, i, out):
        body = [lines[i]]
        i += 1
        while i < len(lines) and lines[i].strip() and not self.starts_block(lines[i]):
            if lines[i].strip().startswith("|") and i + 1 < len(lines) and TABLE_DIVIDER.match(lines[i + 1]):
                break
            body.append(lines[i])
            i += 1
        text = "\n".join(line.strip() if index else line.lstrip() for index, line in enumerate(body))
        text = re.sub(r"(  |\\)$", "", text)
        out.append(f"<p>{self.inline(text)}</p>")
        return i


def dedent(lines):
    widths = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    width = min(widths) if widths else 0
    return [line[width:] for line in lines]


def cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    parts, current, depth, code, i = [], [], 0, False, 0
    while i < len(row):
        char = row[i]
        if char == "\\" and row[i + 1 : i + 2] == "|":
            current.append("|")
            i += 2
            continue
        if char == "`":
            code = not code
        elif not code and row.startswith("[[", i):
            depth += 1
        elif not code and depth and row.startswith("]]", i):
            depth -= 1
        elif char == "|" and not code and not depth:
            parts.append("".join(current).strip())
            current = []
            i += 1
            continue
        current.append(char)
        i += 1
    parts.append("".join(current).strip())
    return parts


def alignment(cell):
    left, right = cell.startswith(":"), cell.endswith(":")
    if left and right:
        return "center"
    if right:
        return "right"
    return ""


def markdown(text, resolve, origin):
    renderer = Renderer(resolve, origin)
    lines = text.replace("\r\n", "\n").replace("\t", "    ").split("\n")
    renderer.document.html = renderer.blocks(lines)
    return renderer.document


FRONT = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)
FRONT_KEY = re.compile(r"^([\w-]+)\s*:\s*(.*)$")


def scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def inline_list(value):
    inner = value.strip()[1:-1].strip()
    if not inner:
        return []
    return [scalar(item) for item in re.split(r",(?=(?:[^\"']*[\"'][^\"']*[\"'])*[^\"']*$)", inner) if item.strip()]


def frontmatter(text, origin):
    text = text.replace("\r\n", "\n").lstrip("﻿")
    match = FRONT.match(text)
    if not match:
        raise BuildError(f"{origin} has no frontmatter (--- ... --- at the top)")
    data = {}
    key = None
    for number, line in enumerate(match.group(1).split("\n"), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        item = re.match(r"^\s+-\s+(.*)$", line) or re.match(r"^-\s+(.*)$", line)
        if item and key is not None and isinstance(data[key], list):
            data[key].append(scalar(item.group(1)))
            continue
        pair = FRONT_KEY.match(line)
        if not pair:
            raise BuildError(f"{origin}:{number} cannot parse frontmatter line: {line.strip()}")
        key, value = pair.group(1), pair.group(2).strip()
        if key in data:
            raise BuildError(f"{origin}:{number} duplicate frontmatter key '{key}'")
        if not value:
            data[key] = []
        elif value.startswith("[") and value.endswith("]"):
            data[key] = inline_list(value)
        else:
            data[key] = scalar(value)
    return data, text[match.end():]
