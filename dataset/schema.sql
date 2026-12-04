CREATE TABLE campaigns (
    campaign_id int,
    channel text NOT NULL,
    name text NOT NULL,
    started_at date NOT NULL,
    ended_at date NOT NULL
);
CREATE TABLE users (
    user_id int,
    registered_at timestamp NOT NULL,
    platform text NOT NULL,
    city text NOT NULL,
    channel text NOT NULL,
    campaign_id int
);
CREATE TABLE marketing_spend (
    spend_date date NOT NULL,
    campaign_id int NOT NULL,
    impressions int NOT NULL,
    clicks int NOT NULL,
    spend numeric(12, 2) NOT NULL
);
CREATE TABLE categories (
    category_id int,
    parent_id int,
    name text NOT NULL
);
CREATE TABLE products (
    product_id int,
    category_id int NOT NULL,
    name text NOT NULL,
    price numeric(12, 2) NOT NULL,
    cost numeric(12, 2) NOT NULL
);
CREATE TABLE orders (
    order_id int,
    user_id int NOT NULL,
    created_at timestamp NOT NULL,
    platform text NOT NULL,
    status text NOT NULL,
    revenue numeric(12, 2) NOT NULL,
    cost numeric(12, 2) NOT NULL,
    delivery_fee numeric(12, 2) NOT NULL,
    promo_code text
);
CREATE TABLE order_items (
    order_id int NOT NULL,
    product_id int NOT NULL,
    quantity int NOT NULL,
    price numeric(12, 2) NOT NULL
);
CREATE TABLE subscriptions (
    subscription_id int,
    user_id int NOT NULL,
    plan text NOT NULL,
    started_at timestamp NOT NULL,
    cancelled_at timestamp
);
CREATE TABLE payments (
    payment_id int,
    subscription_id int NOT NULL,
    user_id int NOT NULL,
    paid_at timestamp NOT NULL,
    amount numeric(12, 2) NOT NULL
);
CREATE TABLE events (
    event_id bigint,
    user_id int NOT NULL,
    session_id bigint NOT NULL,
    event_at timestamp NOT NULL,
    event_name text NOT NULL,
    platform text NOT NULL,
    product_id int
);
CREATE TABLE page_loads (
    load_id bigint,
    user_id int NOT NULL,
    loaded_at timestamp NOT NULL,
    page text NOT NULL,
    platform text NOT NULL,
    load_ms int NOT NULL
);
CREATE TABLE experiments (
    experiment_id text,
    name text NOT NULL,
    hypothesis text NOT NULL,
    started_at date NOT NULL,
    ended_at date NOT NULL,
    variants text[] NOT NULL
);
CREATE TABLE experiment_assignments (
    experiment_id text NOT NULL,
    user_id int NOT NULL,
    variant text NOT NULL,
    assigned_at timestamp NOT NULL
);
CREATE TABLE events_raw (
    event_id bigint,
    user_id int,
    session_id bigint,
    event_at timestamp,
    event_name text,
    platform text,
    product_id int,
    received_at timestamp
);
