---
title: Оконные функции
description: Расчёты по группе строк без схлопывания результата — ранги, накопительные суммы, сравнение с предыдущей строкой
type: reference
level: intermediate
prerequisites:
  - data/sql/group-by
related:
  - data/sql/cte
  - metrics/product/cohort-retention-sql
  - ml/clustering/rfm
  - cheatsheets/sql-window-functions
tags: [sql]
tools: [postgresql, clickhouse, bigquery]
aliases: [window functions, OVER, PARTITION BY, LAG, LEAD, ROW_NUMBER, оконки]
updated: 2026-11-27
---

## Кратко

`GROUP BY` превращает группу строк в одну. **Оконная функция** считает значение по группе строк («окну»), но **сохраняет каждую строку**. Так можно рядом с каждым заказом показать сумму всех заказов клиента, номер заказа по порядку или дату предыдущего заказа.

```sql
функция(...) OVER (
    PARTITION BY ...   -- на какие группы делить
    ORDER BY ...       -- порядок внутри группы
    ROWS BETWEEN ...   -- какие строки группы попадают в окно
)
```

## Допущения

- Оконные функции вычисляются **после** `WHERE`, `GROUP BY` и `HAVING`, но до `ORDER BY` и `LIMIT`. Поэтому их нельзя использовать в `WHERE` — оберните запрос в [[data/sql/cte|CTE]] или подзапрос.
- Синтаксис почти одинаков в PostgreSQL, BigQuery, ClickHouse (с версии 21.x), MySQL 8+, SQL Server.

## Формула

Основные семейства:

| Семейство | Функции | Для чего |
|---|---|---|
| Ранжирование | `ROW_NUMBER`, `RANK`, `DENSE_RANK`, `NTILE(n)` | Номер строки, топ-N в группе, квантили |
| Смещение | `LAG`, `LEAD`, `FIRST_VALUE`, `LAST_VALUE` | Сравнение с предыдущей/следующей строкой |
| Агрегаты | `SUM`, `AVG`, `COUNT`, `MIN`, `MAX` с `OVER` | Накопительные итоги, скользящие средние, доли |

Чем отличаются ранги при равных значениях (100, 90, 90, 80):

| Значение | `ROW_NUMBER` | `RANK` | `DENSE_RANK` |
|---|---|---|---|
| 100 | 1 | 1 | 1 |
| 90 | 2 | 2 | 2 |
| 90 | 3 | 2 | 2 |
| 80 | 4 | 4 | 3 |

## Пример

Типовые задачи аналитика на одной таблице заказов:

```sql
SELECT
    customer_id,
    order_id,
    order_date,
    amount,
    ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS order_number,
    order_date - LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date) AS days_since_previous,
    SUM(amount) OVER (PARTITION BY customer_id ORDER BY order_date) AS running_total,
    amount * 1.0 / SUM(amount) OVER (PARTITION BY customer_id) AS share_of_customer,
    AVG(amount) OVER (ORDER BY order_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS moving_avg_7
FROM orders;
```

- `order_number = 1` — первая покупка, удобно для анализа новых клиентов.
- `days_since_previous` — интервал между покупками для оценки частоты.
- `running_total` — накопительная выручка клиента, основа для LTV.

Первый заказ каждого клиента — классическая задача «топ-1 в группе»:

```sql
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS rn
    FROM orders
)
SELECT * FROM ranked WHERE rn = 1;
```

## Типичные ошибки

- **`LAST_VALUE` возвращает текущую строку.** При `ORDER BY` окно по умолчанию — от начала группы до **текущей строки** (`RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`). Укажите рамку явно: `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`.
- **Накопительная сумма «прыгает» на одинаковых датах.** Рамка по умолчанию `RANGE` включает все строки с той же датой. Используйте `ROWS` или добавьте уникальный ключ в `ORDER BY`.
- **`ROW_NUMBER` без однозначного порядка.** Если у клиента два заказа в одну секунду, «первый» будет выбираться случайно от запуска к запуску. Добавьте в сортировку `order_id`.
- **Скользящее среднее по строкам при пропусках дат.** `ROWS 6 PRECEDING` — это 7 строк, а не 7 дней. Сначала дополните ряд пустыми датами.

## Когда выбрать другое

- Нужна одна строка на группу — обычный [[data/sql/group-by|GROUP BY]].
- Нужно сравнить с агрегатом другой таблицы — [[data/sql/joins|JOIN]] к агрегированному подзапросу.

## Источники

- [PostgreSQL: Window Functions](https://www.postgresql.org/docs/current/tutorial-window.html)
- [ClickHouse: Window Functions](https://clickhouse.com/docs/en/sql-reference/window-functions)
