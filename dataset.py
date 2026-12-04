import argparse
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from lint import DATABASE, LOCAL_DATABASE

SEED = 20261201
START = pd.Timestamp("2025-12-01")
DAYS = 365
USERS = 15_000

CHANNELS = ["organic", "paid_search", "social", "referral", "email"]
CHANNEL_SHARE = [0.35, 0.25, 0.20, 0.10, 0.10]
CHANNEL_PROPENSITY = {"organic": 1.2, "paid_search": 1.3, "social": 0.45, "referral": 1.8, "email": 1.0}
CHANNEL_RETENTION = {"organic": 1.0, "paid_search": 1.1, "social": 0.7, "referral": 1.3, "email": 0.9}
PLATFORMS = ["web", "ios", "android"]
PLATFORM_BY_CHANNEL = {
    "organic": [0.40, 0.45, 0.15],
    "paid_search": [0.50, 0.20, 0.30],
    "social": [0.20, 0.15, 0.65],
    "referral": [0.25, 0.60, 0.15],
    "email": [0.50, 0.25, 0.25],
}
PLATFORM_PROPENSITY = {"web": 1.0, "ios": 0.9, "android": 1.12}
CITIES = ["Moscow", "Saint Petersburg", "Novosibirsk", "Yekaterinburg", "Kazan", "Nizhny Novgorod", "Chelyabinsk", "Samara", "other"]
CITY_SHARE = [0.30, 0.15, 0.06, 0.06, 0.05, 0.04, 0.03, 0.03, 0.28]
WEEKDAY_ACTIVITY = np.array([1.0, 0.95, 0.85, 0.95, 1.0, 1.1, 1.25])
HOURS = np.array([1, 0.5, 0.3, 0.2, 0.2, 0.4, 1, 2, 3, 3.5, 4, 4, 4.5, 4.5, 4, 4, 4.5, 5, 6, 7, 7.5, 7, 5, 2.5])

RETENTION_A, RETENTION_B = 0.488, 0.48
PURCHASE_BASE = 0.03
CHECK_SIGMA = np.sqrt(np.log(2))
CHECK_MU = np.log(2000) - CHECK_SIGMA ** 2 / 2
SUBSCRIBE_AFTER_ORDER = 0.12
SUBSCRIBER_PURCHASE = 1.6
WHALES = 12
CAC = {"paid_search": 1100, "social": 350, "email": 120}
CPM = {"paid_search": 350, "social": 150, "email": 5}
CTR = {"paid_search": 0.04, "social": 0.012, "email": 0.03}
RECOMMENDATION_CTR = 0.10

EXPERIMENTS = [
    ("delivery_threshold", "Free delivery threshold", "A higher free delivery threshold raises revenue per user", "2026-03-23", "2026-05-04", ["A", "B", "C"]),
    ("personal_discounts", "Personal discounts", "A 10% personal discount raises conversion", "2026-05-04", "2026-06-01", ["A", "B"]),
    ("onboarding_tips", "Onboarding tips", "Tips during onboarding raise day-7 retention", "2026-06-29", "2026-08-24", ["A", "B"]),
    ("push_reminders", "Push reminders", "Reminders about the cart raise conversion", "2026-08-03", "2026-08-31", ["A", "B"]),
    ("recommendations_v2", "Recommendations v2", "The new model raises recommendation CTR", "2026-09-01", "2026-09-29", ["A", "B"]),
    ("checkout_redesign", "Checkout redesign", "The new checkout raises conversion to purchase", "2026-10-01", "2026-10-29", ["A", "B"]),
]
THRESHOLD_BY_VARIANT = {"A": 1000, "B": 1500, "C": 2000}
THRESHOLD_BEFORE, THRESHOLD_AFTER = 1000, 1500
THRESHOLD_CHANGE = pd.Timestamp("2026-06-01")
DELIVERY_FEE_BEFORE, DELIVERY_FEE_AFTER = 149, 249
RAW_WEEK = (pd.Timestamp("2026-10-12"), pd.Timestamp("2026-10-19"))
SLOW_ANDROID = (pd.Timestamp("2026-09-14"), pd.Timestamp("2026-09-21"))

CATEGORIES = {
    "Electronics": {
        "Smartphones": ["Phones", "Cases", "Chargers"],
        "Computers": ["Laptops", "Monitors", "Accessories"],
        "Audio": ["Headphones", "Speakers"],
    },
    "Home": {
        "Kitchen": ["Cookware", "Small appliances", "Tableware"],
        "Textiles": ["Bedding", "Towels"],
        "Cleaning": ["Detergents", "Tools"],
    },
    "Garden": {
        "Tools": ["Hand tools", "Power tools"],
        "Plants": ["Seeds", "Pots"],
    },
    "Kids": {
        "Toys": ["Construction sets", "Board games"],
        "Clothing": ["Baby clothing"],
    },
}
LEAF_PRICE = {
    "Phones": 30000, "Cases": 900, "Chargers": 1500, "Laptops": 70000, "Monitors": 18000, "Accessories": 1200,
    "Headphones": 5000, "Speakers": 6000, "Cookware": 2500, "Small appliances": 6000, "Tableware": 900,
    "Bedding": 3000, "Towels": 800, "Detergents": 400, "Tools": 600, "Hand tools": 1500, "Power tools": 9000,
    "Seeds": 150, "Pots": 500, "Construction sets": 3500, "Board games": 2000, "Baby clothing": 1200,
}

SCHEMA = """
CREATE TABLE campaigns (
    campaign_id int PRIMARY KEY,
    channel text NOT NULL,
    name text NOT NULL,
    started_at date NOT NULL,
    ended_at date NOT NULL
);
CREATE TABLE users (
    user_id int PRIMARY KEY,
    registered_at timestamp NOT NULL,
    platform text NOT NULL,
    city text NOT NULL,
    channel text NOT NULL,
    campaign_id int REFERENCES campaigns
);
CREATE TABLE marketing_spend (
    spend_date date NOT NULL,
    campaign_id int NOT NULL REFERENCES campaigns,
    impressions int NOT NULL,
    clicks int NOT NULL,
    spend numeric(12, 2) NOT NULL,
    PRIMARY KEY (spend_date, campaign_id)
);
CREATE TABLE categories (
    category_id int PRIMARY KEY,
    parent_id int REFERENCES categories,
    name text NOT NULL
);
CREATE TABLE products (
    product_id int PRIMARY KEY,
    category_id int NOT NULL REFERENCES categories,
    name text NOT NULL,
    price numeric(12, 2) NOT NULL,
    cost numeric(12, 2) NOT NULL
);
CREATE TABLE orders (
    order_id int PRIMARY KEY,
    user_id int NOT NULL REFERENCES users,
    created_at timestamp NOT NULL,
    platform text NOT NULL,
    status text NOT NULL,
    revenue numeric(12, 2) NOT NULL,
    cost numeric(12, 2) NOT NULL,
    delivery_fee numeric(12, 2) NOT NULL,
    promo_code text
);
CREATE TABLE order_items (
    order_id int NOT NULL REFERENCES orders,
    product_id int NOT NULL REFERENCES products,
    quantity int NOT NULL,
    price numeric(12, 2) NOT NULL,
    PRIMARY KEY (order_id, product_id)
);
CREATE TABLE subscriptions (
    subscription_id int PRIMARY KEY,
    user_id int NOT NULL REFERENCES users,
    plan text NOT NULL,
    started_at timestamp NOT NULL,
    cancelled_at timestamp
);
CREATE TABLE payments (
    payment_id int PRIMARY KEY,
    subscription_id int NOT NULL REFERENCES subscriptions,
    user_id int NOT NULL REFERENCES users,
    paid_at timestamp NOT NULL,
    amount numeric(12, 2) NOT NULL
);
CREATE TABLE events (
    event_id bigint PRIMARY KEY,
    user_id int NOT NULL REFERENCES users,
    session_id bigint NOT NULL,
    event_at timestamp NOT NULL,
    event_name text NOT NULL,
    platform text NOT NULL,
    product_id int REFERENCES products
);
CREATE TABLE page_loads (
    load_id bigint PRIMARY KEY,
    user_id int NOT NULL REFERENCES users,
    loaded_at timestamp NOT NULL,
    page text NOT NULL,
    platform text NOT NULL,
    load_ms int NOT NULL
);
CREATE TABLE experiments (
    experiment_id text PRIMARY KEY,
    name text NOT NULL,
    hypothesis text NOT NULL,
    started_at date NOT NULL,
    ended_at date NOT NULL,
    variants text[] NOT NULL
);
CREATE TABLE experiment_assignments (
    experiment_id text NOT NULL REFERENCES experiments,
    user_id int NOT NULL REFERENCES users,
    variant text NOT NULL,
    assigned_at timestamp NOT NULL,
    PRIMARY KEY (experiment_id, user_id)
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
"""


def day_times(rng, days, size=None):
    count = len(days) if size is None else size
    hours = rng.choice(24, size=count, p=HOURS / HOURS.sum())
    seconds = hours * 3600 + rng.integers(0, 3600, size=count)
    return START + pd.to_timedelta(np.asarray(days), unit="D") + pd.to_timedelta(seconds, unit="s")


def calendar():
    days = np.arange(DAYS)
    dates = START + pd.to_timedelta(days, unit="D")
    activity = WEEKDAY_ACTIVITY[dates.dayofweek]
    purchase = np.ones(DAYS)
    purchase[dates.dayofweek == 6] *= 1.1
    for start, end, factor in (
        ("2025-12-15", "2025-12-31", 1.6),
        ("2026-03-01", "2026-03-08", 1.3),
        ("2026-11-24", "2026-12-01", 1.5),
        ("2026-11-27", "2026-11-28", 2.0),
    ):
        purchase[(dates >= start) & (dates < end)] *= factor
    return dates, activity, purchase


def make_catalog(rng):
    categories, leaves = [], []
    for root, children in CATEGORIES.items():
        root_id = len(categories) + 1
        categories.append((root_id, None, root))
        for child, grandchildren in children.items():
            child_id = len(categories) + 1
            categories.append((child_id, root_id, child))
            for leaf in grandchildren:
                leaf_id = len(categories) + 1
                categories.append((leaf_id, child_id, leaf))
                leaves.append((leaf_id, leaf))
    categories = pd.DataFrame(categories, columns=["category_id", "parent_id", "name"]).astype({"parent_id": "Int64"})
    weights = np.array([LEAF_PRICE[name] ** -0.25 for _, name in leaves])
    leaf_index = rng.choice(len(leaves), size=1500, p=weights / weights.sum())
    medians = np.array([LEAF_PRICE[leaves[i][1]] for i in leaf_index])
    price = np.round(medians * rng.lognormal(0, 0.45, size=1500), -1).clip(90)
    products = pd.DataFrame({
        "product_id": np.arange(1, 1501),
        "category_id": [leaves[i][0] for i in leaf_index],
        "name": [f"{leaves[i][1]} {chr(65 + rng.integers(26))}{rng.integers(100, 1000)}" for i in leaf_index],
        "price": price,
        "cost": np.round(price * rng.uniform(0.55, 0.8, size=1500), 2),
    })
    return categories, products


def make_campaigns():
    rows = []
    plans = {"paid_search": (6, 61), "social": (8, 46), "email": (12, 30)}
    for channel, (count, length) in plans.items():
        step = DAYS // count
        for number in range(count):
            started = START + pd.Timedelta(days=number * step)
            last = START + pd.Timedelta(days=DAYS - 1)
            ended = last if number == count - 1 else min(started + pd.Timedelta(days=max(length, step) - 1), last)
            rows.append((channel, f"{channel}_{started:%Y_%m}", started.date(), ended.date()))
    campaigns = pd.DataFrame(rows, columns=["channel", "name", "started_at", "ended_at"])
    campaigns.insert(0, "campaign_id", np.arange(1, len(campaigns) + 1))
    return campaigns


def make_users(rng, campaigns):
    days = np.arange(DAYS)
    dates = START + pd.to_timedelta(days, unit="D")
    rate = (30 + 25 * days / (DAYS - 1)) * WEEKDAY_ACTIVITY[dates.dayofweek]
    rate[(dates >= "2025-12-15") & (dates < "2025-12-31")] *= 1.3
    rate[(dates >= "2026-11-24") & (dates < "2026-12-01")] *= 1.4
    per_day = rng.multinomial(USERS, rate / rate.sum())
    registered_day = np.repeat(days, per_day)
    registered_at = day_times(rng, registered_day)
    order = np.argsort(registered_at.values, kind="stable")
    registered_day, registered_at = registered_day[order], registered_at[order]
    channel = rng.choice(CHANNELS, size=USERS, p=CHANNEL_SHARE)
    platform = np.empty(USERS, dtype=object)
    for name in CHANNELS:
        mask = channel == name
        platform[mask] = rng.choice(PLATFORMS, size=mask.sum(), p=PLATFORM_BY_CHANNEL[name])
    campaign = pd.array([pd.NA] * USERS, dtype="Int64")
    for index in np.flatnonzero(np.isin(channel, list(CAC))):
        day = registered_at[index].normalize().date()
        active = campaigns[(campaigns.channel == channel[index]) & (campaigns.started_at <= day) & (campaigns.ended_at >= day)]
        campaign[index] = int(active.campaign_id.iloc[rng.integers(len(active))])
    users = pd.DataFrame({
        "user_id": np.arange(1, USERS + 1),
        "registered_at": registered_at,
        "platform": platform,
        "city": rng.choice(CITIES, size=USERS, p=CITY_SHARE),
        "channel": channel,
        "campaign_id": campaign,
    })
    propensity = rng.lognormal(-0.7 ** 2 / 2, 0.7, size=USERS)
    propensity *= np.array([CHANNEL_PROPENSITY[c] * PLATFORM_PROPENSITY[p] for c, p in zip(channel, platform)])
    activity = rng.lognormal(-0.6 ** 2 / 2, 0.6, size=USERS) * np.array([CHANNEL_RETENTION[c] for c in channel])
    spend = rng.lognormal(-0.3 ** 2 / 2, 0.3, size=USERS)
    whale = np.zeros(USERS, dtype=bool)
    whale[rng.choice(np.argsort(-propensity, kind="stable")[:500], size=WHALES, replace=False)] = True
    traits = pd.DataFrame({"propensity": propensity, "activity": activity, "spend": spend, "whale": whale, "day": registered_day})
    return users, traits


def make_sessions(rng, users, traits, activity_by_day):
    first = pd.DataFrame({"user_id": users.user_id, "day": traits.day, "start": users.registered_at + pd.to_timedelta(rng.integers(5, 600, USERS), unit="s")})
    length = DAYS - 1 - traits.day.to_numpy()
    owner = np.repeat(np.arange(USERS), length)
    offset = np.arange(length.sum()) - np.repeat(np.cumsum(length) - length, length)
    tenure = offset + 1
    day = traits.day.to_numpy()[owner] + tenure
    chance = RETENTION_A * (tenure + 1.0) ** -RETENTION_B * traits.activity.to_numpy()[owner] * activity_by_day[day]
    active = rng.random(len(chance)) < np.minimum(chance, 0.95)
    owner, day = owner[active], day[active]
    later = pd.DataFrame({"user_id": users.user_id.to_numpy()[owner], "day": day, "start": day_times(rng, day)})
    sessions = pd.concat([first, later], ignore_index=True)
    extra = sessions.loc[sessions.index.repeat(rng.poisson(0.25, len(sessions)))].copy()
    extra["start"] = day_times(rng, extra.day.to_numpy())
    sessions = pd.concat([sessions, extra], ignore_index=True)
    sessions = sessions.sort_values(["start", "user_id"], kind="stable").reset_index(drop=True)
    sessions["session_id"] = np.arange(1, len(sessions) + 1)
    sessions["platform"] = users.platform.to_numpy()[sessions.user_id.to_numpy() - 1]
    return sessions


def assign(rng, users, sessions):
    rows = []
    for experiment_id, _, _, started, ended, variants in EXPERIMENTS:
        started, ended = pd.Timestamp(started), pd.Timestamp(ended)
        if experiment_id == "onboarding_tips":
            window = users[(users.registered_at >= started) & (users.registered_at < ended)]
            frame = pd.DataFrame({"user_id": window.user_id, "assigned_at": window.registered_at})
        else:
            window = sessions[(sessions.start >= started) & (sessions.start < ended)]
            frame = window.groupby("user_id", as_index=False).start.min().rename(columns={"start": "assigned_at"})
        frame["variant"] = rng.choice(variants, size=len(frame))
        frame["experiment_id"] = experiment_id
        if experiment_id == "onboarding_tips":
            android = users.platform.to_numpy()[frame.user_id.to_numpy() - 1] == "android"
            lost = (frame.variant.to_numpy() == "B") & android & (rng.random(len(frame)) < 0.5)
            frame = frame[~lost]
        rows.append(frame)
    return pd.concat(rows, ignore_index=True)[["experiment_id", "user_id", "variant", "assigned_at"]]


def months_after(start, months):
    return start + pd.DateOffset(months=months)


def basket(rng, products, prices, target, whale):
    if whale:
        main = rng.integers(len(products))
        quantity = max(1, int(target / prices[main]))
        return [(main, quantity)]
    low, high = np.searchsorted(prices, [0.5 * target, target])
    main = rng.integers(low, high) if high > low else min(max(high - 1, 0), len(prices) - 1)
    items = [(main, 1)]
    left = target - prices[main]
    for _ in range(3):
        top = np.searchsorted(prices, left)
        if left < 150 or top == 0:
            break
        pick = rng.integers(top)
        if any(pick == chosen for chosen, _ in items):
            break
        items.append((pick, 1))
        left -= prices[pick]
    return items


def simulate(rng, users, traits, sessions, assignments, products, purchase_by_day):
    by_price = products.sort_values(["price", "product_id"], kind="stable").reset_index(drop=True)
    prices = by_price.price.to_numpy()
    product_ids = by_price.product_id.to_numpy()
    costs = by_price.cost.to_numpy()
    groups = {
        experiment_id: dict(zip(frame.user_id, zip(frame.assigned_at, frame.variant)))
        for experiment_id, frame in assignments.groupby("experiment_id")
    }
    ends = {experiment_id: pd.Timestamp(ended) for experiment_id, _, _, _, ended, _ in EXPERIMENTS}

    def variant(experiment_id, user_id, moment):
        found = groups[experiment_id].get(user_id)
        if found and found[0] <= moment < ends[experiment_id]:
            return found[1]
        return None

    propensity, spend, whale = traits.propensity.to_numpy(), traits.spend.to_numpy(), traits.whale.to_numpy()
    registered = users.registered_at.to_numpy()
    subscribed = {}
    orders, items, subscriptions, outcome = [], [], [], np.zeros(len(sessions), dtype=np.int8)
    session_users, session_starts, session_days = sessions.user_id.to_numpy(), sessions.start, sessions.day.to_numpy()
    platforms = sessions.platform.to_numpy()
    for index in range(len(sessions)):
        user_id = int(session_users[index])
        user = user_id - 1
        moment = session_starts.iat[index]
        chance = PURCHASE_BASE * propensity[user] * purchase_by_day[session_days[index]]
        subscription = subscribed.get(user_id)
        member = subscription is not None and subscription[0] <= moment and (subscription[1] is None or moment < subscription[1])
        if member:
            chance *= SUBSCRIBER_PURCHASE
        discount = 0.0
        promo = None
        threshold = THRESHOLD_BEFORE if moment < THRESHOLD_CHANGE else THRESHOLD_AFTER
        drop, top_up = 0.15, 0.35
        arm = variant("delivery_threshold", user_id, moment)
        if arm:
            threshold = THRESHOLD_BY_VARIANT[arm]
            drop, top_up = 0.20, 0.70
        arm = variant("personal_discounts", user_id, moment)
        if arm == "B":
            discount, promo = 0.10, "PERSONAL10"
            if moment - registered[user] < np.timedelta64(30, "D"):
                chance *= 1.8
        if variant("checkout_redesign", user_id, moment) == "B":
            chance *= 1.35
        if rng.random() >= min(chance, 0.9):
            continue
        target = rng.lognormal(CHECK_MU, CHECK_SIGMA) * spend[user]
        if whale[user] and rng.random() < 0.5:
            target = rng.lognormal(np.log(80_000), 0.8)
        fee = 0.0
        if not member and target < threshold and not whale[user]:
            roll = rng.random()
            if roll < drop:
                outcome[index] = 2
                continue
            if roll < top_up:
                target = rng.uniform(threshold, threshold * 1.3)
            else:
                fee = DELIVERY_FEE_BEFORE if moment < THRESHOLD_CHANGE else DELIVERY_FEE_AFTER
        if promo is None and rng.random() < 0.08:
            discount, promo = 0.05, rng.choice(["WELCOME5", "SALE5", "FRIEND5"])
        chosen = basket(rng, products, prices, target, whale[user])
        order_id = len(orders) + 1
        goods = sum(prices[i] * quantity for i, quantity in chosen)
        created = moment + pd.Timedelta(seconds=int(rng.integers(120, 1500)))
        status = rng.choice(["completed", "cancelled", "returned"], p=[0.91, 0.06, 0.03])
        orders.append((order_id, user_id, created, platforms[index], status, round(goods * (1 - discount), 2), round(sum(costs[i] * quantity for i, quantity in chosen), 2), fee, promo))
        items.extend((order_id, int(product_ids[i]), quantity, float(prices[i])) for i, quantity in chosen)
        outcome[index] = 1
        if status == "completed" and subscription is None and rng.random() < SUBSCRIBE_AFTER_ORDER:
            started = created + pd.Timedelta(hours=float(rng.uniform(0.1, 48)))
            plan = "yearly" if rng.random() < 0.2 else "monthly"
            cancelled = None
            if plan == "monthly":
                month = 1
                while months_after(started, month) < START + pd.Timedelta(days=DAYS):
                    if rng.random() < 0.03 + 0.05 * np.exp(-(month - 1) / 2):
                        cancelled = months_after(started, month - 1) + pd.Timedelta(days=float(rng.uniform(1, 29)))
                        break
                    month += 1
            elif rng.random() < 0.05:
                cancelled = started + pd.Timedelta(days=float(rng.uniform(1, 14)))
            subscribed[user_id] = (started, cancelled)
            subscriptions.append((len(subscriptions) + 1, user_id, plan, started, cancelled))
    orders = pd.DataFrame(orders, columns=["order_id", "user_id", "created_at", "platform", "status", "revenue", "cost", "delivery_fee", "promo_code"])
    items = pd.DataFrame(items, columns=["order_id", "product_id", "quantity", "price"])
    items = items.groupby(["order_id", "product_id"], as_index=False).agg(quantity=("quantity", "sum"), price=("price", "first"))
    subscriptions = pd.DataFrame(subscriptions, columns=["subscription_id", "user_id", "plan", "started_at", "cancelled_at"])
    return orders, items, subscriptions, outcome


def make_payments(subscriptions):
    end = START + pd.Timedelta(days=DAYS)
    rows = []
    for row in subscriptions.itertuples(index=False):
        if row.plan == "yearly":
            rows.append((row.subscription_id, row.user_id, row.started_at, 2990.0))
            continue
        month = 0
        while True:
            paid = months_after(row.started_at, month)
            if paid >= end or (row.cancelled_at is not None and not pd.isna(row.cancelled_at) and paid >= row.cancelled_at):
                break
            rows.append((row.subscription_id, row.user_id, paid, 299.0))
            month += 1
    payments = pd.DataFrame(rows, columns=["subscription_id", "user_id", "paid_at", "amount"]).sort_values("paid_at", kind="stable")
    payments.insert(0, "payment_id", np.arange(1, len(payments) + 1))
    return payments


def make_events(rng, sessions, outcome, orders, products, assignments):
    count = len(sessions)
    views = rng.poisson(0.9, count)
    recommendations = rng.poisson(0.4, count)
    ctr = np.full(count, RECOMMENDATION_CTR)
    started, ended = (pd.Timestamp(EXPERIMENTS[4][3]), pd.Timestamp(EXPERIMENTS[4][4]))
    treated = assignments[(assignments.experiment_id == "recommendations_v2") & (assignments.variant == "B")].set_index("user_id").assigned_at
    since = sessions.user_id.map(treated)
    ctr[((sessions.start >= since) & (sessions.start < ended)).to_numpy()] *= 1.35
    clicks = rng.binomial(recommendations, ctr)
    bought = outcome == 1
    dropped = outcome == 2
    cart = bought | dropped | (rng.random(count) < 0.10)
    checkout = bought | dropped | (cart & (rng.random(count) < 0.35))
    popularity = 1 / np.arange(1, len(products) + 1) ** 0.8
    popular = rng.permutation(products.product_id.to_numpy())
    pick = lambda size: popular[rng.choice(len(popular), size=size, p=popularity / popularity.sum())]

    frames = []
    def add(mask_or_counts, name, product=False, gap=(20, 90)):
        repeat = mask_or_counts.astype(int)
        index = np.repeat(np.arange(count), repeat)
        frame = pd.DataFrame({"session": index, "event_name": name})
        frame["product_id"] = pd.array(pick(len(index)), dtype="Int64") if product else pd.array([pd.NA] * len(index), dtype="Int64")
        frame["gap"] = rng.integers(*gap, size=len(index))
        frames.append(frame)

    add(np.ones(count), "session_start", gap=(0, 1))
    add(views, "product_view", product=True)
    add(recommendations, "recommendation_view")
    add(clicks, "recommendation_click", product=True)
    add(cart, "add_to_cart", product=True)
    add(checkout, "checkout_start", gap=(30, 240))
    add(bought, "purchase", gap=(60, 300))
    order = {"session_start": 0, "product_view": 1, "recommendation_view": 1, "recommendation_click": 2, "add_to_cart": 3, "checkout_start": 4, "purchase": 5}
    events = pd.concat(frames, ignore_index=True)
    events["rank"] = events.event_name.map(order)
    events = events.sort_values(["session", "rank"], kind="stable").reset_index(drop=True)
    events["offset"] = events.groupby("session").gap.cumsum()
    events["event_at"] = sessions.start.to_numpy()[events.session] + pd.to_timedelta(events.offset, unit="s")
    purchase = events.event_name == "purchase"
    order_time = orders.set_index("order_id").created_at
    events.loc[purchase, "event_at"] = order_time.to_numpy()
    events["user_id"] = sessions.user_id.to_numpy()[events.session]
    events["session_id"] = sessions.session_id.to_numpy()[events.session]
    events["platform"] = sessions.platform.to_numpy()[events.session]
    events["event_at"] = events.event_at.dt.floor("s")
    events = events.sort_values(["event_at", "session_id", "rank"], kind="stable").reset_index(drop=True)
    events.insert(0, "event_id", np.arange(1, len(events) + 1))
    return events[["event_id", "user_id", "session_id", "event_at", "event_name", "platform", "product_id"]]


def make_page_loads(rng, events):
    pages = {"session_start": "home", "product_view": "product", "add_to_cart": "cart", "checkout_start": "checkout"}
    sampled = rng.random(events.session_id.max() + 1) < 0.15
    loads = events[events.event_name.isin(list(pages)) & sampled[events.session_id.to_numpy()]].copy()
    loads["page"] = loads.event_name.map(pages)
    catalog = loads[loads.page == "home"].sample(frac=0.6, random_state=int(rng.integers(1 << 31)))
    catalog = catalog.assign(page="catalog", event_at=catalog.event_at + pd.Timedelta(seconds=8))
    loads = pd.concat([loads, catalog]).sort_values("event_at", kind="stable")
    median = loads.page.map({"home": 600, "catalog": 700, "product": 550, "cart": 450, "checkout": 800}).to_numpy()
    median = median * loads.platform.map({"web": 1.0, "ios": 0.8, "android": 1.15}).to_numpy()
    load_ms = median * rng.lognormal(0, 0.45, len(loads))
    slow = ((loads.platform == "android") & (loads.event_at >= SLOW_ANDROID[0]) & (loads.event_at < SLOW_ANDROID[1])).to_numpy()
    spike = slow & (rng.random(len(loads)) < 0.15)
    load_ms[spike] *= rng.uniform(3, 6, spike.sum())
    return pd.DataFrame({
        "load_id": np.arange(1, len(loads) + 1),
        "user_id": loads.user_id.to_numpy(),
        "loaded_at": loads.event_at.to_numpy(),
        "page": loads.page.to_numpy(),
        "platform": loads.platform.to_numpy(),
        "load_ms": np.round(load_ms).astype(int),
    })


def make_raw(rng, events):
    raw = events[(events.event_at >= RAW_WEEK[0]) & (events.event_at < RAW_WEEK[1])].copy()
    raw["received_at"] = raw.event_at + pd.to_timedelta(rng.integers(1, 30, len(raw)), unit="s")
    android_users = raw.loc[raw.platform == "android", "user_id"].unique()
    utc_users = rng.choice(android_users, size=int(len(android_users) * 0.3), replace=False)
    shifted = raw.user_id.isin(utc_users)
    raw.loc[shifted, "event_at"] -= pd.Timedelta(hours=3)
    raw["user_id"] = raw.user_id.astype("Int64")
    anonymous = raw.event_name.isin(["session_start", "product_view"]) & (rng.random(len(raw)) < 0.03)
    raw.loc[anonymous, "user_id"] = pd.NA
    typo = (raw.event_name == "add_to_cart") & (raw.platform == "ios") & (rng.random(len(raw)) < 0.3)
    raw.loc[typo, "event_name"] = "add_to_card"
    duplicates = raw[rng.random(len(raw)) < 0.04].copy()
    duplicates["received_at"] += pd.to_timedelta(rng.integers(1, 120, len(duplicates)), unit="s")
    raw = pd.concat([raw, duplicates]).sample(frac=1, random_state=int(rng.integers(1 << 31)))
    return raw[["event_id", "user_id", "session_id", "event_at", "event_name", "platform", "product_id", "received_at"]]


def make_spend(rng, campaigns, users):
    registrations = users.dropna(subset=["campaign_id"]).assign(spend_date=users.registered_at.dt.date).groupby(["campaign_id", "spend_date"]).size()
    rows = []
    for campaign in campaigns.itertuples(index=False):
        for day in pd.date_range(campaign.started_at, campaign.ended_at).date:
            joined = registrations.get((campaign.campaign_id, day), 0)
            spend = (joined + rng.uniform(0.2, 1.0)) * CAC[campaign.channel] * rng.uniform(0.7, 1.3)
            impressions = int(spend / CPM[campaign.channel] * 1000)
            rows.append((day, campaign.campaign_id, impressions, int(rng.binomial(impressions, CTR[campaign.channel])), round(spend, 2)))
    return pd.DataFrame(rows, columns=["spend_date", "campaign_id", "impressions", "clicks", "spend"])


def generate():
    rng = np.random.default_rng(SEED)
    _, activity_by_day, purchase_by_day = calendar()
    categories, products = make_catalog(rng)
    campaigns = make_campaigns()
    users, traits = make_users(rng, campaigns)
    sessions = make_sessions(rng, users, traits, activity_by_day)
    assignments = assign(rng, users, sessions)
    orders, items, subscriptions, outcome = simulate(rng, users, traits, sessions, assignments, products, purchase_by_day)
    events = make_events(rng, sessions, outcome, orders, products, assignments)
    experiments = pd.DataFrame(
        [(e[0], e[1], e[2], e[3], (pd.Timestamp(e[4]) - pd.Timedelta(days=1)).date().isoformat(), "{" + ",".join(e[5]) + "}") for e in EXPERIMENTS],
        columns=["experiment_id", "name", "hypothesis", "started_at", "ended_at", "variants"],
    )
    for frame, columns in ((orders, ["created_at"]), (subscriptions, ["started_at", "cancelled_at"]), (assignments, ["assigned_at"]), (users, ["registered_at"])):
        for column in columns:
            frame[column] = pd.to_datetime(frame[column]).dt.floor("s")
    payments = make_payments(subscriptions)
    payments["paid_at"] = payments.paid_at.dt.floor("s")
    return {
        "campaigns": campaigns,
        "users": users,
        "marketing_spend": make_spend(rng, campaigns, users),
        "categories": categories,
        "products": products,
        "orders": orders,
        "order_items": items,
        "subscriptions": subscriptions,
        "payments": payments,
        "events": events,
        "page_loads": make_page_loads(rng, events),
        "experiments": experiments,
        "experiment_assignments": assignments.sort_values("assigned_at", kind="stable"),
        "events_raw": make_raw(rng, events),
    }


def csv(frame):
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False, header=False, date_format="%Y-%m-%d %H:%M:%S", lineterminator="\n")
    return buffer.getvalue()


def load(tables, url):
    import psycopg
    with psycopg.connect(url) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
        connection.execute(SCHEMA)
        for name, frame in tables.items():
            columns = ", ".join(frame.columns)
            with connection.cursor().copy(f"COPY {name} ({columns}) FROM STDIN WITH (FORMAT csv)") as copy:
                copy.write(csv(frame))
        connection.execute("ANALYZE")


def browser_schema():
    tables, keys = [], []
    for block in SCHEMA.strip().split(";"):
        block = block.strip()
        if not block:
            continue
        head, _, body = block.partition("(\n")
        name = head.split()[-1]
        columns = []
        for line in body.rsplit("\n)", 1)[0].split("\n"):
            line = line.strip().rstrip(",")
            if line.startswith("PRIMARY KEY"):
                keys.append(f"ALTER TABLE {name} ADD {line};")
                continue
            if " PRIMARY KEY" in line:
                keys.append(f"ALTER TABLE {name} ADD PRIMARY KEY ({line.split()[0]});")
                line = line.replace(" PRIMARY KEY", "")
            line = re.sub(r" REFERENCES \w+", "", line)
            columns.append(f"    {line}")
        tables.append(f"CREATE TABLE {name} (\n" + ",\n".join(columns) + "\n);")
    return "\n".join(tables) + "\n", "\n".join(keys) + "\n"


def export(tables, directory):
    directory.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(SCHEMA.encode())
    manifest = []
    for name, frame in tables.items():
        path = directory / f"{name}.csv.gz"
        frame.to_csv(path, index=False, date_format="%Y-%m-%d %H:%M:%S", lineterminator="\n", compression={"method": "gzip", "compresslevel": 9, "mtime": 0})
        content = path.read_bytes()
        digest.update(csv(frame).encode())
        manifest.append({"name": name, "rows": len(frame), "bytes": len(content)})
        print(f"{name:<24} {len(frame):>9} rows {len(content) / 1024:>9.0f} KB")
    create, keys = browser_schema()
    with open(directory / "schema.sql", "w", encoding="utf-8", newline="\n") as file:
        file.write(create)
    with open(directory / "keys.sql", "w", encoding="utf-8", newline="\n") as file:
        file.write(keys)
    (directory / "manifest.json").write_text(json.dumps({"version": digest.hexdigest()[:12], "tables": manifest}, indent=1), encoding="utf-8")
    total = sum(table["bytes"] for table in manifest)
    print(f"{'total':<24} {sum(table['rows'] for table in manifest):>9} rows {total / 1024:>9.0f} KB")


def main():
    parser = argparse.ArgumentParser(description="Generate the handbook dataset")
    parser.add_argument("--csv", type=Path, help="write gzipped CSV files into this folder instead of loading Postgres")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tables = generate()
    if args.csv:
        export(tables, args.csv)
        return
    url = os.environ.get(DATABASE, LOCAL_DATABASE)
    load(tables, url)
    for name, frame in tables.items():
        print(f"{name:<24} {len(frame):>9} rows")


if __name__ == "__main__":
    main()
