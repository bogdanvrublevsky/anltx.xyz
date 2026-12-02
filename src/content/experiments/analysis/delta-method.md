---
title: Дельта-метод
description: Как правильно посчитать дисперсию ratio-метрики вроде CTR или среднего чека, когда рандомизировали пользователей
type: reference
level: advanced
prerequisites:
  - experiments/analysis/ratio-metrics
  - stats/estimation/standard-error
  - math/random-variables/covariance-correlation
related:
  - stats/estimation/bootstrap
  - experiments/analysis/bucketing
  - experiments/variance-reduction/cuped
tags: [ab-testing, ratio-metrics]
domains: [product, marketing, web]
tools: [python, postgresql]
aliases: [delta method, линеаризация, дисперсия отношения]
updated: 2026-11-27
---

## Кратко

Многие метрики A/B-тестов — **отношения сумм**: CTR = клики / показы, средний чек = выручка / заказы, глубина = просмотры / сессии. При этом рандомизируют пользователей, а у одного пользователя много показов и заказов, и они зависимы.

Если считать такую метрику как обычное среднее по показам, стандартная ошибка получится **заниженной**, и тест будет находить «эффекты» там, где их нет. **Дельта-метод** даёт правильную дисперсию отношения через суммы по пользователям — без ресэмплинга, одной формулой.

## Допущения

- Метрика имеет вид $R = \bar{Y} / \bar{X}$, где $Y_i$ и $X_i$ — суммы числителя и знаменателя **по пользователю** $i$.
- Пользователи независимы; зависимость внутри пользователя учитывается автоматически.
- Выборка большая (тысячи пользователей), а среднее знаменателя далеко от нуля.

## Формула

Разложение Тейлора первого порядка для отношения средних даёт:

$$
\operatorname{Var}\left(\frac{\bar{Y}}{\bar{X}}\right) \approx \frac{1}{n\,\mu_X^2}\left(\sigma_Y^2 - 2\,\frac{\mu_Y}{\mu_X}\,\sigma_{XY} + \frac{\mu_Y^2}{\mu_X^2}\,\sigma_X^2\right)
$$

где $\mu$ и $\sigma^2$ — средние и дисперсии сумм на пользователя, $\sigma_{XY}$ — их ковариация, $n$ — число пользователей. Дальше всё как в обычном z-тесте:

$$
z = \frac{R_B - R_A}{\sqrt{\operatorname{Var}(R_A) + \operatorname{Var}(R_B)}}
$$

## Пример

Сравниваем CTR рекомендаций. По каждому пользователю есть число показов `views` и кликов `clicks`.

```python
import numpy as np
from scipy import stats

def ratio_variance(numerator, denominator):
    n = len(numerator)
    mean_x, mean_y = denominator.mean(), numerator.mean()
    var_x, var_y = denominator.var(ddof=1), numerator.var(ddof=1)
    cov_xy = np.cov(denominator, numerator)[0, 1]
    ratio = mean_y / mean_x
    return (var_y - 2 * ratio * cov_xy + ratio ** 2 * var_x) / (n * mean_x ** 2)

def delta_test(clicks_a, views_a, clicks_b, views_b):
    ratio_a = clicks_a.sum() / views_a.sum()
    ratio_b = clicks_b.sum() / views_b.sum()
    se = np.sqrt(ratio_variance(clicks_a, views_a) + ratio_variance(clicks_b, views_b))
    z = (ratio_b - ratio_a) / se
    return ratio_b - ratio_a, 2 * stats.norm.sf(abs(z))
```

То же в SQL — агрегаты для формулы считаются одним проходом:

```sql
WITH per_user AS (
    SELECT variant, user_id, SUM(clicks) AS y, SUM(views) AS x
    FROM recommendation_events
    GROUP BY variant, user_id
)
SELECT
    variant,
    SUM(y) * 1.0 / SUM(x) AS ctr,
    (VAR_SAMP(y)
        - 2 * (AVG(y) / AVG(x)) * COVAR_SAMP(x, y)
        + POWER(AVG(y) / AVG(x), 2) * VAR_SAMP(x))
        / (COUNT(*) * POWER(AVG(x), 2)) AS ctr_variance
FROM per_user
GROUP BY variant;
```

## Типичные ошибки

- **t-тест по показам или заказам.** Каждый показ считается независимым наблюдением, дисперсия занижается в разы, ложных побед становится много больше 5%.
- **Среднее из пользовательских CTR** вместо отношения сумм. Это другая метрика: она даёт одинаковый вес пользователю с одним показом и пользователю с тысячей. Иногда это и нужно, но тогда это обычное среднее, и решать это надо осознанно.
- **Забыть ковариацию.** Клики и показы сильно положительно коррелируют; без слагаемого $\sigma_{XY}$ дисперсия будет завышена, и тест потеряет мощность.

## Когда выбрать другое

- Нужна пользовательская метрика для CUPED или регрессии — **линеаризация**: $L_i = Y_i - R_A X_i$, где $R_A$ — отношение в контроле. Средние $L$ сравнивают обычным t-тестом; при стандартных условиях это даёт ту же оценку дисперсии первого порядка, что и дельта-метод. К $L$ можно применить [[experiments/variance-reduction/cuped]].
- Метрика сложнее отношения (медиана чека, перцентиль) — [[stats/estimation/bootstrap|бутстреп по пользователям]].
- Пользователей очень много, нужна скорость — [[experiments/analysis/bucketing|бакетизация]].

## Источники

- Deng A., Knoblich U., Lu J. [Applying the Delta Method in Metric Analytics: A Practical Guide with Novel Ideas](https://doi.org/10.1145/3219819.3219919). KDD, 2018.
- Budylin R., Drutsa A., Katsev I., Tsoy V. [Consistent Transformation of Ratio Metrics for Efficient Online Controlled Experiments](https://doi.org/10.1145/3159652.3159699). WSDM, 2018.
