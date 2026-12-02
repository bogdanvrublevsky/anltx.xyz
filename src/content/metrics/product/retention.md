---
title: Retention
description: Доля пользователей, которые вернулись в продукт через заданное время после первого визита
type: metric
level: basic
metric_level: L2
prerequisites:
  - methods/cohorts/cohort-analysis
related:
  - metrics/product/churn
  - metrics/product/dau-mau
  - metrics/financial/ltv
  - metrics/frameworks/metric-tree
industries: [social, streaming, b2b-saas, messengers, edtech, ecommerce]
domains: [product, gamedev, marketing]
aliases: [удержание, retention rate, N-day retention, D1, D7, D30, ретеншн]
updated: 2026-11-27
---

## Определение

**Retention дня N** — доля пользователей когорты, которые совершили целевое действие на N-й день после первого визита (или регистрации, установки, первой покупки). Когорта — все, кто пришёл в один день, неделю или месяц.

Retention помогает оценить, возвращаются ли пользователи к продукту. Кривая удержания обычно сначала снижается, а затем может выйти на плато. Такая форма говорит о доле аудитории, которая продолжает пользоваться продуктом; сама по себе она не объясняет причины удержания.

## Формула

$$
\text{Retention}_N = \frac{\text{пользователи когорты, активные в день } N}{\text{размер когорты}}
$$

Три способа считать «активен в день N» дают **разные числа** — всегда указывайте, какой используете:

| Вариант | Активен, если… | Где принят |
|---|---|---|
| Classic (N-day) | был активен ровно в день N | Мобильные приложения, игры: D1, D7, D30 |
| Rolling (unbounded) | был активен в день N или позже | Оценка «живых» пользователей |
| Bracket (range) | был активен в интервале, например дни 7–13 | Продукты с недельным циклом использования |

## SQL

Classic retention D1, D7, D30 по дневным когортам:

```sql
WITH first_seen AS (
    SELECT user_id, MIN(event_date) AS cohort_date
    FROM events
    GROUP BY user_id
),
activity AS (
    SELECT DISTINCT e.user_id, f.cohort_date, e.event_date - f.cohort_date AS day_number
    FROM events e
    JOIN first_seen f ON f.user_id = e.user_id
)
SELECT
    cohort_date,
    COUNT(DISTINCT user_id) AS cohort_size,
    COUNT(DISTINCT CASE WHEN day_number = 1 THEN user_id END) * 1.0 / COUNT(DISTINCT user_id) AS d1,
    COUNT(DISTINCT CASE WHEN day_number = 7 THEN user_id END) * 1.0 / COUNT(DISTINCT user_id) AS d7,
    COUNT(DISTINCT CASE WHEN day_number = 30 THEN user_id END) * 1.0 / COUNT(DISTINCT user_id) AS d30
FROM activity
GROUP BY cohort_date
ORDER BY cohort_date;
```

Полная когортная таблица по неделям — в рецепте [[methods/cohorts/cohort-retention-sql]].

## Место в дереве

Retention — промежуточная метрика уровня вовлечённости. Она растёт из качества онбординга и ценности ключевой функции и сама определяет [[metrics/financial/ltv|LTV]] и долю активной аудитории ([[metrics/product/dau-mau|DAU/MAU]]). В [[metrics/frameworks/metric-tree|дереве метрик]] обычно стоит между North Star и рычагами продукта.

## Контр-метрики

- **Качество активности.** Push-уведомления и письма поднимают D1, но если пользователь открыл приложение и сразу закрыл, ценности нет. Отслеживайте долю «значимых» сессий.
- **Отписки и удаления.** Агрессивные возвращающие механики повышают retention ценой оттока в будущем.
- **Состав когорт.** Рост retention после отключения дешёвого канала трафика — заслуга маркетинга, а не продукта.

## Типичные ошибки расчёта

- **Незавершённые когорты.** Пользователи, пришедшие 10 дней назад, ещё не могли вернуться на 30-й день. Исключайте их из расчёта D30, иначе метрика будет занижена.
- **Смешивание часовых поясов.** «День 1» по UTC и по локальному времени дают разные числа, особенно для вечерних регистраций.
- **Неопределённое «активное действие».** Открытие приложения, просмотр контента и покупка дают очень разные кривые. Зафиксируйте определение в словаре метрик.
- **Средний retention по когортам разного размера.** Усредняйте взвешенно (суммой возвратов по сумме когорт), а не средним из долей.
