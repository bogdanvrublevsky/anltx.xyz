---
title: Учебный датасет
description: Данные вымышленного интернет-магазина «Корзинка», на которых построены SQL-примеры справочника, — схема, таблицы и что в них спрятано
type: cheatsheet
level: basic
related:
  - data/sql/cte
  - data/sql/window-functions
  - methods/cohorts/cohort-retention-sql
  - metrics/product/retention
  - experiments/pitfalls/srm
tags: [sql]
tools: [postgresql, python]
aliases: [датасет, учебные данные, dataset, sample data, Корзинка, схема данных, таблицы примеров]
updated: 2026-12-04
---

## Схема

**«Корзинка»** — вымышленный интернет-магазин товаров для дома и электроники. У него есть сайт, приложения на iOS и Android, подписка «Корзинка Плюс» с бесплатной доставкой, платная реклама и постоянные A/B-тесты. Данные охватывают ровно год: с 1 декабря 2025 по 30 ноября 2026. «Сегодня» во всех примерах — `DATE '2026-12-01'`.

SQL-примеры справочника написаны для PostgreSQL и выполняются на этих данных. Все значения в таблицах — на английском, как в настоящих хранилищах: статусы, платформы, названия событий и товаров.

```mermaid
erDiagram
    campaigns ||--o{ users : "привела"
    campaigns ||--o{ marketing_spend : "расход по дням"
    users ||--o{ orders : "оформил"
    orders ||--|{ order_items : "состоит из"
    products ||--o{ order_items : "в заказе"
    categories ||--o{ products : "содержит"
    categories ||--o{ categories : "вложена в"
    users ||--o{ subscriptions : "оформил"
    subscriptions ||--o{ payments : "списания"
    users ||--o{ events : "совершил"
    users ||--o{ page_loads : "загрузил"
    experiments ||--o{ experiment_assignments : "распределил"
    users ||--o{ experiment_assignments : "попал в"
```

## Таблица

| Таблица | Строк | Что в ней |
|---|---|---|
| `users` | 15 000 | регистрации |
| `campaigns` | 26 | рекламные кампании |
| `marketing_spend` | ≈ 1 100 | расход на кампании по дням |
| `categories` | 36 | дерево категорий в три уровня |
| `products` | 1 500 | каталог |
| `orders` | ≈ 8 300 | заказы |
| `order_items` | ≈ 20 000 | позиции заказов |
| `subscriptions` | ≈ 750 | подписки «Корзинка Плюс» |
| `payments` | ≈ 2 600 | списания за подписку |
| `events` | ≈ 600 000 | продуктовые события |
| `page_loads` | ≈ 95 000 | время загрузки страниц |
| `experiments` | 6 | A/B-тесты |
| `experiment_assignments` | ≈ 37 000 | кто в какой вариант попал |
| `events_raw` | ≈ 18 000 | неделя «сырых» событий до очистки |

### users

| Колонка | Тип | Что это |
|---|---|---|
| `user_id` | int | ключ |
| `registered_at` | timestamp | момент регистрации |
| `platform` | text | где зарегистрировался: `web`, `ios`, `android` |
| `city` | text | `Moscow`, `Saint Petersburg`, ещё шесть городов или `other` |
| `channel` | text | канал привлечения: `organic`, `paid_search`, `social`, `referral`, `email` |
| `campaign_id` | int | кампания, если пришёл из платного канала, иначе `NULL` |

### orders и order_items

| Колонка | Тип | Что это |
|---|---|---|
| `order_id` | int | ключ |
| `user_id` | int | покупатель |
| `created_at` | timestamp | момент оформления |
| `platform` | text | откуда оформлен заказ |
| `status` | text | `completed`, `cancelled` или `returned` |
| `revenue` | numeric | стоимость товаров после скидки, ₽ |
| `cost` | numeric | себестоимость товаров, ₽ |
| `delivery_fee` | numeric | плата за доставку; 0 для подписчиков и заказов выше порога |
| `promo_code` | text | промокод или `NULL` |

`order_items`: `order_id`, `product_id`, `quantity`, `price` — цена товара по каталогу.

Почти все денежные метрики считают только по `status = 'completed'`.

### categories и products

`categories`: `category_id`, `parent_id` (`NULL` у корневых), `name`. Корни — `Electronics`, `Home`, `Garden`, `Kids`.

`products`: `product_id`, `category_id` (всегда лист дерева), `name`, `price`, `cost`.

### subscriptions и payments

`subscriptions`: `subscription_id`, `user_id`, `plan` (`monthly` за 299 ₽ или `yearly` за 2 990 ₽), `started_at`, `cancelled_at` (`NULL`, если подписка активна).

`payments`: `payment_id`, `subscription_id`, `user_id`, `paid_at`, `amount`.

### events

| Колонка | Тип | Что это |
|---|---|---|
| `event_id` | bigint | ключ |
| `user_id` | int | пользователь |
| `session_id` | bigint | сессия |
| `event_at` | timestamp | момент события |
| `event_name` | text | `session_start`, `product_view`, `recommendation_view`, `recommendation_click`, `add_to_cart`, `checkout_start`, `purchase` |
| `platform` | text | платформа |
| `product_id` | int | товар, если событие о товаре |

Каждой покупке соответствует событие `purchase` в момент оформления заказа.

### page_loads

`load_id`, `user_id`, `loaded_at`, `page` (`home`, `catalog`, `product`, `cart`, `checkout`), `platform`, `load_ms`. Это выборка: замеры собираются примерно с каждой седьмой сессии.

### campaigns и marketing_spend

`campaigns`: `campaign_id`, `channel`, `name`, `started_at`, `ended_at`.

`marketing_spend`: `spend_date`, `campaign_id`, `impressions`, `clicks`, `spend`.

### experiments и experiment_assignments

`experiments`: `experiment_id`, `name`, `hypothesis`, `started_at`, `ended_at`, `variants` (массив, например `{A,B}`).

`experiment_assignments`: `experiment_id`, `user_id`, `variant`, `assigned_at`. Метрик экспериментов здесь нет: их считают из `orders` и `events` после `assigned_at`, как в жизни.

| `experiment_id` | Что проверяли |
|---|---|
| `delivery_threshold` | три порога бесплатной доставки |
| `personal_discounts` | персональная скидка 10% |
| `onboarding_tips` | подсказки в онбординге для новых пользователей |
| `push_reminders` | пуш-напоминания о брошенной корзине |
| `recommendations_v2` | новая модель рекомендаций |
| `checkout_redesign` | новый экран оформления заказа |

### events_raw

Те же события за неделю с 12 по 18 октября 2026, но в том виде, в каком они приходят от клиентов, до очистки. Дополнительная колонка `received_at` — когда событие дошло до сервера. Таблица нужна для упражнений по качеству данных: найдите, что с ней не так.

## Что есть в данных

Данные сгенерированы, но не случайным шумом: в них заложены закономерности, которые встречаются в настоящих продуктах.

- Скошенные деньги: чек похож на [[math/distributions/lognormal|лог-нормальный]], среди покупателей есть оптовики с заказами на десятки тысяч.
- Недельная сезонность и праздничные пики, включая «чёрную пятницу».
- Изменение условий доставки в середине года, которое по-разному сдвинуло разные метрики.
- Каналы привлечения с разной стоимостью и разным качеством пользователей.
- Неделя, когда у части пользователей заметно выросло время загрузки.
- Шесть экспериментов с разными исходами — включая сломанный.

Статьи справочника разбирают эти истории по одной. Попробуйте найти их сами.

## Как развернуть у себя

Данные создаёт скрипт [dataset.py](https://github.com/bogdanvrublevsky/anltx.xyz/blob/main/dataset.py) из репозитория справочника. Генерация детерминирована: у всех получаются одни и те же строки, поэтому числа совпадают с примерами в статьях.

```bash
git clone https://github.com/bogdanvrublevsky/anltx.xyz.git
cd anltx.xyz
pip install numpy pandas "psycopg[binary]"
docker compose up -d
python dataset.py
docker compose exec postgres psql -U anltx
```

`docker compose` поднимает PostgreSQL 17 на `127.0.0.1:5433`: база, пользователь и пароль — `anltx`. Подключиться можно и из DBeaver или DataGrip. Без Docker сгодится любой PostgreSQL: задайте адрес в переменной `ANLTX_DATABASE_URL`. Ключ `--csv <папка>` вместо загрузки в базу сохраняет таблицы в сжатые CSV.
