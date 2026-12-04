---
title: Стандартная ошибка
description: Насколько сильно оценка метрики «дрожала» бы, если повторить сбор данных, — основа любого интервала и теста
type: reference
level: basic
prerequisites:
  - math/random-variables/variance
  - stats/descriptive/standard-deviation
related:
  - stats/estimation/confidence-interval
  - math/limit-theorems/clt
  - experiments/analysis/delta-method
  - stats/estimation/bootstrap
  - experiments/design/sample-size
tags: [estimation, ab-testing]
domains: [product, marketing, finance]
tools: [python, pandas, postgresql]
aliases: [SE, standard error, стандартная ошибка среднего, SEM, standard error of the mean, ошибка оценки]
updated: 2026-12-04
---

## Кратко

Вы посчитали конверсию по 20 000 пользователей — 4,0%. Если бы в тест попали другие 20 000 человек, вышло бы 3,9% или 4,2%. **Стандартная ошибка (SE)** — типичный размер этого дрожания: стандартное отклонение оценки при повторении сбора данных.

Не путайте два похожих числа:

- **Стандартное отклонение** $\sigma$ — разброс **отдельных пользователей**. Не уменьшается с ростом выборки: люди не становятся похожее друг на друга оттого, что их больше.
- **Стандартная ошибка** $SE$ — разброс **оценки** (среднего, доли, разницы). Уменьшается с ростом выборки как $1/\sqrt{n}$.

Почти всё в статистике экспериментов строится на SE: [[stats/estimation/confidence-interval|доверительный интервал]] — это оценка $\pm 1{,}96 \cdot SE$, z-статистика — это эффект, делённый на SE, а [[experiments/design/sample-size|размер выборки]] подбирают так, чтобы SE стала достаточно маленькой.

## Допущения

- **Наблюдения независимы.** Формулы ниже верны, когда каждая строка — отдельный независимый объект. Если пользователь даёт несколько строк (сессии, заказы, клики), строки зависимы и формула занизит SE.
- **Единица анализа совпадает с единицей рандомизации.** Рандомизировали по пользователям — считайте SE по пользователям. Для метрик вида «клики / показы» нужен [[experiments/analysis/delta-method|дельта-метод]] или [[stats/estimation/bootstrap|бутстрап]].
- **Для интервала и теста нужна ещё нормальность оценки.** Сама SE считается для любого $n$, но чтобы превращать её в вероятности через 1,96, нужна [[math/limit-theorems/clt|ЦПТ]] — то есть достаточно большая выборка.

## Формула

**Среднее.** Для среднего из $n$ независимых наблюдений с дисперсией $\sigma^2$:

$$
SE(\bar{x}) = \frac{\sigma}{\sqrt{n}} \approx \frac{s}{\sqrt{n}}
$$

На практике $\sigma$ неизвестна, и вместо неё берут выборочное стандартное отклонение $s$.

**Доля.** Конверсия — это среднее из нулей и единиц, а дисперсия такой величины равна $p(1-p)$:

$$
SE(\hat{p}) = \sqrt{\frac{\hat{p}(1-\hat{p})}{n}}
$$

**Разница двух независимых групп.** Дисперсии независимых оценок складываются, поэтому:

$$
SE(\bar{x}_B - \bar{x}_A) = \sqrt{SE_A^2 + SE_B^2}
$$

Обратите внимание: складываются **квадраты**. SE разницы больше SE каждой группы, но меньше их суммы.

**Закон корня из $n$.** Из формулы $\sigma/\sqrt{n}$ следует главное практическое правило: чтобы уменьшить SE вдвое, нужно вчетверо больше данных. Для конверсии 4%:

| Пользователей в группе | SE конверсии |
|---|---|
| 1 000 | 0,62 п.п. |
| 10 000 | 0,20 п.п. |
| 100 000 | 0,06 п.п. |

Поэтому мелкие эффекты так дороги: каждый следующий десятичный знак точности стоит в сто раз больше трафика. Второй путь уменьшить SE — снизить $\sigma$: [[stats/descriptive/outliers|винзоризация]], [[experiments/variance-reduction/cuped|CUPED]], [[experiments/variance-reduction/stratification|стратификация]].

## Пример

A/B-тест новой формы оплаты, по 20 000 пользователей в группе. Конверсия: A — 4,0%, B — 4,4%.

$$
SE_A = \sqrt{\frac{0{,}04 \cdot 0{,}96}{20\,000}} \approx 0{,}139 \text{ п.п.}, \qquad SE_B = \sqrt{\frac{0{,}044 \cdot 0{,}956}{20\,000}} \approx 0{,}145 \text{ п.п.}
$$

$$
SE_{diff} = \sqrt{0{,}139^2 + 0{,}145^2} \approx 0{,}201 \text{ п.п.}
$$

Эффект 0,4 п.п. — это $0{,}4 / 0{,}201 \approx 1{,}99$ стандартной ошибки, $p \approx 0{,}046$. 95%-интервал для разницы:

$$
0{,}4 \pm 1{,}96 \cdot 0{,}201 = 0{,}4 \pm 0{,}39 \text{ п.п.}, \quad \text{то есть от } 0{,}01 \text{ до } 0{,}79 \text{ п.п.}
$$

Эффект значим, но едва: интервал почти касается нуля. Вывод — «конверсия выросла, но насколько, мы знаем плохо: от почти нуля до +20% относительных».

### Ловушка: SE по сессиям

Тот же тест, но конверсию посчитали по сессиям: 10 000 пользователей дали около 49 700 сессий. Сессии одного человека похожи — кто склонен покупать, покупает в нескольких сессиях. Формула для доли считает их независимыми и как будто видит 49 700 независимых наблюдений.

Симуляция ниже показывает: настоящая SE (бутстрап по пользователям) в 1,2 раза больше наивной. Тест с наивным $z = 2{,}0$ на самом деле имеет $z \approx 1{,}67$ и $p \approx 0{,}1$ — незначим. Чем больше сессий на пользователя и чем сильнее различаются пользователи, тем больше занижение.

### Python

```python
import numpy as np
import pandas as pd

pa, pb, n = 0.040, 0.044, 20_000
se_a = np.sqrt(pa * (1 - pa) / n)
se_b = np.sqrt(pb * (1 - pb) / n)
se_diff = np.sqrt(se_a ** 2 + se_b ** 2)
print(f"SE diff = {se_diff:.5f}, z = {(pb - pa) / se_diff:.2f}")

rng = np.random.default_rng(3)
users = 10_000
sessions = rng.poisson(4, users) + 1
propensity = rng.beta(0.5, 9.5, users)
df = pd.DataFrame({
    "user_id": np.repeat(np.arange(users), sessions),
    "converted": rng.random(sessions.sum()) < np.repeat(propensity, sessions),
})

p = df["converted"].mean()
naive_se = np.sqrt(p * (1 - p) / len(df))

per_user = df.groupby("user_id")["converted"].agg(["sum", "count"])
boot = []
for _ in range(1000):
    sample = per_user.iloc[rng.integers(0, users, users)]
    boot.append(sample["sum"].sum() / sample["count"].sum())

print(f"naive SE = {naive_se:.5f}, user-level SE = {np.std(boot):.5f}")
```

Бутстрап здесь пересэмплирует **пользователей целиком** со всеми их сессиями — так сохраняется зависимость внутри пользователя. Аналитическая альтернатива — [[experiments/analysis/delta-method|дельта-метод]].

### SQL

SE для конверсии и средней выручки по вариантам теста, с агрегацией до пользователя:

```sql
WITH per_user AS (
    SELECT e.variant,
           e.user_id,
           MAX(CASE WHEN o.order_id IS NOT NULL THEN 1 ELSE 0 END) AS converted,
           COALESCE(SUM(o.revenue), 0) AS revenue
    FROM experiment_users e
    LEFT JOIN orders o
           ON o.user_id = e.user_id
          AND o.created_at >= e.assigned_at
    GROUP BY e.variant, e.user_id
)
SELECT variant,
       COUNT(*) AS users,
       AVG(converted) AS conversion,
       SQRT(AVG(converted) * (1 - AVG(converted)) / COUNT(*)) AS se_conversion,
       AVG(revenue) AS arpu,
       STDDEV_SAMP(revenue) / SQRT(COUNT(*)) AS se_arpu
FROM per_user
GROUP BY variant;
```

SE разницы между вариантами — корень из суммы квадратов SE двух строк.

## Типичные ошибки

- **Подписывать $\pm\sigma$ там, где нужен $\pm SE$, и наоборот.** На графике с усами всегда пишите, что это: разброс пользователей или точность среднего. Усы $\pm\sigma$ огромные и почти всегда перекрываются, усы $\pm SE$ — узкие.
- **Складывать SE групп вместо квадратов.** $SE_A + SE_B$ завышает SE разницы и делает тест слишком осторожным; правильно — $\sqrt{SE_A^2 + SE_B^2}$.
- **Считать по сессиям, заказам или кликам при рандомизации по пользователям.** SE занижается, ложных «побед» становится больше. Агрегируйте до пользователя или используйте дельта-метод.
- **Судить о значимости по перекрытию интервалов групп.** Если 95%-интервалы A и B перекрываются, разница всё равно может быть значима: SE разницы меньше суммы SE. Стройте интервал для самой разницы.
- **Ждать, что больше данных уменьшит $\sigma$.** С ростом $n$ падает только SE. Если разброс пользователей огромный, нужно либо много трафика, либо методы снижения дисперсии.

## Когда выбрать другое

| Ситуация | Что взять |
|---|---|
| Ratio-метрика: CTR, средний чек по заказам | [[experiments/analysis/delta-method]] |
| Медиана, перцентиль, сложная метрика | [[stats/estimation/bootstrap]] |
| Нужно сузить SE без нового трафика | [[experiments/variance-reduction/cuped]] |
| Нужен интервал, а не только SE | [[stats/estimation/confidence-interval]] |

## Источники

- Wasserman L. All of Statistics: A Concise Course in Statistical Inference. Springer, 2004. Глава 6.
- Kohavi R., Tang D., Xu Y. Trustworthy Online Controlled Experiments: A Practical Guide to A/B Testing. Cambridge University Press, 2020.
- Deng A., Knoblich U., Lu J. [Applying the Delta Method in Metric Analytics: A Practical Guide with Novel Ideas](https://doi.org/10.1145/3219819.3219919). KDD, 2018.
