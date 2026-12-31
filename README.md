# 🎬 Movie Watchlist API

A fast, full-stack movie watchlist application built with **FastAPI**, **PostgreSQL**, **SQLAlchemy (async)**, and **Redis**.

Includes a REST API for authentication, watchlist management, global movie search via the **OMDb API**, filtering, sorting, pagination, and likes — plus a responsive ticket-stub web interface with light/dark theme support.

---

## ✨ Features

- **🔐 Authentication & Security**
  - User registration and JWT-based login
  - Non-blocking bcrypt password hashing (offloaded to worker threads via `anyio`)
  - Timing-attack mitigation on login for non-existent emails
  - Protected routes with strict per-user ownership checks
- **🎬 Watchlist Management**
  - Batch-create movies in a single round-trip (`INSERT ... RETURNING`)
  - Fetch, update, and delete movies owned by the current user
  - Like / unlike movies with duplicate prevention and live counts
- **🔎 Search, Filtering & Sorting**
  - Global movie search powered by the [OMDb API](https://www.omdbapi.com/) with concurrent async detail lookups and Redis caching
  - Search personal watchlist by title, filter by genre or watched status
  - Paginate with `limit`/`offset` and sort by `rating`, `year`, or `title`
- **⚡ Performance**
  - Fully async PostgreSQL driver (`asyncpg`) with tuned connection pooling
  - Composite database indexes for user lists, filtering, and vote joins
  - Shared Redis connection pool for HTML view caching and OMDb search caching
  - GZip response compression and `Cache-Control` headers for static assets
  - Zero redundant DB queries on user/movie ownership paths
- **🎨 Web Interface**
  - Server-rendered Jinja2 templates with vanilla JS and CSS
  - Inline global movie search with debouncing and abortable requests
  - Optimistic in-place like toggles and `DocumentFragment` rendering
  - Automatic OS-aware light/dark theme toggle persisted in `localStorage`

---

## 🛠️ Tech Stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.11+, FastAPI, Pydantic v2, Pydantic Settings |
| Database | PostgreSQL, SQLAlchemy 2.0 (Async), `asyncpg`, Alembic |
| Caching | Redis (`redis.asyncio` + `hiredis`) |
| HTTP Client | `httpx` (async, connection-pooled) |
| Auth | JWT (`python-jose`), `passlib` + `bcrypt` |
| Frontend | Jinja2, HTML5, CSS3, Vanilla JavaScript |
| Server | Uvicorn (`uvloop`/`httptools`), Gunicorn |
| Containers | Docker & Docker Compose |

---

## 🏗️ Architecture

```text
                    ┌──────────────────┐
                    │     Browser      │
                    │  HTML / CSS / JS │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │     FastAPI      │
                    │  GZip · Routers  │
                    └───┬────┬────┬────┘
                        │    │    │
          ┌─────────────┘    │    └──────────────┐
          ▼                  ▼                   ▼
  ┌──────────────┐   ┌──────────────┐    ┌──────────────┐
  │    Redis     │   │  PostgreSQL  │    │   OMDb API   │
  │ View & OMDb  │   │  SQLAlchemy  │    │ Async httpx  │
  │    Cache     │   │  + asyncpg   │    │  + Caching   │
  └──────────────┘   └──────────────┘    └──────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+ (with [`uv`](https://docs.astral.sh/uv/) recommended)
- Docker & Docker Compose (for PostgreSQL and Redis)
- Optional: a free [OMDb API key](https://www.omdbapi.com/apikey.aspx) for `/movies/search`

### 1. Clone & set up

```bash
git clone https://github.com/<your-username>/Movie_Watchlist_API.git
cd Movie_Watchlist_API
./setup.sh
```

`setup.sh` automatically:
1. Installs Python dependencies (`uv sync --extra test`, or falls back to `venv` + `pip`).
2. Generates `.env` with working local PostgreSQL/Redis defaults and a random `SECRET_KEY`.
3. Starts the PostgreSQL (`localhost:5433`) and Redis (`localhost:6379`) Docker containers and waits for Postgres to be ready.

### 2. Optional: enable global movie search

Add your free OMDb API key to `.env`:

```env
OMDB_API_KEY=your_api_key_here
```

### 3. Run the app

```bash
./run.sh              # Dev mode (runs migrations + uvicorn --reload)
./run.sh --prod       # Production mode (gunicorn with UvicornWorker)
./run.sh --no-migrate # Skip running Alembic migrations
```

Open:
- App: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## ⚙️ Environment Variables

| Variable | Description | Default in `setup.sh` |
| --- | --- | --- |
| `DATABASE_HOSTNAME` | PostgreSQL host | `localhost` |
| `DATABASE_PORT` | PostgreSQL port | `5433` |
| `DATABASE_USERNAME` | PostgreSQL username | `postgres` |
| `DATABASE_PASSWORD` | PostgreSQL password | `postgres` |
| `DATABASE_NAME` | PostgreSQL database name | `watchlist` |
| `SECRET_KEY` | JWT signing secret | Auto-generated hex |
| `ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime (minutes) | `60` |
| `REDIS_HOSTNAME` | Redis host | `localhost` |
| `REDIS_PORT` | Redis port | `6379` |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:8000` |
| `OMDB_API_KEY` | OMDb API key for `/movies/search` | *(empty — optional)* |

---

## 📡 API Endpoints

### Auth & Users

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/user/` | Register a new user |
| `POST` | `/login` | Obtain a JWT bearer token |
| `GET` | `/user/` | Get current user profile |
| `GET` | `/user/{id}` | Get user profile by ID (self only) |

### Movies & Votes

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/movies/` | List movies (`search`, `genre`, `watched`, `sort`, `limit`, `offset`) |
| `GET` | `/movies/search?query=` | Search movies via OMDb API (Redis-cached) |
| `GET` | `/movies/{id}` | Get a single movie with like count |
| `POST` | `/movies/` | Add one or more movies (JSON array) |
| `PUT` | `/movies/{id}` | Update a movie |
| `DELETE` | `/movies/{id}` | Delete a movie |
| `POST` | `/vote/` | Like (`dir: true`) or unlike (`dir: false`) a movie |

### Web & Utility

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Login / registration page |
| `GET` | `/dashboard` | Watchlist dashboard |
| `GET` | `/api` | API welcome message |
| `POST` | `/flush` | Flush Redis cache |

---

## 🐳 Docker Deployment

```bash
docker compose -f docker-compose_prod.yml up --build -d
```

The container runs `alembic upgrade head` automatically via `entrypoint.sh` before starting Uvicorn.

---

## 📂 Project Structure

```text
Movie_Watchlist_API/
├── alembic/
│   ├── versions/               # Database migrations (incl. performance indexes)
│   └── env.py
├── app/
│   ├── routers/
│   │   ├── auth.py             # Login & JWT issuance
│   │   ├── movie.py            # Watchlist CRUD & OMDb search endpoint
│   │   ├── user.py             # Registration & user endpoints
│   │   └── vote.py             # Like / unlike endpoints
│   ├── services/
│   │   └── omdb.py             # Async pooled OMDb client with Redis caching
│   ├── cache.py                # Shared async Redis pool & helpers
│   ├── config.py               # Pydantic settings
│   ├── database.py             # Async engine, pool & SessionDep
│   ├── main.py                 # FastAPI app, lifespan, middleware & views
│   ├── models.py               # SQLAlchemy models & indexes
│   ├── oauth2.py               # JWT creation & verification
│   ├── schemas.py              # Pydantic request/response schemas
│   └── utils.py                # Sync & async bcrypt helpers
├── static/
│   ├── css/style.css
│   └── js/                     # api.js, auth.js, dashboard.js, theme.js
├── templates/                  # base.html, index.html, dashboard.html
├── alembic.ini
├── Dockerfile
├── docker-compose_prod.yml
├── entrypoint.sh
├── pyproject.toml
├── requirements.txt
├── run.sh
├── setup.sh
├── uv.lock
└── README.md
```

---

## 📄 License

This project is open source and available for personal and educational use.
