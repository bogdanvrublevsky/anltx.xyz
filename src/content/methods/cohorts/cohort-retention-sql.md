---
title: Когортная таблица retention в SQL
description: Запрос, который строит треугольник удержания по неделям регистрации — готовый к выгрузке в BI
type: recipe
level: intermediate
prerequisites:
  - metrics/product/retention
  - data/sql/window-functions
  - data/sql/cte
related:
  - methods/cohorts/cohort-analysis
  - metrics/product/churn
tags: [sql, retention, cohorts]
tools: [postgresql, clickhouse]
domains: [product]
aliases: [cohort table, когортный анализ в SQL, треугольник retention]
updated: 2026-11-27
---

## Задача

Построить классическую когортную таблицу: строки — недели первого визита, столбцы — номер недели жизни (0, 1, 2…), в ячейках — доля пользователей когорты, активных в эту неделю. Такая таблица показывает, улучшается ли удержание у новых когорт по сравнению со старыми.

## Данные на входе

Таблица событий `events` с одной строкой на действие:

| user_id | event_time | event_name |
|---|---|---|
| 101 | 2026-10-05 14:02:11 | app_open |
| 101 | 2026-10-13 09:40:55 | purchase |
| 102 | 2026-10-06 21:15:03 | app_open |

## Решение

PostgreSQL:

```sql
WITH user_weeks AS (
    SELECT DISTINCT
        user_id,
        DATE_TRUNC('week', event_time)::date AS activity_week
    FROM events
    WHERE event_time >= DATE '2026-08-01'
),
cohorts AS (
    SELECT
        user_id,
        activity_week,
        MIN(activity_week) OVER (PARTITION BY user_id) AS cohort_week
    FROM user_weeks
),
counts AS (
    SELECT
        cohort_week,
        (activity_week - cohort_week) / 7 AS week_number,
        COUNT(*) AS active_users
    FROM cohorts
    GROUP BY cohort_week, week_number
)
SELECT
    cohort_week,
    week_number,
    active_users,
    FIRST_VALUE(active_users) OVER (PARTITION BY cohort_week ORDER BY week_number) AS cohort_size,
    ROUND(100.0 * active_users / FIRST_VALUE(active_users) OVER (PARTITION BY cohort_week ORDER BY week_number), 1) AS retention_pct
FROM counts
ORDER BY cohort_week, week_number;
```

Как это работает:

1. `user_weeks` — по одной строке на пользователя и неделю, в которую он был активен; `DISTINCT` убирает повторные события внутри недели.
2. `cohorts` — [[data/sql/window-functions|оконная функция]] `MIN() OVER (PARTITION BY user_id)` находит первую неделю пользователя, не схлопывая строки.
3. `counts` — сколько пользователей каждой когорты активны в каждую неделю жизни. Разница дат в PostgreSQL — целое число дней, делим на 7.
4. Финальный `SELECT` делит на размер когорты — число активных в неделю 0, которое берём через `FIRST_VALUE`.

Результат в «длинном» формате удобно отдать в BI-систему и развернуть в сводную таблицу: `cohort_week` в строки, `week_number` в столбцы, `retention_pct` в значения.

## Как проверить результат

- В неделе 0 retention каждой когорты равен 100%.
- Сумма `cohort_size` по всем когортам равна числу уникальных пользователей за период: `SELECT COUNT(DISTINCT user_id) FROM events WHERE ...`.
- Внутри когорты retention при classic-подходе обычно монотонно падает. Небольшие подъёмы бывают из-за сезонности, но резкий скачок — повод проверить данные.
- Последние когорты содержат меньше столбцов: у них ещё не прошло столько недель.

## Варианты

**ClickHouse** — то же без оконных функций, через `min` в подзапросе и `dateDiff`:

```clickhouse
WITH cohorts AS (
    SELECT user_id, min(toMonday(event_time)) AS cohort_week
    FROM events
    GROUP BY user_id
)
SELECT
    c.cohort_week,
    intDiv(dateDiff('day', c.cohort_week, toMonday(e.event_time)), 7) AS week_number,
    uniqExact(e.user_id) AS active_users
FROM events AS e
INNER JOIN cohorts AS c USING (user_id)
GROUP BY c.cohort_week, week_number
ORDER BY c.cohort_week, week_number;
```

**Другие определения:**

- Retention по выручке вместо пользователей — замените `COUNT(*)` на сумму оплат и делите на выручку недели 0.
- Rolling retention — активным в неделю N считать того, у кого последняя активность в неделе N или позже: `MAX(activity_week) OVER (PARTITION BY user_id) >= ...`.
- Когорты по каналу привлечения — добавьте `source` в `cohorts` и в `GROUP BY`.
