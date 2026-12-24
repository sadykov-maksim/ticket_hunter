<div align="center">

# 🎟 TICKET HUNTER

**A Telegram bot with a ready-made Mini App and a shadcn/ui admin dashboard for automatic ticket restock monitoring across concerts, festivals, and live events.**

<p>
  <a href="./README.md"><img src="https://img.shields.io/badge/Lang-%F0%9F%87%B7%F0%9F%87%BA%20%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-27272a?style=for-the-badge" alt="Русский" /></a>
  <a href="./README.en.md"><img src="https://img.shields.io/badge/Lang-%F0%9F%87%AC%F0%9F%87%A7%20English-e11d48?style=for-the-badge" alt="English" /></a>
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
  <a href="https://t.me/sadykov_maksim"><img src="https://img.shields.io/badge/Support-Telegram-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram Support" /></a>
  <a href="#-support-the-project"><img src="https://img.shields.io/badge/Buy%20a%20Coffee-%E2%98%95%20Donate-e11d48?style=for-the-badge" alt="Donate" /></a>
  <a href="#-quick-start"><img src="https://img.shields.io/badge/Quick%20Start-Docker-27272a?style=for-the-badge&logo=docker&logoColor=white" alt="Quick Start" /></a>
</p>

<p>
  <a href="#-screenshots">Screenshots</a> •
  <a href="#-ready-made-telegram-mini-app-webapp">Mini App</a> •
  <a href="#-admin-dashboard-frontend">Admin Panel</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-technical-support">Support</a> •
  <a href="#-support-the-project">Donate</a>
</p>

</div>

---

## About the Project

**TICKET HUNTER** is a Telegram bot designed to automatically monitor ticket availability for concerts, festivals, sports matches, and other live events.

When an event is *sold out*, users don't have to overpay scalpers or refresh ticketing websites manually. Just pick an event (by title, city, or official URL), configure your filters, and **TICKET HUNTER** continuously checks official sellers in the background and sends an instant Telegram notification as soon as matching tickets return (cancellations, refunds, released holds, or extra quotas).

> **Note:** The bot does not automatically purchase or reserve tickets — it alerts users when seats appear and provides a direct link to the official vendor.

---

## 📸 Screenshots

### Telegram Mini App (`webapp/`)

<table>
  <tr>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-home.png" alt="Mini App Events Feed" width="220" /><br />
      <sub><b>Discovery & Search</b><br />Categories, filters, glassy bottom dock</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-event-detail.png" alt="Event Detail Page" width="220" /><br />
      <sub><b>Event Detail Page</b><br />Poster, date, venue, live availability</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-tracking.png" alt="Tracking Configuration" width="220" /><br />
      <sub><b>Tracking Setup</b><br />Filters, promo codes, Telegram Stars</sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/miniapp-city-selector.png" alt="City Selector" width="220" /><br />
      <sub><b>City Selector</b><br />Searchable 25+ cities & top-5 chips</sub>
    </td>
  </tr>
</table>

### Admin Dashboard (`frontend/` — shadcn/ui `dashboard-01`)

<p align="center">
  <img src="docs/screenshots/admin-dashboard.png" alt="Admin Dashboard" width="100%" /><br />
  <sub><b>Dashboard:</b> collapsible sidebar, 4 KPI cards, Recharts area/bar chart, and tabbed DataTable</sub>
</p>

<details>
  <summary><b>More Admin Panel Screenshots (Analytics & Events)</b></summary>
  <br />
  <p align="center">
    <img src="docs/screenshots/admin-analytics.png" alt="Funnel Analytics" width="100%" /><br />
    <sub><b>Funnel Analytics:</b> 14 sales funnel events and traffic attribution (UTM / referral)</sub>
  </p>
  <br />
  <p align="center">
    <img src="docs/screenshots/admin-events.png" alt="Events Management" width="100%" /><br />
    <sub><b>Events:</b> searchable & sortable DataTable with popular toggles and mock ticket restock trigger</sub>
  </p>
</details>

---

## 📱 Ready-Made Telegram Mini App (`webapp/`)

The repository ships with a **full-featured Telegram Mini App** built with **React + TypeScript + Tailwind CSS + shadcn/ui + Radix UI + Vaul + Framer Motion**:

- **Events feed** with categories, quick availability/favorites filters, and sorting.
- **Search by title or paste an official event URL** directly beneath the category strip.
- **Searchable City Selector** covering 25+ Russian cities, top-5 quick chips, and custom city entry.
- **Dedicated Event Detail page** with a crisp rounded poster, date & venue tiles, live availability check button, offer list, favorites, and related events.
- **Tracking Configuration page**: ticket quantity (1–4), max price per ticket (slider + quick presets), category filter, adjacent-seats toggle, promo code support, and **Telegram Stars (`XTR`)** checkout.
- **User Account tab** with Telegram avatar, active & completed tracking tasks, payment history, notification settings, and support form.
- **Modern dark UI** with crimson-red accents and a translucent floating glass bottom navigation dock.
- **Bot hub integration**: `/start` launches a clean hub with the Mini App button and highlights the user's active tracked events (including popular events 🔥).

---

## 🖥 Admin Dashboard (`frontend/`)

A standalone web admin panel built with **React + TypeScript + shadcn/ui** following the **`dashboard-01`** layout (*sidebar + charts + data table*):

- **Collapsible sidebar** with grouped navigation and live badge counters (open support tickets and monitoring errors).
- **Dashboard** with 4 KPI cards, interactive **Recharts** visualizations (funnel & traffic sources), and a tabbed DataTable (`System Logs`, `Monitoring`, `Events`).
- **Reusable `DataTable`** component with instant search, column sorting, and pagination.
- **All 11 sections**: Dashboard, Analytics, Users, Events, Monitoring, Payments (with Stars refund modal), Support (with Telegram reply modal), Tariffs, Data Sources, Broadcasts, and Promo Codes.

---

## 🧱 Tech Stack & Services (`docker-compose.yml`)

| Service | Technology | Purpose |
| --- | --- | --- |
| `postgres` | PostgreSQL 16 | Primary DB (15 spec tables + `admin_users`, `tariffs`, `broadcasts`) |
| `redis` | Redis 7 | Celery broker, mock event state cache, bot FSM storage |
| `backend` | FastAPI + SQLAlchemy + Alembic | REST API, automatic migrations & initial seeding |
| `worker` | Celery worker | Background ticket checks, coalesced by `event_id`, SHA-256 deduplication |
| `beat` | Celery beat | Periodic check scheduler and automatic expiration after event start |
| `bot` | Aiogram 3 | Telegram bot (`/start` hub, alerts, Telegram Stars, refunds) |
| `webapp` | React + Vite + shadcn/ui | Telegram Mini App (`/webapp/`) |
| `frontend` | React + Vite + shadcn/ui + Recharts | Admin panel (`/`) |
| `nginx` | Nginx 1.27 | Unified reverse proxy on `http://localhost` |

---

## 🚀 Quick Start

### Requirements
- **Docker** and **Docker Compose** (v2)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)

### Step 1. Create `.env`

Windows (PowerShell):
```powershell
Copy-Item .env.example .env
```

Linux / macOS:
```bash
cp .env.example .env
```

Fill in at least the following values:
```env
BOT_TOKEN=your_botfather_token
BOT_USERNAME=your_bot_username
ADMIN_EMAIL=admin@tickethunter.local
ADMIN_PASSWORD=strong_password
SECRET_KEY=long_random_secret_string
```

> **Note for Telegram Mini App:** Telegram requires a public **HTTPS** URL (`http://localhost` is rejected inside Telegram). Set `WEBAPP_URL` (e.g. `https://your-domain.com/webapp/`) and `EVENT_REDIRECT_BASE_URL` (e.g. `https://your-domain.com/api/v1/redirect`). Use `cloudflared` / `ngrok` for quick testing or a VPS with Let's Encrypt / Cloudflare for production.

### Step 2. Start all services

```bash
docker compose up --build -d
```

On startup, `backend` automatically runs Alembic migrations and seeds demo data (`app.seed`).

### Step 3. Open the interfaces

| Interface | URL |
| --- | --- |
| **Admin Panel** | `http://localhost/` (default: `admin@tickethunter.local` / `admin12345`) |
| **Telegram Mini App** | `http://localhost/webapp/` |
| **API Swagger Docs** | `http://localhost/docs` |
| **Privacy Policy** | `http://localhost/api/v1/legal/privacy` |
| **Terms of Service** | `http://localhost/api/v1/legal/terms` |

### Useful Commands

```bash
# Tail bot and worker logs
docker compose logs -f bot worker beat

# Run tests inside backend container
docker compose exec -T backend pytest -v

# Stop the stack
docker compose down
```

---

## 🧪 Testing the Full Flow Without External APIs

See the operator API research report: [docs/operators_research.md](docs/operators_research.md).

Currently included adapters:
- **`MockTicketAdapter`** (`mock`) — works out of the box with no API keys (5 demo events across Moscow, Saint Petersburg, Yekaterinburg, Kazan, and Novosibirsk).
- **`TimepadAdapter`** (`timepad`) — activates when `TIMEPAD_API_TOKEN` is set in `.env`.
- Adapter interface (`backend/app/adapters/base.py`) and placeholders for Yandex Afisha, Kassir.ru, MTS Live (Ticketscloud), Ticketland, and RedKassa (disabled until partner API keys are obtained).

Quick test flow:
1. Send `/start` to the bot (optionally with UTM params: `/start src-vk__cmp-test`).
2. Open the Mini App (`http://localhost/webapp/` or via the bot button when HTTPS `WEBAPP_URL` is configured).
3. Select a sold-out event and configure tracking (test promo code: `HUNTER15`).
4. In the Admin Panel → **Events**, click **Restore tickets** on the demo event — Celery checks availability and dispatches notifications to matching users.

---

## 💬 Technical Support

For setup help, bug reports, custom integrations, or feature requests, message on Telegram:

<a href="https://t.me/sadykov_maksim"><img src="https://img.shields.io/badge/Telegram-%40sadykov__maksim-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Telegram @sadykov_maksim" /></a>

👉 **https://t.me/sadykov_maksim**

---

## ☕ Support the Project

This project is **free** and maintained independently. If **TICKET HUNTER** saved you time or helped you catch tickets, consider **tossing a coin** to support hosting costs, new ticketing integrations, and future updates!

<a href="https://t.me/sadykov_maksim"><img src="https://img.shields.io/badge/Support%20the%20Project-%E2%98%95%20Message%20on%20Telegram-e11d48?style=for-the-badge&logo=telegram&logoColor=white" alt="Support the Project" /></a>

Message on Telegram for donation details: **[https://t.me/sadykov_maksim](https://t.me/sadykov_maksim)**.

<!-- You can replace the link above with a direct donation link (Boosty / Ko-fi / Buy Me a Coffee / crypto wallet). -->
