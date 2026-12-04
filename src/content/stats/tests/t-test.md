---
title: t-критерий Стьюдента
description: Проверка гипотезы о равенстве средних двух независимых выборок
type: reference
level: basic
prerequisites:
  - stats/hypothesis-testing/p-value
  - math/distributions/normal
  - math/limit-theorems/clt
related:
  - stats/tests/welch
  - stats/tests/mann-whitney
  - stats/tests/paired-t-test
  - stats/tests/z-test-proportions
tags: [ab-testing, parametric-tests]
domains: [product, marketing]
tools: [python, scipy]
aliases: [t-тест, Student's t-test, тест Стьюдента, ttest]
updated: 2026-12-04
---

## Кратко

**t-тест** проверяет, различаются ли средние значения метрики в двух группах. Это основной тест для непрерывных метрик в A/B-тестах: средний чек, время в приложении, выручка на пользователя.

Нулевая гипотеза: $H_0: \mu_A = \mu_B$. Статистика теста — разница средних, делённая на её стандартную ошибку.

> [!tip] На практике
> Используйте **вариант Уэлча** ([[stats/tests/welch]]) по умолчанию: он не требует равенства дисперсий и почти ничего не теряет, если они равны. В `scipy` это `equal_var=False`.

## Допущения

- **Независимость наблюдений** внутри и между группами. Самое важное допущение; его нарушает, например, анализ сессий вместо пользователей.
- **Нормальность выборочного среднего**, а не самих данных. Благодаря [[math/limit-theorems/clt|ЦПТ]] на выборках в тысячи наблюдений это обычно выполняется даже для скошенных метрик. На малых выборках с тяжёлыми хвостами — нет.
- **Равенство дисперсий** — только для классического варианта Стьюдента. Вариант Уэлча его не требует.

## Формула

Классический вариант с объединённой дисперсией:

$$
t = \frac{\bar{x}_B - \bar{x}_A}{s_p\sqrt{\frac{1}{n_A} + \frac{1}{n_B}}}, \qquad s_p^2 = \frac{(n_A - 1)s_A^2 + (n_B - 1)s_B^2}{n_A + n_B - 2}
$$

Статистика имеет t-распределение с $n_A + n_B - 2$ степенями свободы. С ростом числа степеней свободы t-распределение приближается к нормальному, но тест остаётся t-тестом.

## Пример

Тестируем новый экран корзины. Средний чек: A — 1840 ₽ ($s = 950$, $n = 4000$), B — 1895 ₽ ($s = 990$, $n = 4000$).

$$
t = \frac{55}{\sqrt{950^2/4000 + 990^2/4000}} \approx \frac{55}{21{,}7} \approx 2{,}53, \qquad p \approx 0{,}011
$$

```python
from scipy import stats

result = stats.ttest_ind_from_stats(1895, 990, 4000, 1840, 950, 4000, equal_var=False)
print(result.statistic, result.pvalue)
```

По сырым данным — `stats.ttest_ind(group_b, group_a, equal_var=False)`; у его результата есть `confidence_interval(confidence_level=0.95)` для разницы средних.

## Типичные ошибки

- **Отказываться от t-теста только из-за ненормальности данных.** На больших выборках он обычно устойчив к умеренной ненормальности. При сильной асимметрии и малой выборке проверьте, подходит ли такой анализ.
- **Применять к зависимым данным.** Несколько заказов одного пользователя — это не независимые наблюдения. Агрегируйте до пользователя или используйте [[experiments/analysis/delta-method|дельта-метод]].
- **Применять к ratio-метрикам** (CTR = клики / показы) как к обычным средним — стандартная ошибка будет неверной. См. [[experiments/analysis/ratio-metrics]].
- **Забывать про выбросы.** Один покупатель на 2 млн ₽ раздувает дисперсию и съедает мощность. Ограничьте метрику сверху (винзоризация) — заранее, до анализа.

## Когда выбрать другое

| Ситуация | Что взять |
|---|---|
| Дисперсии разные (почти всегда) | [[stats/tests/welch]] |
| Метрика — доля (конверсия) | [[stats/tests/z-test-proportions]] |
| Малая выборка, тяжёлые хвосты | [[stats/tests/mann-whitney]] или [[stats/estimation/bootstrap]] |
| Одни и те же объекты до и после | [[stats/tests/paired-t-test]] |
| Больше двух групп | [[stats/anova/one-way|ANOVA]] |

Полная схема выбора — в шпаргалке [[cheatsheets/which-stat-test]].

## Источники

- Student. [The Probable Error of a Mean](https://doi.org/10.2307/2331554). Biometrika, 1908.
- Delacre M., Lakens D., Leys C. [Why Psychologists Should by Default Use Welch's t-test](https://doi.org/10.5334/irsp.82). International Review of Social Psychology, 2017.
