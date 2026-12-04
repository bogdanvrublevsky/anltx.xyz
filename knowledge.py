import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import quote

from markup import BuildError, attribute, escape, frontmatter, markdown, slugify

REQUIRED = ("title", "description", "type", "level", "updated")
LISTS = ("prerequisites", "related", "tags", "aliases", "authors", "domains", "industries", "tools", "scripts")
SINGLE = ("section", "domain", "industry", "track", "order", "next", "interactive", "lesson", "reference", "nsm_type", "metric_level", "checked", "reviewed")
LINKS = ("prerequisites", "related")
PAIRS = ("lesson", "reference", "next")
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
NSM_TYPES = {"attention": "Внимание", "transaction": "Транзакции", "productivity": "Продуктивность"}
METRIC_LEVELS = {"L0", "L1", "L2", "L3", "L4", "L5", "guardrail"}
MONTHS = ("января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря")
GLOSSARY_TYPES = ("reference", "metric")
LATEST = 6
TOC_MIN = 3
REVIEW = ("draft", "checked", "reviewed")

SCAFFOLDS = {
    "reference": ["Кратко", "Допущения", "Формула", "Пример", "Типичные ошибки", "Когда выбрать другое", "Источники"],
    "guide": ["Зачем это нужно", "Шаг 1", "Шаг 2", "Итог"],
    "recipe": ["Задача", "Данные на входе", "Решение", "Как проверить результат", "Варианты"],
    "cheatsheet": ["Схема", "Таблица"],
    "lesson": ["История", "Интерактив", "Что это значит", "Где это встречается", "Определения", "См. также"],
    "metric": ["Определение", "Формула", "SQL", "Место в дереве", "Контр-метрики", "Типичные ошибки расчёта"],
}


def date_label(value):
    day = date.fromisoformat(value)
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def url_of(identifier):
    return f"/{identifier}/" if identifier else "/"


def read_json(path):
    if not path.is_file():
        raise BuildError(f"{path.name} not found in data/")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise BuildError(f"data/{path.name} is not valid json: {error}")


@dataclass
class Node:
    id: str
    title: str
    description: str
    kind: str = ""
    glossary: str = ""
    parent: "Node" = None
    children: list = field(default_factory=list)
    planned: dict = field(default_factory=dict)
    entries: list = field(default_factory=list)

    @property
    def url(self):
        return url_of(self.id)

    @property
    def root(self):
        return self.parent or self

    def all_entries(self):
        return self.entries + [entry for child in self.children for entry in child.entries]

    def all_planned(self):
        planned = dict(self.planned)
        for child in self.children:
            planned.update(child.planned)
        return planned


@dataclass
class Entry:
    id: str
    path: Path
    meta: dict
    body: str
    node: Node
    document: object = None

    @property
    def url(self):
        return url_of(self.id)

    @property
    def origin(self):
        return f"content/{self.id}.md"

    @property
    def title(self):
        return self.meta["title"]

    @property
    def type(self):
        return self.meta["type"]

    def list(self, key):
        return self.meta.get(key, [])

    @property
    def review(self):
        for status in ("reviewed", "checked"):
            if str(self.meta.get(status, "")) >= self.meta["updated"]:
                return status
        return "draft"

    @property
    def stale(self):
        return self.review == "draft" and any(self.meta.get(status) for status in ("reviewed", "checked"))


@dataclass
class Generated:
    path: Path
    target: Path
    origin: str
    url: str
    html: str
    variables: dict
    assets: list = field(default_factory=list)


class Site:
    def __init__(self, src, config):
        self.src = src
        self.config = config
        self.content = src / "content"
        self.vocabulary = read_json(src / "data" / "vocabulary.json")
        self.types = self.vocabulary["types"]
        self.levels = self.vocabulary["levels"]
        self.nodes = {}
        self.roots = []
        self.planned = {}
        self.entries = {}
        self.inbound = {}
        self.warnings = []
        self.home = Node("", config.get("site-name", ""), "")
        self.load_sections(read_json(src / "data" / "sections.json"))
        self.load_entries()
        self.validate()
        self.render_entries()
        self.glossary_terms = self.load_glossary(src / "data" / "glossary.json")
        self.redirects = self.load_redirects(src / "data" / "redirects.json")

    def load_sections(self, data):
        if not isinstance(data, list):
            raise BuildError("data/sections.json must be a list of sections")
        for item in data:
            root = self.node(item, None)
            self.roots.append(root)
            for child in item.get("subsections", []):
                root.children.append(self.node(child, root))

    def node(self, item, parent):
        slug = item.get("slug", "")
        if not SLUG.fullmatch(slug):
            raise BuildError(f"data/sections.json: bad slug '{slug}'")
        identifier = f"{parent.id}/{slug}" if parent else slug
        if identifier in self.nodes:
            raise BuildError(f"data/sections.json: duplicate section '{identifier}'")
        for key in ("title", "description"):
            if not item.get(key):
                raise BuildError(f"data/sections.json: section '{identifier}' has no {key}")
        glossary = item.get("glossary") or (parent.glossary if parent else "")
        if glossary and glossary not in self.vocabulary["glossary"]:
            raise BuildError(f"data/sections.json: section '{identifier}' has unknown glossary category '{glossary}'")
        node = Node(identifier, item["title"], item["description"], item.get("kind", parent.kind if parent else ""), glossary, parent)
        for slug, title in item.get("planned", {}).items():
            if not SLUG.fullmatch(slug):
                raise BuildError(f"data/sections.json: bad planned slug '{slug}' in '{identifier}'")
            node.planned[f"{identifier}/{slug}"] = title
        self.nodes[identifier] = node
        self.planned.update(node.planned)
        return node

    def load_entries(self):
        if not self.content.is_dir():
            return
        for path in sorted(self.content.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(self.content).as_posix()
            if path.suffix != ".md":
                raise BuildError(f"content/{rel} is not markdown, move it to assets/")
            identifier = rel[: -len(".md")]
            if not ID.fullmatch(identifier):
                raise BuildError(f"content/{rel}: file and folder names must be lowercase latin, digits and dashes")
            if identifier in self.nodes:
                raise BuildError(f"content/{rel} clashes with section '{identifier}'")
            section = identifier.rpartition("/")[0]
            node = self.nodes.get(section) if section else self.home
            if node is None:
                raise BuildError(f"content/{rel}: section '{section}' is not in data/sections.json")
            if node.children:
                raise BuildError(f"content/{rel}: '{section}' has subsections, put the page into one of them")
            meta, body = frontmatter(path.read_text(encoding="utf-8"), f"content/{rel}")
            entry = Entry(identifier, path, meta, body, node)
            self.entries[identifier] = entry
            node.entries.append(entry)
        for identifier in self.entries:
            if identifier in self.planned:
                self.warnings.append(f"{identifier} is written, remove it from planned in data/sections.json")
                del self.planned[identifier]
                self.nodes[identifier.rpartition("/")[0]].planned.pop(identifier, None)

    def validate(self):
        known = set(REQUIRED) | set(LISTS) | set(SINGLE)
        for entry in self.entries.values():
            meta, origin = entry.meta, entry.origin
            for key in SINGLE + REQUIRED:
                if meta.get(key) == []:
                    del meta[key]
            unknown = sorted(meta.keys() - known)
            if unknown:
                raise BuildError(f"{origin}: unknown frontmatter field(s): {', '.join(unknown)}")
            missing = [key for key in REQUIRED if not meta.get(key)]
            if missing:
                raise BuildError(f"{origin}: missing frontmatter field(s): {', '.join(missing)}")
            for key in LISTS:
                if key in meta and not isinstance(meta[key], list):
                    meta[key] = [meta[key]]
            for key in SINGLE + REQUIRED:
                if isinstance(meta.get(key), list):
                    raise BuildError(f"{origin}: '{key}' must be a single value")
            self.check_vocabulary(entry, "type", self.types)
            self.check_vocabulary(entry, "level", self.levels)
            try:
                date.fromisoformat(meta["updated"])
            except ValueError:
                raise BuildError(f"{origin}: updated must be YYYY-MM-DD, got '{meta['updated']}'")
            for key in ("checked", "reviewed"):
                if meta.get(key):
                    try:
                        date.fromisoformat(str(meta[key]))
                    except ValueError:
                        raise BuildError(f"{origin}: {key} must be YYYY-MM-DD, got '{meta[key]}'")
            if meta.get("section") and meta["section"] != entry.node.id:
                raise BuildError(f"{origin}: section '{meta['section']}' does not match its folder '{entry.node.id}'")
            for key, vocabulary in (("domains", "domains"), ("industries", "industries"), ("tools", "tools")):
                bad = [value for value in entry.list(key) if value not in self.vocabulary[vocabulary]]
                if bad:
                    raise BuildError(f"{origin}: unknown {key}: {', '.join(bad)} (see data/vocabulary.json)")
            if meta.get("domain") and meta["domain"] not in self.vocabulary["domains"]:
                raise BuildError(f"{origin}: unknown domain '{meta['domain']}'")
            if meta.get("industry") and meta["industry"] not in self.vocabulary["industries"]:
                raise BuildError(f"{origin}: unknown industry '{meta['industry']}'")
            if meta.get("nsm_type") and meta["nsm_type"] not in NSM_TYPES:
                raise BuildError(f"{origin}: nsm_type must be one of {', '.join(NSM_TYPES)}")
            if meta.get("metric_level") and meta["metric_level"] not in METRIC_LEVELS:
                raise BuildError(f"{origin}: metric_level must be one of {', '.join(sorted(METRIC_LEVELS))}")
            if meta.get("order") and not str(meta["order"]).isdigit():
                raise BuildError(f"{origin}: order must be a number")
            if meta["type"] == "lesson" and not (meta.get("track") and meta.get("order")):
                raise BuildError(f"{origin}: a lesson needs track and order")
            for script in entry.list("scripts"):
                if not (self.src / "assets" / "js" / f"{script}.js").is_file():
                    raise BuildError(f"{origin}: script assets/js/{script}.js not found")
            for key in LINKS:
                for target in entry.list(key):
                    self.reference(target, entry, f"{key} of {origin}")
            for key in PAIRS:
                if meta.get(key):
                    self.reference(meta[key], entry, f"{key} of {origin}")

    def check_vocabulary(self, entry, key, values):
        if entry.meta[key] not in values:
            raise BuildError(f"{entry.origin}: {key} must be one of {', '.join(values)}, got '{entry.meta[key]}'")

    def exists(self, target):
        return target in self.entries or target in self.nodes or target in self.planned

    def reference(self, target, entry, where):
        if not self.exists(target):
            raise BuildError(f"unknown page '{target}' in {where}: write it, or add it to planned in data/sections.json")
        if target == entry.id and where != entry.origin:
            raise BuildError(f"page refers to itself in {where}")
        if target != entry.id:
            self.inbound.setdefault(target, set()).add(entry.id)

    def title_of(self, target):
        if target in self.entries:
            return self.entries[target].title
        if target in self.nodes:
            return self.nodes[target].title
        return self.planned[target]

    def link(self, target, label=None):
        text = label or escape(self.title_of(target))
        if target in self.entries or target in self.nodes:
            return f'<a class="ref" href="{url_of(target)}">{text}</a>'
        return f'<span class="ref ref--planned" title="Страница в планах">{text}</span>'

    def render_entries(self):
        for entry in self.entries.values():
            def resolve(target, label, entry=entry):
                self.reference(target, entry, entry.origin)
                return self.link(target, label)

            entry.document = markdown(entry.body, resolve, entry.origin)

    def load_glossary(self, path):
        terms = []
        for entry in self.entries.values():
            if entry.type not in GLOSSARY_TYPES:
                continue
            aliases = entry.list("aliases")
            terms.append({
                "term": entry.title,
                "aliases": aliases,
                "definition": entry.meta["description"],
                "category": entry.node.glossary,
                "target": entry.id,
            })
        if path.is_file():
            data = read_json(path)
            if not isinstance(data, list):
                raise BuildError("data/glossary.json must be a list of terms")
            for item in data:
                term = item.get("term")
                if not term or not item.get("definition"):
                    raise BuildError(f"data/glossary.json: every term needs term and definition ({term or item})")
                category = item.get("category", "")
                if category not in self.vocabulary["glossary"]:
                    raise BuildError(f"data/glossary.json: '{term}' has unknown category '{category}'")
                target = item.get("see", "")
                if target and not self.exists(target):
                    raise BuildError(f"data/glossary.json: '{term}' refers to unknown page '{target}'")
                terms.append({
                    "term": term,
                    "aliases": item.get("aliases", []),
                    "definition": item["definition"],
                    "category": category,
                    "target": target,
                })
        seen = {}
        for term in terms:
            key = term["term"].lower()
            if key in seen:
                first = seen[key]
                if not term["target"] or first["target"] != term["target"]:
                    raise BuildError(f"glossary term '{term['term']}' is defined twice")
                first["aliases"] = list(dict.fromkeys(first["aliases"] + term["aliases"]))
                continue
            seen[key] = term
            term["anchor"] = slugify(term["term"])
        return sorted(seen.values(), key=lambda term: sort_key(term["term"]))

    def sorted_entries(self, entries):
        order = list(self.types)
        return sorted(entries, key=lambda entry: (order.index(entry.type), entry.title.lower()))

    def latest(self):
        return sorted((entry for entry in self.entries.values() if entry.node.id), key=lambda entry: (entry.meta["updated"], entry.title), reverse=True)

    def card(self, entry):
        return (
            f'<li class="card">'
            f'<a class="card__title" href="{entry.url}">{escape(entry.title)}</a>'
            f'<span class="card__meta">{self.type_badge(entry)}</span>'
            f'<p class="card__text">{escape(entry.meta["description"])}</p>'
            f"</li>"
        )

    def cards(self, entries):
        if not entries:
            return ""
        return '<ul class="cards">' + "".join(self.card(entry) for entry in self.sorted_entries(entries)) + "</ul>"

    def planned_list(self, planned):
        if not planned:
            return ""
        items = []
        for target, title in sorted(planned.items(), key=lambda item: -len(self.inbound.get(item[0], ()))):
            demand = len(self.inbound.get(target, ()))
            hint = f' <span class="planned__demand" title="Столько страниц уже ссылается на эту тему">{demand}</span>' if demand else ""
            items.append(f"<li>{escape(title)}{hint}</li>")
        return f'<div class="planned"><p class="planned__title">В планах</p><ul>{"".join(items)}</ul></div>'

    def type_badge(self, entry):
        return f'<span class="badge badge--{entry.type}">{self.types[entry.type]}</span>'

    def breadcrumbs(self, node, current=None):
        parts = ['<a href="/">Главная</a>']
        chain = [node.parent, node] if node.parent else [node]
        for item in chain:
            if item is None or not item.id:
                continue
            if current is None and item is node:
                parts.append(f"<span>{escape(item.title)}</span>")
            else:
                parts.append(f'<a href="{item.url}">{escape(item.title)}</a>')
        return '<nav class="breadcrumbs" aria-label="Навигация">' + '<span class="breadcrumbs__sep">/</span>'.join(parts) + "</nav>"

    def ref_list(self, targets, title, kind):
        targets = [target for target in dict.fromkeys(targets)]
        if not targets:
            return ""
        items = []
        for target in targets:
            note = ""
            if target in self.entries:
                note = self.type_badge(self.entries[target])
            elif target in self.planned:
                note = '<span class="badge badge--planned">в планах</span>'
            items.append(f"<li>{self.link(target)}{note}</li>")
        return f'<section class="refs refs--{kind}"><h2 class="refs__title">{title}</h2><ul>{"".join(items)}</ul></section>'

    def chips(self, values, vocabulary, prefix=None):
        items = []
        for value in values:
            label = escape(self.vocabulary[vocabulary][value]) if vocabulary else escape(value)
            target = f"{prefix}/{value}" if prefix else None
            if target and target in self.entries:
                items.append(f'<a class="chip" href="{url_of(target)}">{label}</a>')
            else:
                items.append(f'<span class="chip">{label}</span>')
        return "".join(items)

    def badges(self, entry):
        meta = entry.meta
        parts = [self.type_badge(entry), f'<span class="badge badge--level">{self.levels[meta["level"]]}</span>']
        if meta.get("interactive") == "true":
            parts.append('<span class="badge badge--interactive">Интерактив</span>')
        if meta.get("metric_level"):
            parts.append(f'<span class="badge badge--level">Уровень {escape(meta["metric_level"])}</span>')
        if meta.get("nsm_type"):
            parts.append(f'<span class="badge badge--level">North Star: {NSM_TYPES[meta["nsm_type"]]}</span>')
        return "".join(parts)

    def toc(self, entry):
        headings = entry.document.headings
        if len(headings) < TOC_MIN:
            return ""
        items = "".join(f'<li><a href="#{anchor}">{label}</a></li>' for anchor, label in headings)
        return f'<nav class="toc" aria-label="Содержание"><p class="toc__title">Содержание</p><ol>{items}</ol></nav>'

    def pair(self, entry):
        meta = entry.meta
        if meta.get("lesson"):
            return f'<aside class="pair">Есть урок, который объясняет интуицию: {self.link(meta["lesson"])}</aside>'
        if meta.get("reference"):
            return f'<aside class="pair">Короткая справка с формулами: {self.link(meta["reference"])}</aside>'
        return ""

    def track(self, entry):
        name = entry.meta.get("track")
        if not name:
            return ""
        lessons = sorted(
            (item for item in self.entries.values() if item.meta.get("track") == name),
            key=lambda item: int(item.meta["order"]),
        )
        index = lessons.index(entry)
        previous = lessons[index - 1] if index else None
        following = entry.meta.get("next") or (lessons[index + 1].id if index + 1 < len(lessons) else None)
        left = f'<a class="pager__link" href="{previous.url}">← {escape(previous.title)}</a>' if previous else "<span></span>"
        right = f'<span class="pager__next">{self.link(following)} →</span>' if following else "<span></span>"
        return f'<nav class="pager"><span class="pager__count">Урок {index + 1} из {len(lessons)}</span>{left}{right}</nav>'

    def collection(self, entry):
        meta = entry.meta
        if meta.get("domain"):
            key, value = "domains", meta["domain"]
        elif meta.get("industry"):
            key, value = "industries", meta["industry"]
        else:
            return ""
        related = [item for item in self.entries.values() if value in item.list(key) and item is not entry]
        if not related:
            return ""
        groups = []
        for root in self.roots:
            items = [item for item in related if item.node.root is root]
            if items:
                groups.append(f'<h3 class="collection__group">{escape(root.title)}</h3>{self.cards(items)}')
        return f'<section class="collection"><h2 class="refs__title">Все материалы по теме</h2>{"".join(groups)}</section>'

    def footer(self, entry):
        meta = entry.meta
        repository = self.config.get("repository", "")
        source = f"src/content/{entry.id}.md"
        issue = quote(f"Ошибка на странице «{entry.title}»")
        page = quote(f"{self.config.get('domain', '')}{entry.url}")
        parts = [f'<span>Обновлено <time datetime="{meta["updated"]}">{date_label(meta["updated"])}</time></span>']
        if entry.list("authors"):
            parts.append(f'<span>Авторы: {escape(", ".join(entry.list("authors")))}</span>')
        if repository:
            parts.append(f'<a href="{repository}/edit/main/{source}" target="_blank" rel="noopener noreferrer">Редактировать</a>')
            parts.append(f'<a class="js-report" href="{repository}/issues/new?template=error.yml&amp;title={issue}&amp;page={page}" target="_blank" rel="noopener noreferrer">Сообщить об ошибке</a>')
        chips = (
            self.chips(entry.list("domains"), "domains", "domains")
            + self.chips(entry.list("industries"), "industries", "metrics/industries")
            + self.chips(entry.list("tools"), "tools")
            + "".join(f'<span class="chip chip--tag">#{escape(tag)}</span>' for tag in entry.list("tags"))
        )
        chips_html = f'<div class="chips">{chips}</div>' if chips else ""
        return f'{chips_html}<div class="article__meta">{" · ".join(parts)}</div>'

    def outgoing(self, entry):
        return set(entry.list("prerequisites")) | set(entry.list("related")) | set(entry.document.links)

    def entry_page(self, entry):
        meta = entry.meta
        prerequisites = entry.list("prerequisites")
        followers = sorted(
            (item.id for item in self.entries.values() if entry.id in item.list("prerequisites")),
            key=lambda target: self.title_of(target),
        )
        mentioned = set(entry.document.links)
        backlinks = sorted(
            (source for source in self.inbound.get(entry.id, ()) if source not in followers),
            key=lambda target: self.title_of(target),
        )
        see_also = [target for target in entry.list("related") + backlinks if target not in prerequisites and target not in followers and target not in mentioned]
        assets = [("script", f"js/{script}.js") for script in entry.list("scripts")]
        if entry.document.math:
            assets.append(("script", "js/math.js"))
        if entry.document.diagram:
            assets.append(("script", "js/diagram.js"))
        aliases = entry.list("aliases")
        variables = {
            "page-title": attribute(f"{meta['title']} — {self.config.get('site-name', '')}"),
            "heading": escape(meta["title"]),
            "description": attribute(meta["description"]),
            "type": entry.type,
            "breadcrumbs": self.breadcrumbs(entry.node, entry),
            "badges": self.badges(entry),
            "aliases": f'<p class="article__aliases">Также: {escape(", ".join(aliases))}</p>' if aliases else "",
            "prerequisites": self.ref_list(prerequisites, "Что нужно знать заранее", "before"),
            "pair": self.pair(entry),
            "toc": self.toc(entry),
            "collection": self.collection(entry),
            "pager": self.track(entry),
            "next-steps": self.ref_list(followers, "Куда двигаться дальше", "after"),
            "see-also": self.ref_list(see_also, "Смотрите также", "also"),
            "footer": self.footer(entry),
            "identifier": entry.id,
        }
        markup = f"<builder.template 'article' />\n<builder.template.content>\n{entry.document.html}\n</builder.template.content>\n"
        return Generated(entry.path, Path(entry.id) / "index.html", entry.origin, entry.url, markup, variables, assets)

    def node_page(self, node):
        if node.kind == "glossary":
            return self.glossary_page(node)
        blocks = []
        if node.children:
            for child in node.children:
                count = len(child.entries)
                counter = f'<span class="count">{count}</span>' if count else ""
                blocks.append(
                    f'<section class="group" id="{child.id.rpartition("/")[2]}">'
                    f'<h2 class="group__title"><a href="{child.url}">{escape(child.title)}</a>{counter}</h2>'
                    f'<p class="group__text">{escape(child.description)}</p>'
                    f"{self.cards(child.entries)}{self.planned_list(child.planned)}</section>"
                )
        else:
            blocks.append(self.cards(node.entries) + self.planned_list(node.planned))
            if not node.entries and not node.planned:
                blocks.append('<p class="empty">Здесь пока пусто.</p>')
        return self.listing(node, "".join(blocks), self.breadcrumbs(node))

    def listing(self, node, content, breadcrumbs, assets=None):
        variables = {
            "page-title": attribute(f"{node.title} — {self.config.get('site-name', '')}"),
            "heading": escape(node.title),
            "description": attribute(node.description),
            "breadcrumbs": breadcrumbs,
        }
        markup = f"<builder.template 'listing' />\n<builder.template.content>\n{content}\n</builder.template.content>\n"
        return Generated(self.src / "data" / "sections.json", Path(node.id) / "index.html", f"data/sections.json ({node.id})", node.url, markup, variables, assets or [])

    def glossary_page(self, node):
        categories = self.vocabulary["glossary"]
        used = [key for key in categories if any(term["category"] == key for term in self.glossary_terms)]
        filters = '<button class="filter is-active" data-filter="">Все</button>' + "".join(
            f'<button class="filter" data-filter="{key}">{escape(categories[key])}</button>' for key in used
        )
        letters, groups = [], []
        for term in self.glossary_terms:
            letter = term["term"][0].upper()
            if not letters or letters[-1] != letter:
                letters.append(letter)
                groups.append([])
            groups[-1].append(term)
        index = "".join(f'<a href="#letter-{slugify(letter)}">{escape(letter)}</a>' for letter in letters)
        sections = []
        for letter, terms in zip(letters, groups):
            items = []
            for term in terms:
                aliases = f' <span class="term__aliases">{escape(", ".join(term["aliases"]))}</span>' if term["aliases"] else ""
                more = f' {self.link(term["target"], "Подробнее →")}' if term["target"] else ""
                items.append(
                    f'<div class="term" id="{term["anchor"]}" data-category="{term["category"]}">'
                    f'<dt>{escape(term["term"])}{aliases}</dt><dd>{escape(term["definition"])}{more}</dd></div>'
                )
            sections.append(f'<section class="letter" id="letter-{slugify(letter)}"><h2 class="letter__title">{escape(letter)}</h2><dl>{"".join(items)}</dl></section>')
        content = (
            f'<div class="filters" role="group" aria-label="Категории">{filters}</div>'
            f'<nav class="letters" aria-label="Буквы">{index}</nav>'
            f'<div class="glossary">{"".join(sections)}</div>'
        )
        return self.listing(node, content, self.breadcrumbs(node), [("script", "js/glossary.js")])

    def sections_map(self):
        cards = []
        for root in self.roots:
            entries = root.all_entries()
            if root.kind == "glossary":
                count = len(self.glossary_terms)
                items = f'<p class="map__text">{escape(root.description)}</p>'
            elif root.children:
                count = len(entries)
                rows = []
                for child in root.children:
                    amount = len(child.entries)
                    badge = f'<span class="count">{amount}</span>' if amount else ""
                    css = "" if amount else ' class="is-empty"'
                    rows.append(f'<li{css}><a href="{child.url}">{escape(child.title)}</a>{badge}</li>')
                items = f'<ul class="map__list">{"".join(rows)}</ul>'
            else:
                count = len(entries)
                rows = [f'<li><a href="{entry.url}">{escape(entry.title)}</a></li>' for entry in self.sorted_entries(entries)]
                rows += [f'<li class="is-empty">{escape(title)}</li>' for title in root.planned.values()]
                items = f'<ul class="map__list map__list--inline">{"".join(rows)}</ul>'
            counter = f'<span class="count">{count}</span>' if count else ""
            css = f" map__card--{root.kind}" if root.kind else ""
            cards.append(
                f'<li class="map__card{css}"><h3 class="map__title"><a href="{root.url}">{escape(root.title)}</a>{counter}</h3>{items}</li>'
            )
        return '<ul class="map">' + "".join(cards) + "</ul>"

    def latest_list(self):
        rows = []
        for entry in self.latest()[:LATEST]:
            rows.append(
                f'<li class="card"><a class="card__title" href="{entry.url}">{escape(entry.title)}</a>'
                f'<span class="card__meta">{self.type_badge(entry)}<span class="card__section">{escape(entry.node.root.title)}</span></span>'
                f'<p class="card__text">{escape(entry.meta["description"])}</p></li>'
            )
        return '<ul class="cards cards--grid">' + "".join(rows) + "</ul>"

    def globals(self):
        return {
            "sections-map": self.sections_map(),
            "latest": self.latest_list(),
        }

    def pages(self):
        return [self.entry_page(entry) for entry in self.entries.values()] + [self.node_page(node) for node in self.nodes.values()]

    def search_index(self):
        items = []
        for entry in self.entries.values():
            items.append({
                "t": entry.title,
                "u": entry.url,
                "d": entry.meta["description"],
                "a": " ".join(entry.list("aliases") + entry.list("tags")),
                "k": self.types[entry.type],
                "s": entry.node.title,
            })
        for node in self.nodes.values():
            items.append({"t": node.title, "u": node.url, "d": node.description, "a": "", "k": "Раздел", "s": node.parent.title if node.parent else ""})
        for term in self.glossary_terms:
            if term["target"] in self.entries:
                continue
            items.append({"t": term["term"], "u": f"/glossary/#{term['anchor']}", "d": term["definition"], "a": " ".join(term["aliases"]), "k": "Термин", "s": "Глоссарий"})
        return json.dumps(items, ensure_ascii=False, separators=(",", ":"))

    def sitemap(self, urls):
        domain = self.config.get("domain", "")
        updated = {entry.url: entry.meta["updated"] for entry in self.entries.values()}
        rows = []
        for url in sorted(urls):
            lastmod = f"<lastmod>{updated[url]}</lastmod>" if url in updated else ""
            rows.append(f"<url><loc>{escape(domain + url)}</loc>{lastmod}</url>")
        return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</urlset>\n"

    def feed(self):
        domain = self.config.get("domain", "")
        name = self.config.get("site-name", "")
        entries = self.latest()[:30]
        newest = entries[0].meta["updated"] if entries else date.today().isoformat()
        rows = []
        for entry in entries:
            rows.append(
                "<entry>"
                f"<title>{escape(entry.title)}</title>"
                f'<link href="{domain}{entry.url}"/>'
                f"<id>{domain}{entry.url}</id>"
                f"<updated>{entry.meta['updated']}T00:00:00Z</updated>"
                f"<category term=\"{attribute(self.types[entry.type])}\"/>"
                f"<summary>{escape(entry.meta['description'])}</summary>"
                "</entry>"
            )
        return (
            '<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">\n'
            f"<title>{escape(name)} — справочник аналитика</title>\n"
            f'<link href="{domain}/feed.xml" rel="self"/>\n<link href="{domain}/"/>\n'
            f"<id>{domain}/</id>\n<updated>{newest}T00:00:00Z</updated>\n"
            + "\n".join(rows)
            + "\n</feed>\n"
        )

    def load_redirects(self, path):
        if not path.is_file():
            return {}
        data = read_json(path)
        if not isinstance(data, dict):
            raise BuildError("data/redirects.json must map old ids to new ids")
        for old, new in data.items():
            if not ID.fullmatch(old) or old in self.entries or old in self.nodes:
                raise BuildError(f"data/redirects.json: '{old}' is not a free old id")
            if new not in self.entries and new not in self.nodes:
                raise BuildError(f"data/redirects.json: '{old}' points to unknown page '{new}'")
        return data

    def redirect_page(self, target):
        url = url_of(target)
        location = self.config.get("domain", "") + url
        lines = [
            "<!doctype html>",
            '<html lang="ru">',
            "<head>",
            '<meta charset="utf-8">',
            "<title>Страница переехала</title>",
            f'<link rel="canonical" href="{attribute(location)}">',
            '<meta name="robots" content="noindex">',
            f'<meta http-equiv="refresh" content="0; url={attribute(url)}">',
            "</head>",
            "<body>",
            f'<p>Страница переехала: <a href="{attribute(url)}">{escape(url)}</a></p>',
            "</body>",
            "</html>",
        ]
        return "\n".join(lines) + "\n"

    def robots(self):
        return f"User-agent: *\nAllow: /\n\nSitemap: {self.config.get('domain', '')}/sitemap.xml\n"

    def files(self, urls):
        return {
            "search-index.json": self.search_index(),
            "sitemap.xml": self.sitemap(urls),
            "feed.xml": self.feed(),
            "robots.txt": self.robots(),
            **{f"{old}/index.html": self.redirect_page(new) for old, new in self.redirects.items()},
        }

    def plan(self):
        lines = []
        total_written = total_planned = 0
        for root in self.roots:
            written, planned = len(root.all_entries()), len(root.all_planned())
            total_written += written
            total_planned += planned
            lines.append(f"{root.title:<32} {written:>3} written {planned:>4} planned")
        lines.append(f"{'total':<32} {total_written:>3} written {total_planned:>4} planned")
        wanted = sorted(
            ((target, len(self.inbound.get(target, ()))) for target in self.planned),
            key=lambda item: -item[1],
        )
        wanted = [item for item in wanted if item[1]]
        if wanted:
            lines.append("")
            lines.append("most wanted (planned pages other pages already link to):")
            for target, count in wanted:
                lines.append(f"  {count:>2}  {target}  {self.planned[target]}")
        return "\n".join(lines)

    def review(self):
        entries = [entry for entry in self.entries.values() if entry.node.id]
        lines = []
        for status in REVIEW:
            count = sum(1 for entry in entries if entry.review == status)
            lines.append(f"{status:<10} {count:>3}")
        lines.append(f"{'total':<10} {len(entries):>3}")
        queues = (
            ("to check (draft, most linked first):", "draft"),
            ("to read (checked, most linked first):", "checked"),
        )
        for heading, status in queues:
            queue = sorted(
                (entry for entry in entries if entry.review == status),
                key=lambda entry: (-len(self.inbound.get(entry.id, ())), entry.id),
            )
            if queue:
                lines.append("")
                lines.append(heading)
                for entry in queue:
                    mark = "  edited after review" if entry.stale else ""
                    lines.append(f"  {len(self.inbound.get(entry.id, ())):>2}  {entry.id}{mark}")
        return "\n".join(lines)


def sort_key(text):
    first = text[:1].lower()
    cyrillic = "а" <= first <= "я" or first == "ё"
    return (0 if cyrillic else 1 if first.isalpha() else 2, text.lower().replace("ё", "е"))


def scaffold(src, identifier, kind):
    site_sections = read_json(src / "data" / "sections.json")
    vocabulary = read_json(src / "data" / "vocabulary.json")
    if kind not in vocabulary["types"]:
        raise BuildError(f"type must be one of {', '.join(vocabulary['types'])}")
    if not ID.fullmatch(identifier):
        raise BuildError("page id must look like section/subsection/slug in lowercase latin")
    path = src / "content" / f"{identifier}.md"
    if path.exists():
        raise BuildError(f"{path.relative_to(src)} already exists")
    section, _, slug = identifier.rpartition("/")
    title = slug
    found = False
    for root in site_sections:
        candidates = [(root["slug"], root)] + [(f"{root['slug']}/{child['slug']}", child) for child in root.get("subsections", [])]
        for name, item in candidates:
            if name == section:
                found = True
                title = item.get("planned", {}).get(slug, title)
    if not found:
        raise BuildError(f"section '{section}' is not in data/sections.json")
    headings = "\n\n".join(f"## {heading}\n" for heading in SCAFFOLDS[kind])
    extra = "track: \norder: 1\n" if kind == "lesson" else ""
    text = (
        f"---\ntitle: {title}\ndescription: \ntype: {kind}\nlevel: basic\n{extra}"
        f"prerequisites: []\nrelated: []\ntags: []\naliases: []\nupdated: {date.today().isoformat()}\n---\n\n{headings}"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
