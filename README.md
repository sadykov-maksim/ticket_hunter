<div align="center">

# 🎟 TICKET HUNTER

**Telegram-бот с готовым Mini App и shadcn/ui админ-панелью для автоматического отслеживания появления билетов на концерты, фестивали и события.**

<p>
  <a href="./README.md"><img src="https://img.shields.io/badge/Lang-%F0%9F%87%B7%F0%9F%87%BA%20%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-e11d48?style=for-the-badge" alt="Русский" /></a>
  <a href="./README.en.md"><img src="https://img.shields.io/badge/Lang-%F0%9F%87%AC%F0%9F%87%A7%20English-27272a?style=for-the-badge" alt="English" /></a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Aiogram-3.x-26A5E4?style=flat-square&logo=telegram&logoColor=white" alt="Aiogram 3" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/shadcn%2Fui-000000?style=flat-square&logo=shadcnui&logoColor=white" alt="shadcn/ui" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL 16" />
  <img src="https://img.shields.io/badge/Redis-7-DC382D?style=flat-square&logo=redis&logoColor=white" alt="Redis 7" />
  <img src="https://img.shields.io/badge/Celery-5.4-37814A?style=flat-square&logo=celery&logoColor=white" alt="Celery" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker Compose" />
</p>

<p>
  <a href="https://t.me/sadykov_maksim"><img src="https://img.shields.io/badge/%D0%A2%D0%B5%D1%85%D0%BF%D0%BE%D0%B4%D0%B4%D0%B5%D1%80%D0%B6%D0%BA%D0%B0-Telegram-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Техподдержка в Telegram" /></a>
  <a href="#-поддержать-проект"><img src="https://img.shields.io/badge/%D0%9F%D0%BE%D0%B4%D0%B4%D0%B5%D1%80%D0%B6%D0%B0%D1%82%D1%8C%20%D0%BC%D0%BE%D0%BD%D0%B5%D1%82%D0%BE%D0%B9-%E2%98%95%20Donate-e11d48?style=for-the-badge" alt="Поддержать монетой" /></a>
  <a href="#-как-запустить"><img src="https://img.shields.io/badge/%D0%91%D1%8B%D1%81%D1%82%D1%80%D1%8B%D0%B9%20%D1%81%D1%82%D0%B0%D1%80%D1%82-Docker-27272a?style=for-the-badge&logo=docker&logoColor=white" alt="Быстрый старт" /></a>
</p>

<p>
  <a href="#-скриншоты">Скриншоты</a> •
  <a href="#-готовый-telegram-mini-app-webapp">Mini App</a> •
  <a href="#-панель-администратора-frontend">Админ-панель</a> •
  <a href="#-как-запустить">Как запустить</a> •
  <a href="#-техническая-поддержка">Поддержка</a> •
  <a href="#-поддержать-проект">Поддержать проект</a>
</p>

</div>

---

## О проекте

**TICKET HUNTER** — это Telegram-бот для автоматического отслеживания появления билетов на концерты, фестивали, спортивные и другие мероприятия.

Если билеты закончились (*sold out*), не нужно переплачивать перекупщикам и вручную обновлять сайт каждые пять минут. Вы выбираете событие (по названию, городу или ссылке), задаёте нужные фильтры — **TICKET HUNTER** сам проверяет наличие у официальных продавцов и мгновенно присылает уведомление в Telegram, когда появляются подходящие места (из-за возвратов, снятия брони или открытия новой квоты).

> **Важно:** бот не покупает и не бронирует билеты самостоятельно — он уведомляет о появлении мест и даёт прямую ссылку на официального продавца.

---

## 📸 Скриншоты

### Telegram Mini App (`webapp/`)

<table>
  <tr>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-home.png" alt="Афиша Mini App" width="220" /><br />
      <sub><b>Афиша и поиск</b><br />Категории, фильтры, стеклянный док</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-event-detail.png" alt="Детальная карточка мероприятия" width="220" /><br />
      <sub><b>Детальная карточка</b><br />Постер, дата, площадка, наличие</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-tracking.png" alt="Настройка мониторинга" width="220" /><br />
      <sub><b>Настройка мониторинга</b><br />Фильтры, промокод, Telegram Stars</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-city-selector.png" alt="Выбор города" width="220" /><br />
      <sub><b>Выбор города</b><br />Поиск по 25+ городам и топ-5</sub>
    </td>
  </tr>
</table>

### Панель администратора (`frontend/` — shadcn/ui `dashboard-01`)

<p align="center">
  <img src="docs/screenshots/admin-dashboard.png" alt="Дашборд администратора" width="100%" /><br />
  <sub><b>Дашборд:</b> сворачиваемый сайдбар, 4 KPI-карточки, график Recharts и таблица с вкладками</sub>
</p>

<details>
  <summary><b>Ещё скриншоты админ-панели (Аналитика и Мероприятия)</b></summary>
  <br />
  <p align="center">
    <img src="docs/screenshots/admin-analytics.png" alt="Аналитика воронки" width="100%" /><br />
    <sub><b>Аналитика воронки:</b> 14 событий воронки продаж и атрибуция трафика (UTM / ref)</sub>
  </p>
  <br />
  <p align="center">
    <img src="docs/screenshots/admin-events.png" alt="Управление мероприятиями" width="100%" /><br />
    <sub><b>Мероприятия:</b> таблица с поиском, сортировкой, популярными позициями и эмуляцией возврата билетов</sub>
  </p>
</details>

---

## 📱 Готовый Telegram Mini App (`webapp/`)

В проект уже входит **полноценный современный Telegram Mini App**, построенный на **React + TypeScript + Tailwind CSS + shadcn/ui + Radix UI + Vaul + Framer Motion**:

- **Афиша мероприятий** с категориями (`Все`, `Концерты`, `Фестивали`, `Рок`, `Хип-хоп`, `Инди`, `Спорт`, `Стендап`), фильтрами (`Все`, `В продаже`, `Нет билетов`, `Избранное`) и сортировкой.
- **Поиск по названию и проверка по ссылке** прямо под полосой категорий.
- **Селектор города** с поиском по 25+ городам России, быстрыми чипами топ-5 популярных городов и возможностью указать свой город.
- **Отдельная детальная карточка мероприятия** с чистой обложкой, датой/площадкой, ценой, временем последней проверки, ручным обновлением наличия, списком категорий билетов, «Избранным» и похожими событиями.
- **Настройка мониторинга** (отдельная страница): количество билетов (1–4), максимальная цена за билет (слайдер + быстрые чипы), категория, «только соседние места», промокоды и оплата через **Telegram Stars (`XTR`)**.
- **Личный кабинет** с аватаркой пользователя из Telegram, активными и завершёнными отслеживаниями, историей платежей, настройками уведомлений и обращением в поддержку.
- **Адаптивный интерфейс** в тёмной теме с красным акцентом и полупрозрачной плавающей нижней навигацией.
- **Интеграция с Telegram-ботом**: команда `/start` открывает хаб с кнопкой запуска Mini App и списком активных отслеживаний (с отметкой популярных мероприятий 🔥).

---

## 🖥 Панель администратора (`frontend/`)

Отдельная веб-админка на **React + TypeScript + shadcn/ui** по архитектуре блока `dashboard-01` (**sidebar + charts + data table**):

- **Сворачиваемый сайдбар** с группировкой разделов и живыми бейджами (открытые тикеты поддержки и ошибки мониторинга).
- **Дашборд** с 4 KPI-карточками, интерактивными графиками **Recharts** (воронка продаж и источники трафика) и таблицей с вкладками (`Системный журнал`, `Мониторинг`, `Мероприятия`).
- **Универсальные таблицы** (`DataTable`) с поиском, сортировкой по колонкам и пагинацией.
- **Все 11 разделов**: Дашборд, Аналитика, Пользователи, Мероприятия, Мониторинг, Платежи (с модалкой возврата Stars), Поддержка (с модалкой ответа в Telegram), Тарифы, Источники данных, Рассылки, Промокоды.

---

## 🧱 Стек и сервисы (`docker-compose.yml`)

| Сервис | Технология | Назначение |
| --- | --- | --- |
| `postgres` | PostgreSQL 16 | Основная БД (15 таблиц из ТЗ + `admin_users`, `tariffs`, `broadcasts`) |
| `redis` | Redis 7 | Брокер Celery, кэш состояния mock-событий, FSM-хранилище бота |
| `backend` | FastAPI + SQLAlchemy + Alembic | REST API, миграции и начальное сидирование (запускаются автоматически) |
| `worker` | Celery worker | Фоновая проверка билетов, объединение задач по `event_id`, защита от дублей (SHA-256) |
| `beat` | Celery beat | Планировщик проверок и автозавершения прошедших событий |
| `bot` | Aiogram 3 | Telegram-бот (команда `/start`, уведомления, Telegram Stars, возвраты) |
| `webapp` | React + Vite + shadcn/ui | Telegram Mini App (`/webapp/`) |
| `frontend` | React + Vite + shadcn/ui + Recharts | Панель администратора (`/`) |
| `nginx` | Nginx 1.27 | Единая точка входа на `http://localhost` |

---

## 🚀 Как запустить

### Требования
- **Docker** и **Docker Compose** (v2)
- Токен Telegram-бота от [@BotFather](https://t.me/BotFather)

### Шаг 1. Подготовьте `.env`

Windows (PowerShell):
```powershell
Copy-Item .env.example .env
```

Linux / macOS:
```bash
cp .env.example .env
```

Откройте `.env` и заполните минимум:
```env
BOT_TOKEN=ваш_токен_от_BotFather
BOT_USERNAME=username_вашего_бота
ADMIN_EMAIL=admin@tickethunter.local
ADMIN_PASSWORD=надёжный_пароль
SECRET_KEY=длинная_случайная_строка
```

> Для открытия **Mini App внутри Telegram** нужен публичный **HTTPS**-адрес (Telegram запрещает `http://localhost`): укажите его в `WEBAPP_URL` (например, `https://your-domain.com/webapp/`) и `EVENT_REDIRECT_BASE_URL` (например, `https://your-domain.com/api/v1/redirect`). Для быстрого локального теста подойдёт `cloudflared` или `ngrok`, для продакшена — VPS с доменом и SSL (Let's Encrypt / Cloudflare).

### Шаг 2. Запустите все сервисы

```bash
docker compose up --build -d
```

При старте `backend` автоматически применит миграции Alembic и заполнит БД демо-данными (`app.seed`).

### Шаг 3. Откройте сервисы

| Интерфейс | Адрес |
| --- | --- |
| **Панель администратора** | `http://localhost/` (по умолчанию `admin@tickethunter.local` / `admin12345`) |
| **Telegram Mini App** | `http://localhost/webapp/` |
| **API Swagger** | `http://localhost/docs` |
| **Политика конфиденциальности** | `http://localhost/api/v1/legal/privacy` |
| **Условия оказания услуг** | `http://localhost/api/v1/legal/terms` |

### Полезные команды

```bash
# Логи бота и воркеров
docker compose logs -f bot worker beat

# Прогон тестов внутри контейнера backend
docker compose exec -T backend pytest -v

# Остановка
docker compose down
```

---

## 🧪 Как проверить полный сценарий без внешних API

Подробный разбор доступности API билетных операторов: [docs/operators_research.md](docs/operators_research.md).

Сейчас в проекте реализованы:
- **`MockTicketAdapter`** (`mock`) — работает сразу из коробки без токенов (5 демо-мероприятий в Москве, Санкт-Петербурге, Екатеринбурге, Казани и Новосибирске).
- **`TimepadAdapter`** (`timepad`) — включается при указании `TIMEPAD_API_TOKEN` в `.env`.
- Контракт адаптеров (`backend/app/adapters/base.py`) и заглушки для Яндекс Афиши, Kassir.ru, МТС Live (Ticketscloud), Ticketland и RedKassa (выключены до получения партнёрских ключей).

Проверка воронки:
1. Откройте бота `/start` (можно с UTM-меткой: `/start src-vk__cmp-test`).
2. Откройте Mini App (`http://localhost/webapp/` или через кнопку в боте при настроенном HTTPS `WEBAPP_URL`).
3. Выберите мероприятие со статусом «Нет билетов», настройте параметры мониторинга (тестовый промокод: `HUNTER15`).
4. В админ-панели → **Мероприятия** нажмите **«Вернуть билеты»** у демо-события — Celery автоматически проверит наличие и отправит уведомление пользователям, чьи фильтры совпали.

---

## 💬 Техническая поддержка

По всем вопросам запуска, настройки, багов, интеграций с билетными операторами и доработок пишите в Telegram:

<a href="https://t.me/sadykov_maksim"><img src="https://img.shields.io/badge/Telegram-%40sadykov__maksim-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram @sadykov_maksim" /></a>

👉 **https://t.me/sadykov_maksim**

---

## ☕ Поддержать проект

Проект **бесплатный** и развивается на энтузиазме. Если **TICKET HUNTER** оказался вам полезен — **поддержите монетой**! Это помогает оплачивать сервер, развивать новые интеграции и быстрее выпускать обновления.

<a href="https://t.me/sadykov_maksim"><img src="https://img.shields.io/badge/%D0%9F%D0%BE%D0%B4%D0%B4%D0%B5%D1%80%D0%B6%D0%B0%D1%82%D1%8C%20%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82-%E2%98%95%20%D0%9D%D0%B0%D0%BF%D0%B8%D1%81%D0%B0%D1%82%D1%8C%20%D0%B2%20Telegram-e11d48?style=for-the-badge&logo=telegram&logoColor=white" alt="Поддержать проект" /></a>

Напишите в Telegram для реквизитов поддержки: **[https://t.me/sadykov_maksim](https://t.me/sadykov_maksim)**.

<!-- При желании замените ссылку выше на прямую ссылку для донатов (Boosty / CloudTips / ЮMoney / криптокошелёк). -->
