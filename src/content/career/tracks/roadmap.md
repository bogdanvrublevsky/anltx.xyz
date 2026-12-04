---
title: Роудмапы аналитиков
description: Чем отличаются аналитик, инженер данных и data scientist и что учить на каждом треке
type: guide
level: basic
scripts: [roadmap]
interactive: true
related:
  - career/tracks/foundation
  - career/tracks/analytics
  - career/tracks/data-engineering
  - career/tracks/data-science
tags: [career]
aliases: [роудмап, roadmap, треки, стек аналитика, что учить аналитику, инженер данных, data engineer, data scientist, дата-сайентист, профессии в данных]
updated: 2026-12-04
---

Роудмап помогает понять, какое направление работы с данными вам ближе и что для него нужно знать.

## Треки

Работа с данными делится на три направления. Фундамент у них общий, дальше пути расходятся. Выберите трек, чтобы увидеть, что в нём нужно знать.

<div class="tracks" data-tracks-root>
    <div class="tracks__switch">
        <button class="tracks__track" type="button" data-track="analyst" aria-pressed="false"
            aria-controls="track-analyst">
            <span class="tracks__name">Analyst</span>
            <span class="tracks__role">Аналитик</span>
            <span class="tracks__about">Отвечает на вопросы бизнеса: что происходит с продуктом и почему</span>
        </button>
        <button class="tracks__track" type="button" data-track="engineer" aria-pressed="false"
            aria-controls="track-engineer">
            <span class="tracks__name">Engineer</span>
            <span class="tracks__role">Инженер данных</span>
            <span class="tracks__about">Строит пайплайны и хранилища, из которых берут данные аналитики</span>
        </button>
        <button class="tracks__track" type="button" data-track="scientist" aria-pressed="false"
            aria-controls="track-scientist">
            <span class="tracks__name">Scientist</span>
            <span class="tracks__role">Data Scientist</span>
            <span class="tracks__about">Строит модели: прогнозы, рекомендации, скоринг</span>
        </button>
    </div>
    <ul class="cloud" aria-label="Дисциплины и понятия">
        <li class="cloud__tag" data-in="analyst scientist">Статистика</li>
        <li class="cloud__tag" data-in="analyst">Проверка гипотез</li>
        <li class="cloud__tag" data-in="engineer">Архитектура данных</li>
        <li class="cloud__tag" data-in="scientist">Линейная алгебра</li>
        <li class="cloud__tag" data-in="analyst scientist">Теория вероятностей</li>
        <li class="cloud__tag cloud__tag--core" data-in="analyst engineer scientist">SQL</li>
        <li class="cloud__tag" data-in="analyst">Визуализация</li>
        <li class="cloud__tag" data-in="engineer">Моделирование данных</li>
        <li class="cloud__tag" data-in="scientist">Матанализ</li>
        <li class="cloud__tag" data-in="analyst scientist">A/B-тесты</li>
        <li class="cloud__tag" data-in="analyst">Интерпретация</li>
        <li class="cloud__tag cloud__tag--core" data-in="analyst engineer scientist">Python</li>
        <li class="cloud__tag" data-in="engineer">DWH</li>
        <li class="cloud__tag" data-in="scientist">Машинное обучение</li>
        <li class="cloud__tag" data-in="analyst scientist">Причинный анализ</li>
        <li class="cloud__tag" data-in="analyst">Метрики и KPI</li>
        <li class="cloud__tag" data-in="engineer">ETL и ELT</li>
        <li class="cloud__tag cloud__tag--core" data-in="analyst engineer scientist">Работа с данными</li>
        <li class="cloud__tag" data-in="scientist">Deep learning</li>
        <li class="cloud__tag" data-in="analyst scientist">Временные ряды</li>
        <li class="cloud__tag" data-in="analyst">Сторителлинг</li>
        <li class="cloud__tag" data-in="engineer">Батч и стриминг</li>
        <li class="cloud__tag" data-in="scientist">Регрессия</li>
        <li class="cloud__tag cloud__tag--core" data-in="analyst engineer scientist">Качество данных</li>
        <li class="cloud__tag" data-in="analyst scientist">EDA</li>
        <li class="cloud__tag" data-in="analyst">Бизнес-анализ</li>
        <li class="cloud__tag" data-in="engineer">Распределённые вычисления</li>
        <li class="cloud__tag" data-in="scientist">Классификация</li>
        <li class="cloud__tag" data-in="analyst scientist">Дизайн экспериментов</li>
        <li class="cloud__tag cloud__tag--core" data-in="analyst engineer scientist">Git</li>
        <li class="cloud__tag" data-in="engineer">Оркестрация</li>
        <li class="cloud__tag" data-in="scientist">Кластеризация</li>
        <li class="cloud__tag" data-in="engineer scientist">Большие данные</li>
        <li class="cloud__tag" data-in="engineer">Интеграция источников</li>
        <li class="cloud__tag" data-in="scientist">Feature engineering</li>
        <li class="cloud__tag" data-in="engineer">Тестирование данных</li>
        <li class="cloud__tag" data-in="scientist">Оценка моделей</li>
        <li class="cloud__tag" data-in="engineer">Мониторинг</li>
        <li class="cloud__tag" data-in="engineer">Облака</li>
        <li class="cloud__tag" data-in="engineer">Оптимизация</li>
    </ul>
    <section class="tracks__panel" id="track-analyst" data-panel="analyst">
        <h3>Analyst — аналитик</h3>
        <p>Отвечает на вопросы бизнеса: почему упала конверсия, сработала ли новая функция, в какой канал вложить
            бюджет. Обычная неделя — пара отчётов и выгрузок, разбор A/B-теста, исследование по запросу
            продакт-менеджера
            и обсуждение того, как считать метрики.</p>
        <h4>Инструменты</h4>
        <div class="tools">
            <div class="tools__group">
                <p class="tools__title">Общие для всех треков</p>
                <ul class="tools__list">
                    <li>SQL</li>
                    <li>Python</li>
                    <li>Git</li>
                    <li>Linux</li>
                    <li>Jupyter</li>
                    <li>Docker</li>
                    <li>PostgreSQL</li>
                    <li>pandas</li>
                </ul>
            </div>
            <div class="tools__group">
                <p class="tools__title">Product Analytics <span class="tools__subtitle">продуктовая аналитика</span>
                </p>
                <ul class="tools__list">
                    <li>Amplitude</li>
                    <li>Mixpanel</li>
                    <li>PostHog</li>
                    <li>Google Analytics 4</li>
                    <li>Statsig</li>
                    <li>Optimizely</li>
                    <li>AppMetrica</li>
                    <li>AppsFlyer</li>
                </ul>
            </div>
            <div class="tools__group">
                <p class="tools__title">Web Analytics <span class="tools__subtitle">веб-аналитика</span></p>
                <ul class="tools__list">
                    <li>Google Tag Manager</li>
                    <li>Google Analytics 4</li>
                    <li>Google Tag</li>
                    <li>Tealium</li>
                    <li>Google Search Console</li>
                    <li>Яндекс Метрика</li>
                    <li>Яндекс Вебмастер</li>
                    <li>Looker Studio</li>
                    <li>BigQuery</li>
                </ul>
            </div>
            <div class="tools__group">
                <p class="tools__title">BI &amp; Business Analytics <span class="tools__subtitle">бизнес-аналитика и
                        отчётность</span></p>
                <ul class="tools__list">
                    <li>Power BI</li>
                    <li>Tableau</li>
                    <li>Looker</li>
                    <li>Metabase</li>
                    <li>Apache Superset</li>
                    <li>Yandex DataLens</li>
                    <li>Excel и Google Sheets</li>
                    <li>DAX</li>
                    <li>Power Query</li>
                </ul>
            </div>
        </div>
        <h4>Где работают</h4>
        <p>Продуктовые IT-компании, маркетплейсы и e-commerce, финтех, геймдев, маркетинговые агентства.</p>
        <h4>Это не ваш трек, если…</h4>
        <p>…вам неинтересно разбираться, как устроен бизнес, и объяснять выводы людям без технического бэкграунда.
        </p>
    </section>
    <section class="tracks__panel" id="track-engineer" data-panel="engineer">
        <h3>Engineer — инженер данных</h3>
        <p>Строит и поддерживает пайплайны: забирает данные из источников, чистит их, складывает в хранилище и
            следит, чтобы витрины обновлялись вовремя. Обычная неделя — подключение нового источника, починка
            упавшей загрузки, оптимизация тяжёлых запросов и проектирование витрины под задачу аналитиков.</p>
        <h4>Инструменты</h4>
        <div class="tools">
            <div class="tools__group">
                <p class="tools__title">Общие для всех треков</p>
                <ul class="tools__list">
                    <li>SQL</li>
                    <li>Python</li>
                    <li>Git</li>
                    <li>Linux</li>
                    <li>Jupyter</li>
                    <li>Docker</li>
                    <li>PostgreSQL</li>
                    <li>pandas</li>
                </ul>
            </div>
            <div class="tools__group">
                <p class="tools__title">Analytics Engineering <span class="tools__subtitle">подготовка аналитических
                        данных</span></p>
                <ul class="tools__list">
                    <li>dbt</li>
                    <li>ClickHouse</li>
                    <li>BigQuery</li>
                    <li>Snowflake</li>
                    <li>Redshift</li>
                    <li>Kimball</li>
                    <li>Data Vault</li>
                    <li>Great Expectations</li>
                    <li>Soda</li>
                </ul>
            </div>
            <div class="tools__group">
                <p class="tools__title">Data Engineering <span class="tools__subtitle">инженерия данных</span></p>
                <ul class="tools__list">
                    <li>Apache Airflow</li>
                    <li>Dagster</li>
                    <li>Apache Kafka</li>
                    <li>Apache Spark</li>
                    <li>PySpark</li>
                    <li>Kubernetes</li>
                    <li>Terraform</li>
                    <li>AWS / GCP / Azure / Yandex Cloud</li>
                    <li>REST API</li>
                    <li>CI/CD</li>
                    <li>YTsaurus</li>
                    <li>Yandex Data Proc</li>
                    <li>Yandex Data Transfer</li>
                </ul>
            </div>
        </div>
        <h4>Где работают</h4>
        <p>Компании с большими объёмами данных: банки, маркетплейсы, телеком, облачные провайдеры.</p>
        <h4>Это не ваш трек, если…</h4>
        <p>…вам скучно разбираться в инфраструктуре и чинить то, что сломалось ночью, а хочется самому отвечать на
            вопросы бизнеса.</p>
    </section>
    <section class="tracks__panel" id="track-scientist" data-panel="scientist">
        <h3>Scientist — data scientist</h3>
        <p>Строит модели: прогноз спроса, рекомендации, кредитный скоринг, антифрод. Обычная неделя — подготовка
            признаков, эксперименты с моделями, оценка качества и вывод модели в работу вместе с инженерами.</p>
        <h4>Инструменты</h4>
        <div class="tools">
            <div class="tools__group">
                <p class="tools__title">Общие для всех треков</p>
                <ul class="tools__list">
                    <li>SQL</li>
                    <li>Python</li>
                    <li>Git</li>
                    <li>Linux</li>
                    <li>Jupyter</li>
                    <li>Docker</li>
                    <li>PostgreSQL</li>
                    <li>pandas</li>
                </ul>
            </div>
            <div class="tools__group">
                <p class="tools__title">Data Science <span class="tools__subtitle">анализ и моделирование</span></p>
                <ul class="tools__list">
                    <li>NumPy</li>
                    <li>SciPy</li>
                    <li>statsmodels</li>
                    <li>scikit-learn</li>
                    <li>XGBoost</li>
                    <li>LightGBM</li>
                    <li>CatBoost</li>
                    <li>PyTorch</li>
                    <li>TensorFlow</li>
                    <li>Matplotlib</li>
                    <li>Seaborn</li>
                    <li>Plotly</li>
                    <li>Yandex DataSphere</li>
                </ul>
            </div>
            <div class="tools__group">
                <p class="tools__title">ML Engineering &amp; MLOps <span class="tools__subtitle">вывод моделей в
                        работу</span></p>
                <ul class="tools__list">
                    <li>MLflow</li>
                    <li>Kubernetes</li>
                    <li>FastAPI</li>
                    <li>BentoML</li>
                    <li>DVC</li>
                    <li>Weights &amp; Biases</li>
                    <li>Feature stores</li>
                    <li>Мониторинг моделей</li>
                </ul>
            </div>
        </div>
        <h4>Где работают</h4>
        <p>Банки и финтех, маркетплейсы и ритейл, такси и доставка, компании, которые делают AI-продукты.</p>
        <h4>Это не ваш трек, если…</h4>
        <p>…вас не тянет к математике и хочется быстрых ответов, а не недель экспериментов с неясным исходом.</p>
    </section>
</div>

## Куда дальше

- Общая база для всех треков — [[career/tracks/foundation]].
- Подробно о каждом направлении: [[career/tracks/analytics]], [[career/tracks/data-engineering]], [[career/tracks/data-science]].
- Чем различаются вакансии внутри аналитики — [[career/roles|роли]]: [[career/roles/data-analyst]], [[career/roles/product-analyst]], [[career/roles/bi-analyst]].
- Как сменить трек — [[career/transitions/analytics-to-ds]].
