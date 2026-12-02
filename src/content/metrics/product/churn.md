---
title: Churn — отток
description: Доля клиентов, которые перестали пользоваться продуктом или платить за него за период
type: metric
level: basic
metric_level: L2
prerequisites:
  - metrics/product/retention
related:
  - metrics/financial/ltv
  - metrics/financial/nrr
  - methods/segmentation/rfm
  - methods/cohorts/cohort-analysis
industries: [b2b-saas, streaming, fintech, messengers, edtech]
domains: [product, sales, finance]
aliases: [отток, churn rate, коэффициент оттока, customer churn]
updated: 2026-11-27
---

## Определение

**Churn rate** — доля клиентов, бывших активными в начале периода, которые ушли к его концу. Это обратная сторона [[metrics/product/retention|удержания]]: retention смотрит, кто вернулся, churn — кто перестал.

Что значит «ушёл», зависит от модели бизнеса:

| Модель | Клиент ушёл, если… |
|---|---|
| Подписка (SaaS, стриминг) | Отменил подписку или не продлил её |
| Транзакционная (магазин, доставка) | Не совершал покупок дольше порога, например 90 дней |
| Бесплатный продукт | Не был активен дольше порога |

В подписках отток **явный** — у него есть дата. В остальных моделях он **неявный**, и выбор порога меняет число в разы.

## Формула

$$
\text{Churn}_t = \frac{\text{клиенты, ушедшие за период } t}{\text{клиенты на начало периода } t}
$$

Новых клиентов, пришедших в течение периода, в знаменатель не включают. Месячный и годовой отток связаны не линейно:

$$
\text{Churn}_{\text{год}} = 1 - (1 - \text{Churn}_{\text{мес}})^{12}
$$

При месячном оттоке 5% за год уходит 46% базы, а не 60%.

Для подписок с одинаковой ценой ожидаемое время жизни клиента — примерно $1 / \text{Churn}$: при 5% в месяц это 20 месяцев. Это основа простой оценки [[metrics/financial/ltv|LTV]].

## SQL

Месячный отток подписчиков:

```sql
WITH months AS (
    SELECT generate_series(DATE '2026-01-01', DATE '2026-10-01', INTERVAL '1 month')::date AS month_start
)
SELECT
    m.month_start,
    COUNT(*) FILTER (
        WHERE s.started_at < m.month_start
          AND (s.cancelled_at IS NULL OR s.cancelled_at >= m.month_start)
    ) AS active_at_start,
    COUNT(*) FILTER (
        WHERE s.started_at < m.month_start
          AND s.cancelled_at >= m.month_start
          AND s.cancelled_at < m.month_start + INTERVAL '1 month'
    ) AS churned,
    ROUND(100.0 * COUNT(*) FILTER (
        WHERE s.started_at < m.month_start
          AND s.cancelled_at >= m.month_start
          AND s.cancelled_at < m.month_start + INTERVAL '1 month'
    ) / NULLIF(COUNT(*) FILTER (
        WHERE s.started_at < m.month_start
          AND (s.cancelled_at IS NULL OR s.cancelled_at >= m.month_start)
    ), 0), 2) AS churn_pct
FROM months m
CROSS JOIN subscriptions s
GROUP BY m.month_start
ORDER BY m.month_start;
```

## Место в дереве

Отток — ограничитель роста: при постоянном притоке новых клиентов база перестаёт расти, когда число уходящих сравнивается с числом приходящих. Поэтому в [[metrics/frameworks/metric-tree|дереве метрик]] подписочного бизнеса churn стоит рядом с привлечением как второй главный рычаг выручки, а в B2B его дополняют денежной метрикой [[metrics/financial/nrr|NRR]].

## Контр-метрики

- **Выручка удержанных.** Скидки за отказ от отмены снижают отток, но и выручку. Смотрите на revenue churn, а не только на количество клиентов.
- **Удовлетворённость.** Усложнённая отмена подписки снижает churn, но увеличивает жалобы и возвраты.
- **Качество привлечения.** Отток новых когорт растёт, если маркетинг приводит нецелевую аудиторию, — это проблема привлечения, а не продукта.

## Типичные ошибки расчёта

- **Новые клиенты в знаменателе.** Пришедшие и ушедшие внутри месяца искажают долю. Знаменатель — только активные на начало периода.
- **Средний отток по месяцам с разной базой.** Усредняйте взвешенно или считайте по когортам.
- **Неявный отток без учёта сезонности.** Порог «нет покупок 30 дней» для товаров, которые покупают раз в квартал, запишет в отток почти всех.
- **Путать customer churn и revenue churn.** Ушли 10% мелких клиентов — это 10% клиентского оттока, но, возможно, 2% выручки.
