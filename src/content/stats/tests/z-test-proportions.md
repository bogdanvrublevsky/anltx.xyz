---
title: z-тест для долей
description: Проверка гипотезы о равенстве конверсий или других долей в двух группах
type: reference
level: basic
prerequisites:
  - stats/hypothesis-testing/p-value
  - math/distributions/binomial
related:
  - stats/tests/chi-square
  - stats/tests/fisher-exact
  - experiments/design/sample-size
  - metrics/product/funnel-conversion
tags: [ab-testing, parametric-tests, conversion]
domains: [product, marketing, web]
tools: [python, statsmodels]
aliases: [z-тест, z-test for proportions, тест для конверсий, two-proportion z-test]
updated: 2026-11-27
---

## Кратко

**z-тест для долей** — стандартный способ сравнить конверсии в A/B-тесте: доля купивших, доля кликнувших, доля вернувшихся на 7-й день.

Каждый пользователь либо совершил действие (1), либо нет (0), поэтому число успехов в группе подчиняется [[math/distributions/binomial|биномиальному распределению]]. На больших выборках доля распределена почти нормально, и разницу долей можно сравнить через z-статистику.

## Допущения

- Пользователи независимы и каждый учтён один раз.
- Конверсия считается **на единицу рандомизации**. «Заказы / сессии» при рандомизации по пользователям — это уже [[experiments/analysis/ratio-metrics|ratio-метрика]], для неё z-тест неверен.
- Выборка достаточна: ожидаемое число успехов и неуспехов в каждой группе не меньше ~10. Иначе используйте [[stats/tests/fisher-exact]].

## Формула

$$
z = \frac{\hat{p}_B - \hat{p}_A}{\sqrt{\hat{p}(1-\hat{p})\left(\frac{1}{n_A} + \frac{1}{n_B}\right)}}, \qquad \hat{p} = \frac{x_A + x_B}{n_A + n_B}
$$

Здесь $x$ — число конверсий, $\hat{p}$ — объединённая доля, которая используется потому, что при $H_0$ доли равны. Двусторонний p-value: $2(1 - \Phi(|z|))$.

Для доверительного интервала разницы используют необъединённую ошибку: $\sqrt{\hat p_A(1-\hat p_A)/n_A + \hat p_B(1-\hat p_B)/n_B}$.

## Пример

Новый лендинг: A — 480 заявок из 12 000 (4,0%), B — 552 из 12 000 (4,6%).

$$
\hat p = \frac{1032}{24000} = 0{,}043, \quad z = \frac{0{,}006}{\sqrt{0{,}043 \cdot 0{,}957 \cdot \frac{2}{12000}}} \approx 2{,}29, \quad p \approx 0{,}022
$$

```python
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep

stat, p_value = proportions_ztest(count=[552, 480], nobs=[12000, 12000])
low, high = confint_proportions_2indep(552, 12000, 480, 12000, method="wald")
```

Или в SQL — посчитать доли и z прямо в хранилище:

```sql
WITH groups AS (
    SELECT
        variant,
        COUNT(*) AS users,
        SUM(CASE WHEN converted THEN 1 ELSE 0 END) AS conversions
    FROM experiment_users
    GROUP BY variant
),
pooled AS (
    SELECT SUM(conversions) * 1.0 / SUM(users) AS p FROM groups
)
SELECT
    (b.conversions * 1.0 / b.users - a.conversions * 1.0 / a.users)
    / SQRT(p.p * (1 - p.p) * (1.0 / a.users + 1.0 / b.users)) AS z
FROM groups a, groups b, pooled p
WHERE a.variant = 'A' AND b.variant = 'B';
```

## Типичные ошибки

- **Считать конверсию по событиям**, когда рандомизировали пользователей. Один пользователь с 30 сессиями становится 30 «независимыми» наблюдениями — ложных побед становится в разы больше.
- **Сравнивать относительный рост без абсолютного.** «+15% к конверсии» на базе 0,4% — это 0,06 п. п., и для такого эффекта нужна огромная выборка.
- **Смотреть на p-value каждый день** и остановиться при первом $p < 0{,}05$ — см. [[experiments/pitfalls/peeking]].

## Когда выбрать другое

- Мало данных или редкое событие — [[stats/tests/fisher-exact]].
- Больше двух групп или категорий — [[stats/tests/chi-square]]. Для двух групп хи-квадрат без поправки даёт тот же p-value: $\chi^2 = z^2$.
- Метрика «сумма / количество» — [[experiments/analysis/delta-method]] или [[stats/estimation/bootstrap]].

## Источники

- Agresti A. *Categorical Data Analysis*. 3rd ed., Wiley, 2013.
- [Документация statsmodels: proportions_ztest](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportions_ztest.html)
