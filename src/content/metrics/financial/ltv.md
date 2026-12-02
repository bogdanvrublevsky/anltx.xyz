---
title: LTV
description: Сколько денег приносит клиент за всё время, пока остаётся клиентом, и как это посчитать по когортам
type: metric
level: intermediate
metric_level: L1
prerequisites:
  - metrics/product/retention
  - metrics/product/churn
  - metrics/financial/arpu
related:
  - metrics/financial/cac
  - metrics/financial/unit-economics
  - methods/cohorts/cohort-analysis
  - metrics/financial/nrr
industries: [b2b-saas, streaming, ecommerce, fintech, edtech, marketplace]
domains: [finance, marketing, product]
tools: [postgresql]
aliases: [lifetime value, CLV, CLTV, customer lifetime value, пожизненная ценность клиента, ценность клиента]
updated: 2026-12-02
---

## Определение

**LTV** (lifetime value) — валовая прибыль, которую клиент приносит за всё время жизни в продукте. Главное применение — понять, сколько можно потратить на привлечение: если [[metrics/financial/cac|CAC]] больше LTV, каждый новый клиент делает бизнес беднее.

Считают LTV двумя способами:

- **Прогнозом по формуле** — из среднего дохода и оттока. Быстро, но предполагает, что отток постоянен.
- **По когортам** — накопленный доход на клиента когорты за 1, 3, 6, 12 месяцев. Честно, но для свежих когорт известна только начальная часть кривой.

В расчёт берут **маржу**, а не выручку: себестоимость, комиссии платёжных систем и возвраты уже вычтены.

## Формула

Простая формула для подписки, где клиент каждый месяц приносит маржу $m$ и уходит с вероятностью $c$ ([[metrics/product/churn|churn]]):

$$
\text{LTV} = \sum_{t=0}^{\infty} m\,(1 - c)^t = \frac{m}{c}
$$

$m$ обычно считают как [[metrics/financial/arpu|ARPU]] × маржинальность. Пример: ARPU 500 ₽ в месяц, маржинальность 60%, месячный отток 5%:

$$
\text{LTV} = \frac{500 \cdot 0{,}6}{0{,}05} = 6000 \text{ ₽}
$$

Деньги через два года стоят меньше сегодняшних. С дисконтом $d$ в месяц:

$$
\text{LTV} = \sum_{t=0}^{\infty} m\,\frac{(1 - c)^t}{(1 + d)^t} = m\,\frac{1 + d}{c + d}
$$

При $d = 1\%$ в месяц тот же клиент стоит $300 \cdot 1{,}01 / 0{,}06 = 5050$ ₽ — на 16% меньше.

Отношение **LTV / CAC** показывает окупаемость привлечения. Распространённый ориентир для подписочного бизнеса — не меньше 3, но ориентир зависит от рынка и того, как быстро окупается CAC.

## SQL

Накопленная маржа на клиента по месячным когортам — кривая LTV:

```sql
WITH first_paid AS (
    SELECT user_id, DATE_TRUNC('month', MIN(paid_at))::date AS cohort
    FROM payments
    GROUP BY user_id
),
cohort_size AS (
    SELECT cohort, COUNT(*) AS clients
    FROM first_paid
    GROUP BY cohort
),
monthly AS (
    SELECT
        f.cohort,
        (EXTRACT(YEAR FROM AGE(DATE_TRUNC('month', p.paid_at), f.cohort)) * 12
            + EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', p.paid_at), f.cohort)))::int AS month_number,
        SUM(p.amount - p.cost) AS margin
    FROM payments p
    JOIN first_paid f USING (user_id)
    GROUP BY 1, 2
)
SELECT
    m.cohort,
    m.month_number,
    s.clients,
    ROUND(SUM(m.margin) OVER (PARTITION BY m.cohort ORDER BY m.month_number) / s.clients, 2) AS ltv_to_date
FROM monthly m
JOIN cohort_size s USING (cohort)
ORDER BY m.cohort, m.month_number;
```

Если в каком-то месяце когорта ничего не заплатила, строки для него не будет — для графика дополните месяцы через `generate_series`. Подробнее о когортных таблицах — в [[methods/cohorts/cohort-retention-sql]].

## Место в дереве

LTV раскладывается на доход на клиента и время его жизни, поэтому в [[metrics/frameworks/metric-tree|дереве метрик]] под ним стоят [[metrics/financial/arpu|ARPU]], [[metrics/product/retention|retention]] и маржинальность. Над ним — [[metrics/financial/unit-economics|юнит-экономика]]: LTV − CAC и есть прибыль с одного привлечённого клиента.

## Контр-метрики

- **CAC и срок окупаемости.** Рост LTV, купленный дорогим привлечением, ничего не меняет в юнит-экономике.
- **Выручка, а не только маржа.** Повышение цены поднимает LTV в формуле, но может уронить конверсию в оплату.
- **Ранний retention.** Прогноз LTV новых когорт опирается на первые месяцы; если они просели, формула на старом оттоке завышает LTV.

## Типичные ошибки расчёта

- **Выручка вместо маржи.** Маркетплейс с GMV-LTV в 10 000 ₽ и комиссией 15% зарабатывает на клиенте 1500 ₽, и именно с этим числом надо сравнивать CAC.
- **Средний отток по всей базе.** Старые клиенты уходят реже новых. Формула $m / c$ с оттоком всей базы завышает LTV только что пришедших.
- **Обрезанные когорты.** Свежая когорта ещё не прожила год, её «LTV за 12 месяцев» неизвестен, а не мал. Сравнивайте когорты на одинаковом горизонте.
- **LTV по всем клиентам вместо каналов.** Средний LTV скрывает, что клиенты из одного канала окупаются, а из другого нет. Считайте LTV и CAC по каналу привлечения.
