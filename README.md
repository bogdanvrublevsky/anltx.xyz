# anltx.xyz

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
design/        шаблон, стили и Markdown-образец дизайн-бука
designbook.py  сборка дизайн-бука из main.css и компонентов сайта
```

## Команды

```bash
python builder.py serve [port]      # dev-сервер с автообновлением на http://127.0.0.1:8080
python builder.py                   # сборка в build/
python builder.py plan              # покрытие разделов и самые востребованные темы
python builder.py review            # статус вычитки и очереди на проверку и чтение
python builder.py lint [id ...]     # запуск Python и SQL из статей, проверка типографики
docker compose up -d                # Postgres 17 для lint на 127.0.0.1:5433
python dataset.py                   # учебный датасет «Корзинка» в этот Postgres (--csv <папка> — в файлы)
python builder.py new <id> [type]   # заготовка страницы, например: new stats/tests/welch reference
python designbook.py                # дизайн-бук в design/design-book.html
```

## Участие

Как предложить правку, тему или страницу: [CONTRIBUTING.md](CONTRIBUTING.md).

## Лицензия

GNU GPL v3.0, см. [LICENSE](LICENSE).
