---
title: RFM-сегментация на SQL
description: Разбить клиентов на сегменты по давности, частоте и сумме покупок одним запросом
type: recipe
level: intermediate
prerequisites:
  - data/sql/window-functions
  - data/sql/cte
related:
  - ml/clustering/k-means
  - metrics/product/churn
  - metrics/financial/ltv
tags: [sql, segmentation, crm]
tools: [postgresql]
domains: [sales, retail, marketing]
industries: [ecommerce, travel, restaurants]
aliases: [RFM, RFM-анализ, Recency Frequency Monetary]
updated: 2026-11-27
---

## Задача

Разделить клиентскую базу на понятные сегменты, чтобы работать с ними по-разному: VIP-программа для лучших, реактивация для уходящих, онбординг для новых. RFM оценивает каждого клиента по трём осям:

- **Recency** — как давно была последняя покупка. Показывает, «жив» ли клиент.
- **Frequency** — сколько покупок он сделал. Показывает вовлечённость.
- **Monetary** — сколько денег он принёс. Показывает ценность.

## Данные на входе

Таблица `orders`: `customer_id`, `order_id`, `order_date`, `order_amount`. Берём заказы за последние 365 дней.

## Решение

```sql
WITH customer_metrics AS (
    SELECT
        customer_id,
        CURRENT_DATE - MAX(order_date) AS recency_days,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(order_amount) AS monetary
    FROM orders
    WHERE order_date >= CURRENT_DATE - INTERVAL '365 days'
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT
        *,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency) AS f_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score
    FROM customer_metrics
)
SELECT
    *,
    CONCAT(r_score, f_score, m_score) AS rfm_cell,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'New'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At risk'
        WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2 THEN 'Lost'
        ELSE 'Others'
    END AS segment
FROM rfm_scores
ORDER BY r_score + f_score + m_score DESC;
```

Как это работает:

1. `customer_metrics` — базовые R, F, M для каждого клиента. Вычитание дат в PostgreSQL даёт число дней.
2. `rfm_scores` — `NTILE(5)` делит клиентов на пять равных по численности групп по каждой оси и выдаёт баллы от 1 до 5. Recency сортируется **по убыванию** дней, чтобы недавние покупатели получили 5.
3. Финальный запрос собирает код ячейки (например, `555` — лучшие клиенты) и присваивает сегмент по правилам `CASE`. Порядок условий важен: срабатывает первое подходящее.

## Как проверить результат

- В каждом балле примерно по 20% клиентов: `SELECT r_score, COUNT(*) FROM ... GROUP BY r_score`.
- У `Champions` средняя выручка должна быть кратно выше, чем у `Lost`. Если нет — проверьте направление сортировки.
- Сегменты не пересекаются, и их сумма равна числу клиентов.

## Варианты

**Пороги вместо квантилей.** `NTILE` удобен, но при сильно скошенной частоте (у большинства одна покупка) клиенты с одинаковым числом заказов попадают в разные баллы. Тогда задайте пороги вручную:

```sql-template
CASE
    WHEN frequency >= 10 THEN 5
    WHEN frequency >= 5 THEN 4
    WHEN frequency >= 3 THEN 3
    WHEN frequency = 2 THEN 2
    ELSE 1
END AS f_score
```

**Что считать Monetary.** Выручка, маржа и чистая прибыль дают разные сегменты. Если есть данные о марже — используйте её: клиент, покупающий только по скидкам, может приносить большой оборот и нулевую прибыль.

**Окно анализа.** Слишком короткое окно урезает Frequency, слишком длинное тянет устаревшее поведение. Ориентируйтесь на естественный цикл покупки: для продуктов питания — месяцы, для путешествий — пара лет.

**Ограничения метода.** RFM описывает прошлое и не предсказывает будущее. Для прогноза оттока и ценности клиента его дополняют моделями [[metrics/product/churn|оттока]] и [[metrics/financial/ltv|LTV]], а для сегментации по многим признакам — [[ml/clustering/k-means|кластеризацией]].

**Где применяют.** В e-commerce — для персональных акций и возврата «уснувших» покупателей. В путешествиях — Recency как давность последней поездки, Frequency как число бронирований, чтобы находить лояльных гостей для спецпредложений.
