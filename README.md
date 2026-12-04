# omni-landing

Справочник аналитика [anltx.xyz](https://anltx.xyz): статистика, эксперименты, метрики, SQL и инструменты простым языком.

## Как это устроено

Сайт статический, собирается `builder.py` на чистом Python 3.11+ без зависимостей и публикуется в GitHub Pages при пуше в `main`.

```
src/
  content/     страницы справочника в Markdown, путь = адрес страницы
  data/
    sections.json    разделы, подразделы и запланированные темы
    vocabulary.json  типы страниц, уровни, области, индустрии, инструменты
    glossary.json    термины глоссария без собственных страниц
  pages/       страницы на HTML: главная, 404, резюме
  templates/   article.html и listing.html для сгенерированных страниц
  includes/    шапка, подвал, SEO, комментарии (Giscus)
  assets/      css, js (поиск, виджеты, формулы), картинки
builder.py     сборка, dev-сервер, проверка ссылок
knowledge.py   граф страниц: валидация, связи, разделы, глоссарий, поиск, sitemap, RSS
markup.py      Markdown и frontmatter
docs/          исходный план структуры сайта
```

## Команды

```bash
python builder.py serve [port]      # dev-сервер с автообновлением на http://127.0.0.1:8080
python builder.py                   # сборка в build/
python builder.py plan              # покрытие разделов и самые востребованные темы
python builder.py new <id> [type]   # заготовка страницы, например: new stats/tests/welch reference
```

## Участие

Как предложить правку, тему или страницу: [CONTRIBUTING.md](CONTRIBUTING.md).

## Лицензия

GNU GPL v3.0, см. [LICENSE](LICENSE).
