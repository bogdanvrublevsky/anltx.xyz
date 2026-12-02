---
title: Продуктовая аналитика
description: Что изучает продуктовый аналитик, какие вопросы решает и по каким материалам двигаться
type: guide
level: basic
domain: product
related:
  - metrics/product/retention
  - experiments/design/sample-size
  - metrics/frameworks/metric-tree
  - career/roles/product-analyst
aliases: [product analytics, продуктовый аналитик]
updated: 2026-11-27
---

## Специфика сферы

Продуктовая аналитика отвечает на вопрос: **как пользователи используют продукт и что в нём изменить, чтобы они получали больше пользы, а бизнес — больше денег**. Продукт — приложение, сайт, сервис — меняется каждую неделю, и аналитик помогает понять, какие изменения работают.

Отличия от соседних областей:

- от маркетинговой — фокус на том, что происходит **после** привлечения пользователя;
- от BI — меньше регулярной отчётности, больше исследований и экспериментов;
- от Data Science — главный результат не модель, а решение команды.

## Ключевые вопросы бизнеса

- Возвращаются ли пользователи и почему уходят?
- На каком шаге воронки теряется больше всего людей?
- Сработала ли новая фича? Насколько и для кого?
- Какую метрику команде растить в этом квартале и как она связана с деньгами?
- Сколько стоит пользователь и сколько он приносит?

## Метрики

| Группа | Метрики |
|---|---|
| Удержание | [[metrics/product/retention]], [[metrics/product/churn]] |
| Вовлечённость | [[metrics/product/dau-mau|DAU/MAU и stickiness]] |
| Воронки | [[methods/funnels/funnel-analysis|конверсия по шагам]] |
| Деньги | [[metrics/financial/arpu|ARPU и ARPPU]], [[metrics/financial/ltv|LTV]] |
| Система | [[metrics/north-star/nsm-types|North Star]], [[metrics/frameworks/metric-tree|дерево метрик]] |

## Методы

- **A/B-тесты** — основной инструмент оценки изменений: [[experiments/design/sample-size|размер выборки]], [[experiments/pitfalls/srm|SRM]], [[experiments/pitfalls/peeking|подглядывание]], [[experiments/variance-reduction/cuped|CUPED]].
- **Когортный анализ** — как меняется поведение новых пользователей: [[methods/cohorts/cohort-retention-sql]].
- **Сегментация** — чем отличаются группы пользователей: [[methods/segmentation/rfm]].
- **Квазиэксперименты** — когда A/B невозможен: [[experiments/quasi/diff-in-diff]].

## Инструменты

SQL каждый день ([[data/sql/window-functions]]), Python для статистики (pandas, scipy, statsmodels), продуктовые трекеры событий (Amplitude, AppMetrica, Mixpanel), BI-система для дашбордов.

## Маршрут обучения

1. Описательная статистика: [[stats/descriptive/mean-median]].
2. Проверка гипотез: [[stats/hypothesis-testing/p-value]] → [[stats/hypothesis-testing/errors]] → [[stats/hypothesis-testing/power]].
3. Тесты: [[stats/tests/z-test-proportions]] и [[stats/tests/t-test]], схема выбора — [[cheatsheets/which-stat-test]].
4. Эксперименты: [[experiments/design/sample-size]] → [[cheatsheets/ab-launch-checklist]].
5. Метрики: [[metrics/product/retention]] и система метрик продукта.

Ниже собраны все материалы справочника, помеченные как полезные для продуктовой аналитики.
