---
title: Однофакторный ANOVA
description: Как одной проверкой узнать, различаются ли средние в трёх и более группах, и что делать дальше
type: reference
level: basic
prerequisites:
  - stats/tests/t-test
  - stats/hypothesis-testing/p-value
  - math/random-variables/variance
related:
  - stats/anova/post-hoc
  - stats/anova/two-way
  - stats/tests/welch
  - stats/tests/kruskal-wallis
  - stats/multiple-comparisons/bonferroni
tags: [ab-testing, parametric-tests]
domains: [product, marketing]
tools: [python, scipy, statsmodels, postgresql]
aliases: [ANOVA, one-way ANOVA, дисперсионный анализ, F-тест, F-критерий, A/B/n-тест, анализ дисперсии]
updated: 2026-12-02
---

## Кратко

**Однофакторный ANOVA** (analysis of variance) проверяет, различаются ли средние значения метрики в трёх и более группах. Типичная задача — A/B/n-тест: контроль и две-три новые версии экрана, и нужно понять, есть ли разница хоть где-то.

Нулевая гипотеза: все средние равны, $H_0: \mu_1 = \mu_2 = \dots = \mu_k$. Альтернатива — хотя бы одно среднее отличается от остальных.

Идея в названии: тест сравнивает две дисперсии.

- **Разброс между группами** — насколько средние групп отличаются от общего среднего.
- **Разброс внутри групп** — насколько пользователи отличаются друг от друга в пределах одной группы. Это фоновый шум.

Если групповые средние разбросаны сильнее, чем можно объяснить шумом, — средние, скорее всего, действительно различаются. Отношение этих двух разбросов и есть статистика $F$.

> [!tip] Зачем не сделать три t-теста
> При трёх группах попарных сравнений три. Каждое с $\alpha = 0{,}05$ даёт свой шанс ложной тревоги, и вместе он вырастает примерно до 14%. ANOVA отвечает на общий вопрос одной проверкой с честными 5%. Подробнее о проблеме — в [[stats/multiple-comparisons/bonferroni]].

ANOVA говорит только **есть ли** разница, но не **где** она. Чтобы найти, какие пары групп различаются, после значимого ANOVA делают [[stats/anova/post-hoc|post-hoc сравнения]].

## Допущения

- **Независимость наблюдений.** Как и в [[stats/tests/t-test|t-тесте]], самое важное условие. Одна строка — один пользователь, а не заказ или сессия.
- **Нормальность групповых средних**, а не самих данных. На выборках в тысячи пользователей её обеспечивает [[math/limit-theorems/clt|ЦПТ]], даже если метрика сильно скошена.
- **Равенство дисперсий в группах.** Классический ANOVA на него опирается, и при разных дисперсиях и разных размерах групп ошибается. Если сомневаетесь, берите **ANOVA Уэлча** — он не требует равенства дисперсий, как и [[stats/tests/welch|t-тест Уэлча]].

## Формула

Пусть $k$ групп, в группе $i$ — $n_i$ наблюдений со средним $\bar{x}_i$ и дисперсией $s_i^2$, всего $N$ наблюдений с общим средним $\bar{x}$.

Межгрупповая сумма квадратов — насколько средние групп отличаются от общего:

$$
SS_{between} = \sum_{i=1}^{k} n_i (\bar{x}_i - \bar{x})^2
$$

Внутригрупповая сумма квадратов — шум внутри групп:

$$
SS_{within} = \sum_{i=1}^{k} (n_i - 1)\, s_i^2
$$

Каждую сумму делят на её число степеней свободы и получают средние квадраты, а их отношение — статистику:

$$
F = \frac{MS_{between}}{MS_{within}} = \frac{SS_{between} / (k - 1)}{SS_{within} / (N - k)}
$$

При верной $H_0$ статистика имеет F-распределение с $(k-1,\ N-k)$ степенями свободы. Значение около 1 — средние различаются не больше, чем позволяет шум. Чем больше $F$, тем меньше p-value.

Размер эффекта показывает **η²** — доля всей изменчивости, которую объясняет принадлежность к группе:

$$
\eta^2 = \frac{SS_{between}}{SS_{between} + SS_{within}}
$$

При двух группах ANOVA совпадает с классическим t-тестом: $F = t^2$, p-value одинаковые.

## Пример

Тестируем три варианта показа цен в корзине. Метрика — средний чек на пользователя, в каждой группе по 3000 человек.

| Группа | $n$ | Средний чек, ₽ | Стандартное отклонение, ₽ |
|---|---|---|---|
| A (контроль) | 3000 | 1840 | 950 |
| B | 3000 | 1870 | 970 |
| C | 3000 | 1905 | 990 |

Общее среднее при равных группах — среднее из трёх: $\bar{x} = 1871{,}67$.

$$
SS_{between} = 3000 \cdot \left(31{,}67^2 + 1{,}67^2 + 33{,}33^2\right) = 6\,350\,000
$$

$$
SS_{within} = 2999 \cdot \left(950^2 + 970^2 + 990^2\right) = 8\,467\,676\,500
$$

$$
F = \frac{6\,350\,000 / 2}{8\,467\,676\,500 / 8997} = \frac{3\,175\,000}{941\,167} \approx 3{,}37, \qquad p \approx 0{,}034
$$

На уровне $\alpha = 0{,}05$ отвергаем $H_0$: хотя бы один вариант отличается. При этом $\eta^2 \approx 0{,}00075$ — группа объясняет меньше 0,1% разброса чеков. Для A/B-тестов это нормально: индивидуальный разброс всегда огромен, а важен абсолютный эффект — здесь до 65 ₽ на пользователя.

Дальше — post-hoc. Попарные t-тесты Уэлча дают p-value: A–B 0,226, A–C 0,0095, B–C 0,167. С [[stats/multiple-comparisons/bonferroni|поправкой Бонферрони]] на три сравнения значимой остаётся только пара A–C: $0{,}0095 \cdot 3 \approx 0{,}028 < 0{,}05$. Вывод: вариант C поднимает средний чек относительно контроля, а про B данных недостаточно.

### Python

```python
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.oneway import anova_oneway
from statsmodels.stats.multicomp import pairwise_tukeyhsd

rng = np.random.default_rng(7)
df = pd.DataFrame({
    "variant": np.repeat(["A", "B", "C"], 3000),
    "revenue": np.concatenate([
        rng.gamma(3.75, 1840 / 3.75, 3000),
        rng.gamma(3.75, 1870 / 3.75, 3000),
        rng.gamma(3.75, 1905 / 3.75, 3000),
    ]),
})

groups = [g["revenue"].to_numpy() for _, g in df.groupby("variant")]

print(stats.f_oneway(*groups))

welch = anova_oneway(groups, use_var="unequal")
print(welch.statistic, welch.pvalue)

print(pairwise_tukeyhsd(df["revenue"], df["variant"], alpha=0.05))
```

`stats.f_oneway` — классический ANOVA, `anova_oneway(..., use_var="unequal")` — ANOVA Уэлча, `pairwise_tukeyhsd` — post-hoc по Тьюки с контролем общей ошибки по всем парам.

### SQL

Статистику $F$ можно посчитать прямо в базе по агрегатам групп, а p-value потом взять в Python: `stats.f.sf(f, df1, df2)`.

```sql
WITH users AS (
    SELECT variant, user_id, SUM(revenue) AS revenue
    FROM experiment_orders
    GROUP BY variant, user_id
),
groups AS (
    SELECT variant,
           COUNT(*)::numeric AS n,
           AVG(revenue) AS mean,
           VAR_SAMP(revenue) AS var
    FROM users
    GROUP BY variant
),
total AS (
    SELECT SUM(n * mean) / SUM(n) AS grand_mean,
           SUM(n) AS n_total,
           COUNT(*) AS k
    FROM groups
)
SELECT
    t.k - 1 AS df1,
    t.n_total - t.k AS df2,
    (SUM(g.n * (g.mean - t.grand_mean) ^ 2) / (t.k - 1))
        / (SUM((g.n - 1) * g.var) / (t.n_total - t.k)) AS f
FROM groups g
CROSS JOIN total t
GROUP BY t.grand_mean, t.n_total, t.k;
```

Сначала выручка агрегируется до пользователя — иначе наблюдениями станут заказы и нарушится независимость.

## Типичные ошибки

- **Останавливаться на значимом ANOVA.** «p < 0,05» значит только, что где-то есть разница. Какой вариант выкатывать, скажут [[stats/anova/post-hoc|post-hoc сравнения]].
- **Делать post-hoc, когда ANOVA незначим, и искать, что «прокрасилось».** Это та же [[stats/multiple-comparisons/bonferroni|проблема множественных сравнений]], только в обход.
- **Путать маленький η² с отсутствием эффекта.** В продуктовых тестах η² почти всегда крошечный. Решение принимают по абсолютной разнице средних и её [[stats/estimation/confidence-interval|доверительному интервалу]].
- **Применять классический ANOVA при разных дисперсиях и неравных группах.** Ошибка первого рода уходит от номинальных 5% в любую сторону. ANOVA Уэлча почти ничего не стоит и защищает от этого.
- **Считать наблюдениями заказы или сессии.** Как и в t-тесте, агрегируйте до пользователя; для ratio-метрик см. [[experiments/analysis/ratio-metrics]].
- **Оставлять выбросы.** Один покупатель на 2 млн ₽ раздувает $SS_{within}$ и съедает мощность. Ограничьте метрику сверху заранее — см. [[stats/descriptive/outliers]].
- **Забывать про контроль.** В A/B/n-тесте часто интересно сравнить каждый вариант именно с контролем, а не все пары. Тогда сравнений меньше и мощность выше — это тоже решается на этапе post-hoc.

## Когда выбрать другое

| Ситуация | Что взять |
|---|---|
| Всего две группы | [[stats/tests/welch]] |
| Дисперсии в группах разные | ANOVA Уэлча (`anova_oneway(..., use_var="unequal")`) |
| Малые выборки, тяжёлые хвосты, порядковые данные | [[stats/tests/kruskal-wallis]] или [[stats/estimation/bootstrap]] |
| Метрика — доля (конверсия) в нескольких группах | [[stats/tests/chi-square]] |
| Два фактора сразу (вариант × платформа) | [[stats/anova/two-way]] |
| Нужно найти, какие группы различаются | [[stats/anova/post-hoc]] |

Полная схема выбора — в шпаргалке [[cheatsheets/which-stat-test]].

## Источники

- Fisher R. A. Statistical Methods for Research Workers. Oliver and Boyd, 1925.
- Welch B. L. [On the Comparison of Several Mean Values: An Alternative Approach](https://doi.org/10.2307/2332579). Biometrika, 1951.
- Tukey J. W. [Comparing Individual Means in the Analysis of Variance](https://doi.org/10.2307/3001913). Biometrics, 1949.
- [scipy.stats.f_oneway](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.f_oneway.html) — документация SciPy.
- [statsmodels.stats.oneway.anova_oneway](https://www.statsmodels.org/stable/generated/statsmodels.stats.oneway.anova_oneway.html) — документация statsmodels.
