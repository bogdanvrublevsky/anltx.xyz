# anltx.xyz

Сайт аналитика: справочник по аналитике, блог и CV. Публикуется на https://anltx.xyz через GitHub Pages.

## Как устроено

Статический сайт, который собирает самописный билдер [builder.py](builder.py) (Python 3.13, без зависимостей).

```
src/
  pages/       страницы (.html), путь файла = URL
  templates/   каркасы страниц со слотами (<builder.template>)
  includes/    переиспользуемые куски разметки (<builder.include>)
  assets/      файлы, копируемые в сборку как есть (css, img, CNAME)
builder.config.json   глобальные переменные, доступны на всех страницах
docs/                 план структуры справочника
build/                результат сборки, не в git
```

Теги билдера: `builder.include`, `builder.var`, `builder.meta`, `builder.template`, `builder.each`, `builder.asset`. SQL-блоки (`language-sql`) подсвечиваются при сборке. Битые внутренние ссылки выводятся предупреждениями.

## Команды

```
python builder.py          # собрать сайт в build/
python builder.py serve    # сервер на http://127.0.0.1:8080 с пересборкой и live-reload
python builder.py serve 3000
```

## Деплой

Пуш в `main` запускает [workflow](.github/workflows/deploy.yml): сборка `python builder.py` и публикация `build/` в ветку `gh-pages`.

## Планы

Структура справочника описана в [docs/](docs/). Это план, а не жёсткая спецификация.

## Лицензия

GNU GPL v3.0, см. [LICENSE](LICENSE).
