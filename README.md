# Кабинет покупателя — прототип B2B-портала

[![CI/CD](https://github.com/Lisangr/site-lk/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/Lisangr/site-lk/actions/workflows/ci-cd.yml)

Фронтенд-прототип личного кабинета покупателя для торговой компании: покупатель видит,
как обрабатывается его заявка, текущий статус, выбранные товары поставщиков с ценами
и может скачать счёт в PDF.

## Архитектура

```mermaid
flowchart LR
    subgraph Client["Клиент"]
        Browser["Браузер<br/>(React SPA)"]
    end

    subgraph Edge["Edge / TLS"]
        Caddy["Caddy<br/>статика + /api proxy<br/>security-заголовки, CSP,<br/>X-Request-ID, /metrics → 403"]
    end

    subgraph App["Приложение (docker compose)"]
        FastAPI["FastAPI<br/>api → services → repositories → models<br/>JSON-логи + X-Request-ID<br/>rate-limit, /metrics"]
        PG[("PostgreSQL 16<br/>orders, order_items,<br/>status_history")]
        Alembic["Alembic migrate<br/>(init-контейнер)"]
    end

    subgraph Obs["Observability (опционально)"]
        Prom["Prometheus"]
        Graf["Grafana + дашборд"]
        PGexp["postgres_exporter"]
    end

    subgraph CI["CI/CD (GitHub Actions)"]
        Checks["lint · typecheck · tests<br/>vitest · pytest · e2e"]
        Trivy["Trivy CRITICAL/HIGH"]
        GHCR["GHCR образы<br/>sha-&lt;7&gt; (immutable)"]
        Deploy["SSH deploy → VPS<br/>pull + up -d + smoke<br/>auto-rollback"]
    end

    Browser -->|HTTPS| Caddy
    Caddy -->|/api/*| FastAPI
    Caddy -->|/*| Browser
    FastAPI --> PG
    Alembic --> PG
    Prom -->|scrape /metrics| FastAPI
    Prom --> PGexp
    PGexp --> PG
    Prom --> Graf
    Checks --> Trivy --> GHCR --> Deploy --> Caddy
```

Поток запроса: браузер → Caddy (TLS, заголовки, статика) → FastAPI
(`/api/*`) → PostgreSQL. На каждый запрос сквозной `X-Request-ID` виден
в JSON-логах Caddy и backend. Мониторинг (`docker-compose.monitoring.yml`)
и Sentry — опциональные профили, по умолчанию выключены.

## Стек и выбор технологий

- **Frontend:** React 18 + TypeScript (`strict`) + Vite, Tailwind CSS, `lucide-react`, типизированная обёртка над `fetch` (`src/api/client.ts`).
  - *Почему выбраны:* строгий TypeScript снижает риск ошибок в контрактах API и денежных расчётах (цены хранятся в копейках); Vite даёт быструю сборку и удобное проксирование `/api` в dev-режиме; Tailwind CSS позволяет быстро выстроить аккуратную B2B-иерархию и адаптивную вёрстку под десктоп и мобильные устройства без лишних зависимостей.
- **Backend (дополнение):** Python, FastAPI + SQLAlchemy (async) + PostgreSQL.
  - *Почему выбраны:* FastAPI обеспечивает быструю разработку типизированного REST API с автогенерацией OpenAPI/Swagger (`/api/docs`) и удобную потоковую отдачу файлов (PDF/отчёт); связка async SQLAlchemy + PostgreSQL позволяет хранить состояние заявки, историю смены статусов и поддерживать корректный сброс демо-данных без ручного редактирования файлов.
- **Инфраструктура:** Docker Compose (`db` + `backend` + `web`), GitHub Container Registry (GHCR).
  - *Почему выбраны:* единый `docker compose up -d --build` гарантирует воспроизводимый запуск на любом сервере; фронтенд и Caddy упакованы в один самодостаточный образ `Dockerfile.web` (multi-stage: сборка Vite → caddy:2-alpine), поэтому на проде не нужны node/pip и исходники сборки; Caddy — единая точка входа для статики и reverse-proxy `/api` с автоматическим выпуском и продлением TLS-сертификата.

## Локальный запуск

### Вариант 1 — полный стек через Docker (рекомендуется)

```bash
docker compose up -d --build
```

- Приложение: `http://localhost`. Локально ничего настраивать не нужно:
  `SITE_ADDRESS` по умолчанию `:80` (HTTP без TLS). Для production задайте домен
  в `.env` (см. `.env.example`) или переменной окружения `SITE_ADDRESS` —
  Caddyfile подхватит её как `{$SITE_ADDRESS}` и автоматически выпустит
  TLS-сертификат.
- API напрямую: `http://localhost:8000`
- Swagger-документация API: `http://localhost:8000/api/docs`

### Вариант 2 — фронтенд в dev-режиме (hot reload)

```bash
docker compose up -d db backend   # только backend + БД
cd frontend
npm install
npm run dev                        # http://localhost:5173
```

Vite проксирует `/api` на `http://localhost:8000` (см. `vite.config.ts`).
Порт 8000 backend-контейнера проброшен в `docker-compose.yml`.

### Сброс демо-данных

Кнопка «Сбросить демо-данные» в шапке (или `POST /api/orders/reset`) пересоздаёт
заявку из файлов `data/*.json` / `data/*.csv`.

## DX: Makefile, качество кода, E2E

В корне — `Makefile` (требуется `make`; на Windows — Git Bash/WSL):

```bash
make up          # docker compose up -d --build
make down        # остановить стек
make lint        # ruff check + format --check (backend), eslint (frontend)
make typecheck   # mypy --strict (app/) + tsc --noEmit
make test        # pytest (backend) + vitest (frontend)
make e2e         # Playwright smoke (нужен поднятый стек)
make migrate     # alembic upgrade head в контейнере backend
make revision msg="описание"   # alembic revision --autogenerate
make backup      # infra/scripts/backup-pg.sh
```

Backend разложен по слоям `app/api → services → repositories → models`,
контракты — в `app/schemas.py` (pydantic), конфигурация — `app/config.py`
(pydantic-settings, только env-переменные). На `PATCH /status` и
`POST /reset` действует rate-limit (slowapi: 10/мин и 5/мин на IP).
Caddy отдаёт CSP и security-заголовки; E2E-тесты Playwright
(`frontend/e2e/order.spec.ts`) прогоняются в CI job `e2e` против полного
стека.

## Данные и миграции БД

Схема БД версионируется через **Alembic** (`backend/alembic/`). При старте стека
сервис `migrate` (init-контейнер) выполняет `alembic upgrade head`, затем
`python -m app.seed` — идемпотентный сидинг учебной заявки из `data/`
(пропускает непустую БД; `--force` перезаписывает). Backend стартует только
после успешного завершения `migrate` (`service_completed_successfully`), поэтому
миграции применяются до воркера и при деплое новых версий.

Ручные команды (из `backend/`):

```bash
alembic upgrade head          # применить миграции
alembic revision --autogenerate -m "описание"   # новая миграция
python -m app.seed            # сидинг (только пустая БД)
python -m app.seed --force    # перезаписать данные
```

## Резервное копирование БД

Скрипты в `infra/scripts/` (запускать на VPS рядом с compose-файлами):

```bash
./infra/scripts/backup-pg.sh            # дамп -> ./backups/daily|weekly (ротация 7 дневных / 4 недельных)
./infra/scripts/restore-pg.sh <dump>    # проверка восстановления в отдельную тестовую БД
```

Для регулярного запуска добавьте `backup-pg.sh` в cron, например ежедневно в 03:00:
`0 3 * * * cd /opt/site-lk && ./infra/scripts/backup-pg.sh >> /var/log/pg-backup.log 2>&1`

## Данные

Бэкенд читает `data/` при сидировании (сервис `migrate` при старте стека) и по reset:

- `*.json` — шапка заявки: `number`, `payer`/`buyer`, `supplier`, `items[]`
  (цены в копейках: `unitPriceKopecks`, `lineTotalKopecks`; статусы позиций
  `matched`/`pending`; `shippingEta`), `paymentStatus`, `processedCount`, `totalCount`.
- `*.csv` — fallback-источник позиций (те же поля, поддерживаются и рубли, и копейки).
- `*.pdf` — счёт, отдаётся по `GET /api/orders/{id}/invoice.pdf`.

## Статусы заявки (дизайн-решение)

Готовой цепочки статусов в задании нет — предложена своя, «глазами покупателя».
Статусы разделены на две группы, чтобы **обработка заявки не смешивалась с оплатой**:

**Обработка заявки:**
1. `Заявка получена` — регистрация, номер присвоен. Действий не требуется.
2. `Подбор товаров` — менеджер подбирает позиции у поставщиков (текущее состояние
   учебной заявки: 9 из 10 позиций).
3. `Требуется уточнение` — боковой статус: есть вопросы по позициям, **требуется
   действие покупателя** (подсвечивается в интерфейсе).
4. `Счёт сформирован` — предложение готово, счёт можно скачать и оплатить
   (**действие покупателя**).

**Оплата и доставка:**
5. `Оплата получена` — деньги поступили, заявка в работу.
6. `Товар отгружен` — сборка завершена, передано в доставку.
7. `Заявка выполнена` — закрыта.

Переходы в прототипе свободные (через модальное окно «Изменить статус» с описанием
каждого статуса) — это позволяет продемонстрировать все состояния интерфейса.
Отдельно от статуса обработки показывается `paymentStatus` (`unpaid`/`paid`) —
учебная заявка помечена «Не оплачено».

## Публикация

Прототип использует backend-API для хранения состояния заявки, отдачи PDF и генерации отчёта, поэтому оптимальный вариант деплоя — сервер с Docker:

1. **VPS + Docker + GHCR (основной способ, настраивается автоматически CI):** образы `ghcr.io/lisangr/site-lk-backend` и `ghcr.io/lisangr/site-lk-web` собираются в GitHub Actions и пушатся с тегами `sha-<7>` и `latest`. На сервере достаточно однократно:
   - склонировать репозиторий в `APP_DIR` (например `/opt/site-lk`);
   - выполнить `docker login ghcr.io` с PAT (`read:packages`), если пакеты приватные;
   - создать `.env` с `SITE_ADDRESS=ваш-домен` (например `example.com` или `IP-в-имени.nip.io`).

   Дальше каждый push в `main` сам обновляет `IMAGE_TAG` в `.env`, делает `pull` и `up -d` через `docker-compose.prod.yml`; при падении smoke-проверки CI автоматически откатывается на предыдущий тег (`.prev_tag`). Caddy получит TLS-сертификат от Let's Encrypt при первом старте. Учебные данные должны находиться в каталоге `data/`.

   Ручной запуск на сервере (если нужно вне CI):
   ```bash
   cd /opt/site-lk
   docker compose -f docker-compose.prod.yml pull
   docker compose -f docker-compose.prod.yml up -d
   ```
2. **VPS без Docker:** запустить backend через `uvicorn`, собрать фронтенд (`npm run build`) и раздавать `frontend/dist` любым статическим веб-сервером (Nginx/Caddy) с проксированием `/api` на порт backend.
3. **Только фронтенд (без backend):** при необходимости публикации на статическом хостинге (GitHub Pages / Netlify) достаточно заменить запросы в `src/api/client.ts` на статический импорт JSON и отдавать `dist/` (при этом динамическая смена статусов в БД, сброс и серверная выгрузка отчёта будут недоступны).

## Целевая серверная архитектура (предложение)

В проде вместо одного демо-эндпоинта `current`:

- **Хранение:** PostgreSQL — таблицы `orders`, `order_items`, `status_history`,
  `invoices` (связь счёта с заказом и версией PDF), `users`/`sessions` для авторизации.
- **API:** REST + OpenAPI; ключевые ресурсы `/orders`, `/orders/{id}/items`,
  `/orders/{id}/status`, `/orders/{id}/invoice`, `/orders/{id}/events`.
  Статусы менялись бы только через backend-сервис, а не напрямую клиентом.
- **Права доступа:** JWT/OAuth2; покупатель видит только свои заявки
  (фильтрация по `buyer_id` на уровне middleware/ORM), менеджер — свои.
- **Счета:** генерация PDF на бэкенде (например, из HTML-шаблона или DOCX→PDF),
  хранение в S3/MinIO, отдача по подписанным ссылкам; фиксация факта оплаты
  через webhook платёжного шлюза → переход `paymentStatus`.
- **Интеграция с учётным контуром:** backend как anti-corruption layer —
  синхронизация заявок/позиций из ERP по очереди (Kafka/RabbitMQ) или polling.

## CI/CD и эксплуатация

Настроен GitHub Actions пайплайн (`.github/workflows/ci-cd.yml`). На каждый push/PR выполняются `tsc --noEmit`, сборка Vite, `ruff`, `pytest` и валидация обоих compose-файлов. Далее CI собирает и пушит в GHCR два неизменяемых образа — `site-lk-backend` и `site-lk-web` (теги `sha-<7>` + `latest` для main, слой-кэш `type=gha`). На проде используется `docker-compose.prod.yml`: только `image:` без `build:`, без публикации порта backend наружу, с лимитами памяти/CPU и ротацией логов.

Деплой на VPS идёт по SSH (с верификацией `known_hosts`, секреты/переменные `VPS_*`): сервер обновляет `IMAGE_TAG` в `.env` (предыдущий сохраняется в `.prev_tag`), делает `pull` + `up -d` и проходит HTTPS smoke-проверку. При её падении шаг Rollback автоматически возвращает предыдущий тег и поднимает прошлые контейнеры — откат без участия человека. В Caddy — zstd/gzip и security-заголовки.

## Инфраструктура как код (Ansible)

Подготовка чистого VPS (Debian 12/13, Ubuntu 24.04) воспроизводима через
`infra/ansible/`. Ansible запускается с **Linux / macOS / WSL2**
(нативный Windows без WSL не поддерживается):

```bash
cd infra/ansible
cp inventory.ini.example inventory.ini        # указать хост
cp group_vars/all.yml.example group_vars/all.yml
ansible-playbook playbook.yml --check --diff   # dry-run
ansible-playbook playbook.yml                  # применение (идемпотентно)
```

- **security** — пользователь `deploy` (sudo только для docker-команд), sshd-hardening
  (`PasswordAuthentication no`, `PermitRootLogin no`, свой порт), fail2ban, ufw
  (открыты только SSH/80/443).
- **docker** — Docker Engine + Compose v2 plugin из официального репозитория,
  `daemon.json` (json-file логи 10m×3, `live-restore`).
- **app** — репозиторий клонируется в `/opt/customer-portal/site-lk`
  (`app_dir`; должен совпадать с `vars.APP_DIR`/`secrets.APP_DIR` в GitHub CI),
  `.env` из шаблона рядом с compose-файлами, systemd-таймер ежедневного
  `backup-pg.sh` (03:00), опциональный `docker login ghcr.io`.

Секреты (например, `vault_ghcr_token` для приватных образов) — через Ansible Vault:
`ansible-vault encrypt group_vars/all.yml`. CI проверяет `ansible-lint` и
`ansible-playbook --syntax-check` на каждый PR/push.

## Тестирование

**Backend** (`backend/`, конфиг в `pyproject.toml`):

- `ruff check` + `ruff format --check`, `mypy --strict` (весь `app/` типизирован);
- `pytest` — unit-тесты парсинга `data/order.json` (копейки→рубли, исключение
  `pending`-позиции) и интеграционные тесты API на **реальном PostgreSQL**:
  итог по оценённым позициям (`131 786 ₽`), переходы статусов с историей,
  `/api/orders/reset`, скачивание `invoice.pdf` и xlsx-отчёта.
  Без доступной БД интеграционные тесты помечаются `skipped`.
- В CI поднимается сервис `postgres:16-alpine`, применяются
  `alembic upgrade head` + `python -m app.seed`, затем `pytest -q`.

Запуск локально: `pip install -r requirements-dev.txt && pytest -q`
(для интеграционных тестов нужен доступный Postgres, например
`docker compose exec backend pytest -q` внутри контейнера).

**Frontend** (`frontend/`): `npm run lint` (ESLint flat config +
react-hooks), `npm test` (Vitest + React Testing Library: форматирование
сумм, поиск/фильтрация позиций, рендер «Ожидает подбора»).

## Мониторинг и наблюдаемость

- **Логи**: Caddy пишет JSON access-логи (включая `X-Request-ID`), backend —
  JSON-строку на каждый HTTP-запрос (`timestamp`, `level`, `request_id`,
  `method`, `path`, `status`, `duration_ms`). `X-Request-ID` принимается от
  клиента или генерируется backend'ом и возвращается в ответе; сквозной
  request-id виден в логах обоих сервисов. Логи просматриваются через `docker compose logs -f web backend`.
- **Метрики**: `prometheus-fastapi-instrumentator` отдаёт `/metrics`
  (http_requests_total, latency-гистограмма и др.). Наружу `/metrics`
  закрыт в Caddy (`403`) — доступен только внутри docker-сети.
- **Стек мониторинга** (опционально, не грузит VPS по умолчанию):

  ```bash
  docker compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d
  ```

  Поднимает Prometheus (scrape `backend:8000/metrics` + `postgres_exporter`),
  Grafana с готовым дашбордом «Customer Portal» (доступность сервисов,
  RPS, latency p95, 5xx, соединения и транзакции Postgres) и
  `postgres_exporter`. Порты Grafana `3000` и Prometheus `9090` привязаны к
  `127.0.0.1` — наружу не торчат, доступ через SSH-туннель
  (`ssh -L 3000:127.0.0.1:3000 user@vps`); пароль администратора —
  `GRAFANA_ADMIN_PASSWORD` в `.env`.

- **Трекинг ошибок (опционально)**: Sentry на backend (`SENTRY_DSN` в `.env`,
  инициализируется только при заданном значении) и на фронтенде
  (`VITE_SENTRY_DSN` — build-arg `Dockerfile.web` / `.env` для dev-сборки).
  Пустой DSN = полностью выключено.
- **Telegram-алерты**: при падении deploy-джобы GitHub Actions отправляет
  сообщение в Telegram-бота, если заданы secrets `TELEGRAM_BOT_TOKEN` и
  `TELEGRAM_CHAT_ID` (иначе шаг молча пропускается).

## Ограничения прототипа и использование AI

- Работа ведётся с одной «текущей» учебной заявкой (`/api/orders/current`) без авторизации и разграничения прав между компаниями.
- Переходы между статусами открыты вручную (через кнопку «Изменить статус») для демонстрации всех состояний интерфейса; в боевой системе смена этапов инициируется учётным контуром (1С/ERP) и платёжным шлюзом.
- Эндпоинт `invoice.pdf` отдаёт приложенный учебный PDF-файл из `data/`, а не генерирует новый документ при изменении статусов.
- Итог рассчитывается только по позициям со статусом `matched`; позиции в статусе `pending` («Ожидает подбора») исключены из суммы, чтобы не искажать стоимость нулями (учебный итог: `131 786,00 ₽` по 9 из 10 позиций).
- **Использование AI:** при разработке применялись AI-ассистенты (Cursor / Claude Code / Devin) на базе заранее описанного ТЗ для ускорения генерации UI-компонентов и схем данных. Итоговый код проверен вручную, прогнан через `tsc` и протестирован на граничных сценариях (необработанная позиция, переключение статусов, скачивание PDF, сброс демо-данных).
