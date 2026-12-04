---
title: Дисперсия
description: Мера разброса, от которой зависят длительность A/B-теста, ширина интервалов и мощность, — что она значит и как с ней работать
type: reference
level: basic
prerequisites:
  - math/random-variables/expectation
related:
  - stats/descriptive/standard-deviation
  - math/random-variables/covariance-correlation
  - stats/estimation/standard-error
  - experiments/design/sample-size
  - experiments/variance-reduction/cuped
tags: [probability, descriptive]
domains: [product, marketing, finance]
tools: [python, pandas, postgresql]
scripts: [sql-runner]
aliases: [дисперсия, variance, var, разброс, σ², sigma squared, выборочная дисперсия, поправка Бесселя]
updated: 2026-12-04
---

## Кратко

**Дисперсия** — это средний квадрат отклонения от среднего. Она отвечает на вопрос «насколько сильно значения разбросаны вокруг центра»: если все пользователи тратят примерно одинаково, дисперсия мала; если одни ничего не тратят, а другие — десятки тысяч, она огромна.

Сама по себе дисперсия неудобна для чтения: она в квадратных единицах (рубли²). Поэтому для описания данных берут корень из неё — [[stats/descriptive/standard-deviation|стандартное отклонение]] $\sigma$, в обычных рублях.

Но в расчётах главная именно дисперсия, потому что у неё хорошая арифметика: дисперсии независимых величин складываются. На этом построены [[stats/estimation/standard-error|стандартная ошибка]], z- и t-тесты и [[experiments/design/sample-size|размер выборки]].

> [!tip] Почему аналитику это важно
> Число пользователей, нужное A/B-тесту, прямо пропорционально дисперсии метрики. Снизили дисперсию на 30% — тесту нужно на 30% меньше трафика. Поэтому методы вроде [[experiments/variance-reduction/cuped|CUPED]] и [[stats/descriptive/outliers|винзоризации]] — это способы сделать тесты быстрее.

## Допущения

- Дисперсия описывает разброс **одним числом** и ничего не говорит о форме. Скошенное распределение с длинным хвостом и симметричное могут иметь одинаковую дисперсию. Про форму — [[stats/descriptive/skewness]].
- Дисперсия **чувствительна к выбросам**: отклонения возводятся в квадрат, поэтому один экстремальный пользователь может дать больше половины всей дисперсии.
- У некоторых распределений с очень тяжёлыми хвостами дисперсия **бесконечна**. Тогда выборочная дисперсия не стабилизируется с ростом выборки, а среднее сходится очень медленно.

## Формула

Для случайной величины $X$ с [[math/random-variables/expectation|математическим ожиданием]] $\mu = E[X]$:

$$
\operatorname{Var}(X) = E\big[(X - \mu)^2\big] = E[X^2] - \mu^2
$$

Вторая форма — «среднее квадратов минус квадрат среднего» — удобна для расчётов в SQL за один проход.

**Выборочная дисперсия.** По выборке $x_1, \dots, x_n$ со средним $\bar{x}$:

$$
s^2 = \frac{1}{n - 1} \sum_{i=1}^{n} (x_i - \bar{x})^2
$$

Деление на $n - 1$ вместо $n$ — **поправка Бесселя**. Отклонения считаются от выборочного среднего, а оно всегда ближе к точкам выборки, чем настоящее $\mu$. Поэтому сумма квадратов получается чуть меньше, чем должна, и $n - 1$ это компенсирует. На тысячах наблюдений разницы нет, на десятке — заметная.

**Свойства**, которые встречаются постоянно:

| Свойство | Формула | Где используется |
|---|---|---|
| Сдвиг не меняет разброс | $\operatorname{Var}(X + b) = \operatorname{Var}(X)$ | Прибавили всем по 100 ₽ — разброс тот же |
| Масштаб — в квадрате | $\operatorname{Var}(aX) = a^2 \operatorname{Var}(X)$ | Перевод рублей в тысячи делит дисперсию на миллион |
| Сумма независимых | $\operatorname{Var}(X + Y) = \operatorname{Var}(X) + \operatorname{Var}(Y)$ | Дисперсия разницы средних в A/B-тесте |
| Разница независимых | $\operatorname{Var}(X - Y) = \operatorname{Var}(X) + \operatorname{Var}(Y)$ | Тоже сумма, не разность |
| Сумма зависимых | $\operatorname{Var}(X + Y) = \operatorname{Var}(X) + \operatorname{Var}(Y) + 2\operatorname{Cov}(X, Y)$ | CUPED, дельта-метод; см. [[math/random-variables/covariance-correlation]] |
| Среднее из $n$ независимых | $\operatorname{Var}(\bar{X}) = \sigma^2 / n$ | [[stats/estimation/standard-error]] |
| Доля (0 или 1) | $\operatorname{Var}(X) = p(1 - p)$ | Конверсии; максимум 0,25 при $p = 0{,}5$ |

## Пример

**Пять чеков**: 1200, 1500, 1800, 2100, 2400 ₽. Среднее — 1800 ₽. Отклонения: −600, −300, 0, 300, 600. Их квадраты в сумме:

$$
360\,000 + 90\,000 + 0 + 90\,000 + 360\,000 = 900\,000
$$

Выборочная дисперсия $s^2 = 900\,000 / 4 = 225\,000$ ₽², стандартное отклонение $s = \sqrt{225\,000} \approx 474$ ₽. Если делить на $n = 5$, получится 180 000 — так считает `numpy.var` по умолчанию.

**Откуда берётся дисперсия выручки.** Выручка на пользователя за месяц: платят 5%, средний чек у платящих $m = 2000$ ₽ со стандартным отклонением $s = 2000$ ₽, остальные — нули. Через формулу «среднее квадратов минус квадрат среднего»:

$$
E[X] = 0{,}05 \cdot 2000 = 100, \qquad E[X^2] = 0{,}05 \cdot (2000^2 + 2000^2) = 400\,000
$$

$$
\operatorname{Var}(X) = 400\,000 - 100^2 = 390\,000, \qquad \sigma \approx 624{,}5 \text{ ₽}
$$

Стандартное отклонение в шесть раз больше среднего. Полезно разложить эту дисперсию на две части (закон полной дисперсии):

$$
\operatorname{Var}(X) = \underbrace{p \cdot s^2}_{\text{разброс чеков}} + \underbrace{p(1-p) \cdot m^2}_{\text{платит или нет}} = 200\,000 + 190\,000
$$

Примерно половина разброса — это то, **платит** ли пользователь, другая половина — **сколько** он платит. Отсюда практический вывод: метрику «выручка на пользователя» полезно разбивать на конверсию в оплату и средний чек: так видно, за счёт какой части изменилась выручка, и шум одной части не маскирует эффект в другой.

### Python

```python
import numpy as np
import pandas as pd

checks = np.array([1200, 1500, 1800, 2100, 2400])
print(np.var(checks))
print(np.var(checks, ddof=1))
print(pd.Series(checks).var())

rng = np.random.default_rng(5)
n = 1_000_000
sigma = np.sqrt(np.log(2))
paid = rng.random(n) < 0.05
revenue = np.where(paid, rng.lognormal(np.log(2000) - sigma ** 2 / 2, sigma, n), 0.0)
print(revenue.mean(), revenue.var(ddof=1))
```

> [!warning] numpy и pandas считают по-разному
> `np.var` по умолчанию делит на $n$ (`ddof=0`), а `pandas.Series.var` — на $n - 1$ (`ddof=1`). На маленьких выборках результаты разойдутся. Пишите `ddof` явно.

### SQL

В PostgreSQL есть обе версии: `VAR_SAMP` (делит на $n - 1$, она же `VARIANCE`) и `VAR_POP` (делит на $n$). Пользователей без покупок обязательно включайте — их нули дают половину дисперсии.

```sql
WITH per_user AS (
    SELECT u.user_id,
           COALESCE(SUM(o.revenue), 0) AS revenue
    FROM users u
    LEFT JOIN orders o
           ON o.user_id = u.user_id
          AND o.created_at >= DATE '2026-11-01'
          AND o.created_at <  DATE '2026-12-01'
    GROUP BY u.user_id
)
SELECT COUNT(*) AS users,
       AVG(revenue) AS mean,
       VAR_SAMP(revenue) AS variance,
       STDDEV_SAMP(revenue) AS sd,
       AVG(revenue * revenue) - AVG(revenue) * AVG(revenue) AS variance_pop_manual
FROM per_user;
```

Ручная формула `AVG(x²) − AVG(x)²` годится для понимания, но на больших числах с маленьким разбросом теряет точность из-за вычитания двух близких огромных чисел. В рабочих запросах берите встроенные функции.

## Типичные ошибки

- **Вычитать дисперсии разницы.** $\operatorname{Var}(\bar{X}_B - \bar{X}_A)$ — это **сумма** дисперсий, а не разность. Шум двух групп складывается.
- **Складывать стандартные отклонения.** Складываются дисперсии, а не $\sigma$: $\sigma_{X+Y} = \sqrt{\sigma_X^2 + \sigma_Y^2}$, а не $\sigma_X + \sigma_Y$.
- **Забывать про зависимость.** Если величины связаны (выручка и число заказов одного пользователя), появляется слагаемое с ковариацией. Игнорировать его — значит ошибиться в стандартной ошибке ratio-метрик; см. [[experiments/analysis/delta-method]].
- **Считать дисперсию только по платящим.** Для метрики «на пользователя» нули — часть данных. Без них дисперсия и среднее описывают другую метрику — средний чек.
- **Сравнивать дисперсии метрик в разных единицах.** Дисперсия выручки в рублях² и конверсии в долях² несравнимы. Для сравнения разброса разных метрик берут коэффициент вариации $\sigma / \mu$.

## Когда выбрать другое

| Ситуация | Что взять |
|---|---|
| Нужно описать разброс человеку | [[stats/descriptive/standard-deviation]] — в тех же единицах, что и данные |
| Данные скошены, есть выбросы | [[stats/descriptive/percentiles]]: межквартильный размах, p90 – p10 |
| Нужна точность среднего, а не разброс данных | [[stats/estimation/standard-error]] |
| Нужна связь двух величин | [[math/random-variables/covariance-correlation]] |

## Источники

- Wasserman L. All of Statistics: A Concise Course in Statistical Inference. Springer, 2004. Глава 3.
- Casella G., Berger R. L. Statistical Inference. 2nd ed. Duxbury, 2002.
- [numpy.var](https://numpy.org/doc/stable/reference/generated/numpy.var.html) — документация NumPy.
- [Aggregate Functions for Statistics](https://www.postgresql.org/docs/current/functions-aggregate.html) — документация PostgreSQL.
