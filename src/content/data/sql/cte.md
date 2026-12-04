---
title: CTE — общие табличные выражения
description: Как разбить длинный SQL-запрос на понятные шаги с помощью WITH и когда пригодится рекурсивный CTE
type: reference
level: basic
prerequisites:
  - data/sql/group-by
related:
  - data/sql/window-functions
  - data/sql/joins
  - data/sql/optimization
  - methods/cohorts/cohort-retention-sql
tags: [sql]
domains: [product, marketing, finance]
tools: [postgresql, clickhouse, bigquery]
aliases: [CTE, WITH, common table expression, подзапрос, рекурсивный запрос, WITH RECURSIVE]
updated: 2026-12-02
---

## Кратко

**CTE** (common table expression) — именованный подзапрос, объявленный перед основным запросом через `WITH`. Он живёт только внутри этого запроса и читается как временная таблица.

Главная польза — читаемость. Вместо матрёшки из подзапросов запрос превращается в последовательность шагов сверху вниз: «взяли заказы → посчитали по пользователю → разметили сегменты → свели в отчёт». Каждый шаг можно проверить отдельно.

## Допущения

- CTE видны только в одном запросе: после точки с запятой их нет.
- Каждый следующий CTE может ссылаться на предыдущие.
- Хранить результат CTE или подставлять его как подзапрос, решает оптимизатор конкретной СУБД — см. «Типичные ошибки».

## Формула

```sql-template
WITH
    step_one AS (
        SELECT ...
    ),
    step_two AS (
        SELECT ... FROM step_one
    )
SELECT ...
FROM step_two;
```

Рекурсивный CTE состоит из стартовой части и шага, который ссылается на сам CTE; объединяются через `UNION ALL`, рекурсия останавливается, когда шаг не вернёт ни одной строки:

```sql-template
WITH RECURSIVE name AS (
    SELECT ...              -- стартовые строки
    UNION ALL
    SELECT ... FROM name    -- шаг
    WHERE ...               -- условие остановки
)
SELECT * FROM name;
```

## Пример

Доля выручки от клиентов с тремя и более заказами по месяцам. С подзапросами это три уровня вложенности, с CTE — три шага:

```sql
WITH orders_by_user AS (
    SELECT
        user_id,
        DATE_TRUNC('month', created_at)::date AS month,
        COUNT(*) AS orders,
        SUM(amount) AS revenue
    FROM orders
    WHERE status = 'completed'
    GROUP BY user_id, DATE_TRUNC('month', created_at)
),
segmented AS (
    SELECT
        month,
        revenue,
        CASE WHEN orders >= 3 THEN 'loyal' ELSE 'regular' END AS segment
    FROM orders_by_user
)
SELECT
    month,
    ROUND(100.0 * SUM(revenue) FILTER (WHERE segment = 'loyal') / SUM(revenue), 1) AS loyal_share_pct
FROM segmented
GROUP BY month
ORDER BY month;
```

Рекурсивный CTE пригодится для иерархий: категории каталога, структура отделов, реферальные цепочки. Вся ветка под категорией «Электроника»:

```sql
WITH RECURSIVE tree AS (
    SELECT id, parent_id, name, 1 AS depth
    FROM categories
    WHERE name = 'Электроника'
    UNION ALL
    SELECT c.id, c.parent_id, c.name, t.depth + 1
    FROM categories c
    JOIN tree t ON c.parent_id = t.id
)
SELECT * FROM tree
ORDER BY depth, name;
```

## Типичные ошибки

- **Считать, что CTE всегда кэшируется.** В PostgreSQL с 12-й версии CTE без побочных эффектов, который используется один раз, подставляется в запрос как обычный подзапрос; если он используется несколько раз — вычисляется один раз. Управлять этим можно явно: `AS MATERIALIZED` или `AS NOT MATERIALIZED`. В ClickHouse CTE подставляется заново в каждом месте использования, тяжёлый CTE, упомянутый трижды, посчитается трижды.
- **Фильтровать в конце.** Если условие `WHERE` можно применить в первом шаге, применяйте там: меньше строк пройдёт через все остальные.
- **Рекурсия без остановки.** Цикл в данных (категория — сама себе родитель) делает рекурсию бесконечной. Ограничивайте глубину условием вроде `WHERE t.depth < 20`.
- **CTE ради одного JOIN.** Шаг, который ничего не проясняет, только удлиняет запрос.

## Когда выбрать другое

- Промежуточный результат нужен в нескольких запросах — временная таблица (`CREATE TEMP TABLE`) или витрина.
- Нужно посчитать что-то «по окну» строк — [[data/sql/window-functions|оконные функции]], часто прямо внутри CTE.
- Запрос медленный — смотрите план выполнения, см. [[data/sql/optimization]].

## Источники

- [PostgreSQL: WITH Queries (Common Table Expressions)](https://www.postgresql.org/docs/current/queries-with.html)
- [ClickHouse: WITH Clause](https://clickhouse.com/docs/en/sql-reference/statements/select/with)
