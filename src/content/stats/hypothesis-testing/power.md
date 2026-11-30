---
title: Мощность теста
description: Вероятность, что тест заметит эффект, если он действительно есть
type: reference
level: intermediate
prerequisites:
  - stats/hypothesis-testing/errors
related:
  - experiments/design/sample-size
  - experiments/design/mde
  - experiments/variance-reduction/cuped
tags: [ab-testing, hypothesis-testing]
domains: [product, marketing]
aliases: [statistical power, 1 − β, чувствительность теста]
updated: 2026-11-27
---

## Кратко

**Мощность** — вероятность отвергнуть нулевую гипотезу, когда эффект заданного размера действительно существует: $1 - \beta$, где $\beta$ — вероятность [[stats/hypothesis-testing/errors|ошибки II рода]].

Стандартная цель — 80%: из пяти реально работающих изменений тест найдёт четыре. Мощность зависит от четырёх вещей:

| Что меняем | Мощность |
|---|---|
| Больше выборка | растёт |
| Больше истинный эффект | растёт |
| Меньше дисперсия метрики | растёт |
| Строже $\alpha$ | падает |

## Допущения

Мощность считается **для конкретного размера эффекта**. Вопрос «какая мощность у теста?» без указания эффекта не имеет смысла. Обычно берут [[experiments/design/mde|минимальный эффект]], который важен для бизнеса.

## Формула

Для сравнения средних двух групп по $n$ наблюдений с дисперсией $\sigma^2$ и истинной разницей $\Delta$ (двусторонний тест):

$$
1 - \beta \approx \Phi\!\left(\frac{|\Delta|}{\sigma\sqrt{2/n}} - z_{1-\alpha/2}\right)
$$

Отсюда формула размера выборки, которую решают при планировании:

$$
n = \frac{2\,(z_{1-\alpha/2} + z_{1-\beta})^2\,\sigma^2}{\Delta^2}
$$

Важное следствие: чтобы заметить эффект **вдвое меньше**, нужна выборка **в четыре раза больше**.

## Пример

Средний чек 1000 ₽, стандартное отклонение 1500 ₽, хотим замечать рост на 3% (30 ₽) при $\alpha = 0{,}05$ и мощности 80%:

$$
n = \frac{2 \cdot (1{,}96 + 0{,}84)^2 \cdot 1500^2}{30^2} \approx 39\,200 \text{ на группу}
$$

Если в магазине 5000 покупателей в день, тест займёт около 16 дней. Посчитать свои цифры можно в [[experiments/design/sample-size|калькуляторе выборки]].

```python
from statsmodels.stats.power import TTestIndPower

effect_size = 30 / 1500
n = TTestIndPower().solve_power(effect_size=effect_size, alpha=0.05, power=0.8)
print(round(n))
```

## Типичные ошибки

- **Считать мощность после теста** («post-hoc power») по наблюдаемому эффекту. Она однозначно выводится из p-value и ничего нового не говорит.
- **Не считать мощность вовсе.** Незначимый результат маломощного теста неинформативен: эффект мог быть, но тест его не увидел.
- **Брать MDE «с потолка» большим**, чтобы тест получился коротким. Реальные эффекты продуктовых изменений обычно 1–5%.

## Когда выбрать другое

Если выборку не нарастить, увеличивайте мощность иначе: снижайте дисперсию через [[experiments/variance-reduction/cuped]] или [[experiments/variance-reduction/stratification|стратификацию]], выбирайте более чувствительную метрику, отсекайте выбросы.

## Источники

- Cohen J. *Statistical Power Analysis for the Behavioral Sciences*. 2nd ed., 1988.
- Kohavi R., Tang D., Xu Y. *Trustworthy Online Controlled Experiments*. Cambridge University Press, 2020.
