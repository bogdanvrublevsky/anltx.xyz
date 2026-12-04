---
title: Критерий Манна–Уитни
description: Непараметрический тест, который проверяет, склонны ли значения одной группы быть больше значений другой
type: reference
level: intermediate
prerequisites:
  - stats/hypothesis-testing/p-value
  - stats/descriptive/mean-median
related:
  - stats/tests/t-test
  - stats/estimation/bootstrap
  - stats/descriptive/outliers
tags: [ab-testing, nonparametric-tests]
domains: [product]
tools: [python, scipy]
aliases: [U-тест, Mann-Whitney U, тест Уилкоксона–Манна–Уитни, Wilcoxon rank-sum]
updated: 2026-12-04
---

## Кратко

**Критерий Манна–Уитни** сравнивает две независимые выборки по **рангам**, а не по значениям. Все наблюдения сортируют вместе, нумеруют, и проверяют, не скопились ли ранги одной группы наверху.

Точная нулевая гипотеза: $P(X_A > X_B) = P(X_B > X_A)$, то есть случайный пользователь из A с равной вероятностью окажется «больше» или «меньше» случайного пользователя из B.

> [!warning] Это не тест на медианы и не тест на средние
> Манна–Уитни может дать значимый результат при равных средних (если различается форма распределения) и не заметить разницы средних, которую создают несколько крупных покупателей. Если бизнесу важна выручка — то есть среднее — этот тест отвечает на другой вопрос.

## Допущения

- Наблюдения независимы.
- Метрика хотя бы порядковая (значения можно упорядочить).
- Интерпретация как «сдвиг медианы» верна, только если распределения в группах одинаковой формы и отличаются лишь сдвигом.
- Много одинаковых значений (например, нулей у неплативших) — нужна поправка на связанные ранги; в `scipy` она есть.

## Формула

$$
U_A = R_A - \frac{n_A(n_A + 1)}{2}
$$

где $R_A$ — сумма рангов группы A в объединённой выборке. На больших выборках

$$
z = \frac{U_A - n_A n_B / 2}{\sqrt{n_A n_B (n_A + n_B + 1)/12}}
$$

распределена примерно нормально. Полезная интерпретация: $U_A / (n_A n_B)$ — оценка вероятности $P(X_A > X_B)$.

## Пример

Время до первой покупки (в часах) в двух вариантах онбординга, распределение с длинным хвостом:

```python
import numpy as np
from scipy import stats

rng = np.random.default_rng(3)
group_a = rng.lognormal(np.log(24), 1.0, 2000)
group_b = rng.lognormal(np.log(28), 1.0, 2000)

result = stats.mannwhitneyu(group_b, group_a, alternative="two-sided")
probability = result.statistic / (len(group_a) * len(group_b))
print(result.pvalue, probability)
print(np.median(group_a), np.median(group_b))
```

По 2000 пользователей в группе, p ≈ 0,0001, `probability` ≈ 0,54: случайный пользователь из B в 54% пар тратит на первую покупку больше времени, чем случайный пользователь из A. Медианы — около 25 и 28 часов.

## Типичные ошибки

- **Писать в отчёте «медиана выросла», опираясь на Манна–Уитни.** Тест не про медиану. Посчитайте разницу медиан отдельно и оцените её через [[stats/estimation/bootstrap|бутстреп]].
- **Использовать для выручки, потому что «распределение ненормальное».** На больших выборках [[stats/tests/t-test|t-тест]] корректен и отвечает на правильный вопрос о среднем.
- **Применять к парным данным** (до/после на тех же пользователях). Для них есть знаковый ранговый тест Уилкоксона.

## Когда выбрать другое

- Важно среднее (выручка, ARPU) — [[stats/tests/t-test|t-тест Уэлча]] с ограничением выбросов.
- Нужна медиана или перцентиль — [[stats/estimation/bootstrap]].
- Метрика бинарная — [[stats/tests/z-test-proportions]] или [[stats/tests/chi-square]].

## Источники

- Mann H., Whitney D. [On a Test of Whether One of Two Random Variables Is Stochastically Larger than the Other](https://doi.org/10.1214/aoms/1177730491). Annals of Mathematical Statistics, 1947.
- Fay M., Proschan M. [Wilcoxon–Mann–Whitney or t-test? On assumptions for hypothesis tests and multiple interpretations of decision rules](https://doi.org/10.1214/09-SS051). Statistics Surveys, 2010.
