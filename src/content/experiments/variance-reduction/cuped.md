---
title: CUPED
description: Снижение дисперсии метрики в A/B-тесте с помощью данных о пользователях до эксперимента
type: reference
level: advanced
prerequisites:
  - stats/hypothesis-testing/power
  - stats/regression/linear
  - math/random-variables/covariance-correlation
related:
  - experiments/variance-reduction/stratification
  - experiments/design/sample-size
  - experiments/analysis/delta-method
tags: [ab-testing, variance-reduction]
domains: [product, marketing]
tools: [python, postgresql]
aliases: [Controlled-experiment Using Pre-Experiment Data, CUPAC, ковариата, снижение дисперсии]
updated: 2026-12-04
---

## Кратко

**CUPED** убирает из метрики ту часть разброса, которую можно предсказать по поведению пользователя **до** теста. Тот, кто много тратил в прошлом месяце, скорее всего, много потратит и в этом — эта разница между пользователями не связана с тестом, но раздувает дисперсию и съедает [[stats/hypothesis-testing/power|мощность]].

Сократив дисперсию на 30–50%, CUPED позволяет на столько же сократить выборку или длительность теста при тех же $\alpha$ и мощности.

## Допущения

- Ковариата $X$ измерена **до начала теста** и поэтому не зависит от группы. Если взять метрику за время теста, эффект частично «вычтется» и оценка сместится.
- $X$ коррелирует с метрикой $Y$. Выигрыш равен $\rho^2$: при корреляции 0,7 дисперсия падает на 49%, при 0,3 — всего на 9%.
- Для новых пользователей без истории $X$ подставляют константу (например, 0 или среднее) — они просто не получают выигрыша.

## Формула

$$
Y_{\text{cuped}} = Y - \theta\,(X - \bar{X}), \qquad \theta = \frac{\operatorname{cov}(X, Y)}{\operatorname{var}(X)}
$$

$\theta$ считают по объединённым данным обеих групп. Среднее скорректированной метрики остаётся тем же, а дисперсия уменьшается:

$$
\operatorname{var}(Y_{\text{cuped}}) = \operatorname{var}(Y)\,(1 - \rho^2)
$$

Дальше сравнивают $Y_{\text{cuped}}$ между группами обычным [[stats/tests/t-test|t-тестом]]. Это эквивалентно линейной регрессии $Y \sim \text{group} + X$.

## Пример

Метрика — выручка на пользователя за 14 дней теста. Ковариата — выручка того же пользователя за 14 дней до теста. В тесте 20 000 пользователей, платят около 30%, вариант B поднимает выручку на 6%.

| Что | Без CUPED | С CUPED |
|---|---|---|
| Средняя выручка A / B | 375 / 387 ₽ | те же |
| p-value | 0,38 | 0,021 |
| Дисперсия метрики | 100% | 45% |

Корреляция выручки до и во время теста — около 0,74, поэтому дисперсия падает примерно на $0{,}74^2 \approx 55\%$. Тот же эффект, который обычный t-тест не различает, после CUPED становится значимым: тест с тем же трафиком стал чувствительнее, как будто пользователей вдвое больше.

```python
import numpy as np
from scipy import stats

rng = np.random.default_rng(1)
n = 20_000
paid = rng.random(n) < 0.3
level = rng.lognormal(np.log(800), 0.8, n)
x = np.where(paid, level * rng.lognormal(0, 0.5, n), 0.0)
y = np.where(paid, level * rng.lognormal(0, 0.5, n), 0.0)
in_b = rng.random(n) < 0.5
y = np.where(in_b, y * 1.06, y)

def cuped(y, x):
    theta = np.cov(x, y)[0, 1] / np.var(x, ddof=1)
    return y - theta * (x - x.mean())

adjusted = cuped(y, x)
print(y[~in_b].mean(), y[in_b].mean())
print(stats.ttest_ind(y[in_b], y[~in_b], equal_var=False).pvalue)
print(stats.ttest_ind(adjusted[in_b], adjusted[~in_b], equal_var=False).pvalue)
print(np.corrcoef(x, y)[0, 1], 1 - adjusted.var() / y.var())
```

$\theta$ считается один раз по всем пользователям, а не отдельно по группам.

То же в SQL — посчитать $\theta$ и скорректированную метрику:

```sql
WITH stats AS (
    SELECT
        COVAR_SAMP(pre_revenue, revenue) / VAR_SAMP(pre_revenue) AS theta,
        AVG(pre_revenue) AS pre_mean
    FROM experiment_users
)
SELECT
    variant,
    AVG(revenue) AS revenue,
    AVG(revenue - s.theta * (pre_revenue - s.pre_mean)) AS revenue_cuped,
    VAR_SAMP(revenue - s.theta * (pre_revenue - s.pre_mean)) AS variance_cuped
FROM experiment_users
CROSS JOIN stats s
GROUP BY variant;
```

## Типичные ошибки

- **Ковариата из периода теста.** Самая опасная ошибка — она смещает оценку эффекта.
- **Разные $\theta$ для групп.** Считайте один коэффициент по всем данным, иначе разница средних перестанет быть несмещённой.
- **Ждать чуда при слабой корреляции.** Для новых продуктов и метрик с редкими событиями выигрыш может быть почти нулевым. Проверьте $\rho$ на исторических данных до того, как закладывать CUPED в расчёт длительности.
- **Ratio-метрики** (средний чек на заказ) требуют линеаризации или [[experiments/analysis/delta-method|дельта-метода]] до применения CUPED.

## Когда выбрать другое

- Истории у пользователей нет, но есть сильные категориальные признаки (страна, платформа) — [[experiments/variance-reduction/stratification|стратификация]].
- Можно предсказать метрику ML-моделью по многим признакам — CUPAC: тот же CUPED, но с прогнозом модели в роли $X$.

## Источники

- Deng A., Xu Y., Kohavi R., Walker T. [Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data](https://doi.org/10.1145/2433396.2433413). WSDM, 2013.
- Li J., Tang Y., Bauman J. [Improving Experimental Power through Control Using Predictions as Covariate (CUPAC)](https://careersatdoordash.com/blog/improving-experimental-power-through-control-using-predictions-as-covariate-cupac/). DoorDash Engineering, 2020.
