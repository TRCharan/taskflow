# ⚡ TaskFlow

**A full-stack Flask task management platform with a JWT-secured REST API, role-based access control, and a server-rendered dashboard.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat&logo=flask&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?style=flat)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Production-4169E1?style=flat&logo=postgresql&logoColor=white)
![JWT](https://img.shields.io/badge/Auth-JWT-000000?style=flat&logo=jsonwebtokens)
![License](https://img.shields.io/badge/License-MIT-green?style=flat)

---

## Overview

TaskFlow is a Trello/Jira-style project and task manager built to demonstrate production backend patterns rather than a minimal CRUD demo. It ships **two parallel interfaces to the same data**: a server-rendered web app for humans, and a versioned JSON REST API for programmatic access — each with its own authentication strategy, because they solve different problems.

| | Web UI | REST API |
|---|---|---|
| **Auth** | Session cookies (Flask-Login) | Stateless JWT (24h expiry) |
| **Consumer** | Browser | Mobile apps, scripts, third-party integrations |
| **Use case** | Human navigation, forms | Automation, external tooling |

## Features

- 🔐 Dual authentication — session-based for the web app, JWT for the API
- 👥 Role-based access control — Admins see all projects, Users see only their own
- 📋 Full CRUD for Projects and Tasks, with status (`todo` / `in_progress` / `done`) and priority (`low` / `medium` / `high`)
- ⏰ Deadline tracking with automatic overdue detection
- 📊 Live dashboard with task statistics and per-project progress bars
- 🔍 Filterable task views by status and priority
- 🗃️ Database-agnostic — SQLite for local dev, PostgreSQL in production, zero code changes

## Architecture

```
┌─────────────┐         ┌──────────────────────┐         ┌──────────────┐
│   Browser   │────────▶│   Flask Blueprints    │────────▶│  SQLAlchemy  │
│  (Jinja2)   │ session │   auth / tasks / api  │   ORM   │     ORM      │
└─────────────┘ cookie  └──────────────────────┘         └──────┬───────┘
                                   ▲                              │
┌─────────────┐                   │ JWT Bearer                   ▼
│ External API│───────────────────┘                      ┌──────────────┐
│   Client    │                                            │  PostgreSQL  │
└─────────────┘                                            │  (or SQLite) │
                                                             └──────────────┘
```

**Application factory pattern** (`app/__init__.py`) creates the Flask app and registers three blueprints, keeping concerns isolated:
- `routes/auth.py` — registration, login, logout
- `routes/tasks.py` — server-rendered dashboard, project & task views
- `routes/api.py` — JWT-protected REST endpoints (`/api/v1/*`)

## Tech Stack

**Backend:** Python · Flask · Flask-SQLAlchemy · Flask-Login · Flask-Migrate · PyJWT
**Database:** PostgreSQL (production) · SQLite (development)
**Frontend:** Jinja2 templates · vanilla CSS (no framework)
**Deployment:** Gunicorn · Railway / Render

## Project Structure

```
taskflow/
├── app/
│   ├── __init__.py            # Application factory
│   ├── models/
│   │   ├── user.py            # User (role: admin/user), password hashing
│   │   ├── project.py         # Project, owns many Tasks
│   │   └── task.py            # Task (status, priority, deadline, is_overdue())
│   ├── routes/
│   │   ├── auth.py            # Register / Login / Logout
│   │   ├── tasks.py           # Web UI: dashboard, project & task CRUD
│   │   └── api.py             # REST API v1: JWT-protected JSON endpoints
│   ├── templates/             # Jinja2 views
│   └── static/css/            # Stylesheet
├── config.py                  # Env-driven config (dev/prod)
├── run.py                     # Entry point + Flask CLI commands
├── requirements.txt
├── Procfile                   # gunicorn start command (Railway/Render)
├── runtime.txt                # Python version pin
└── TESTING.md                 # Manual QA checklist
```

## Getting Started

### Prerequisites
- Python 3.11+
- pip

### Local Setup

```bash
git clone https://github.com/TRCharan/taskflow.git
cd taskflow

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env            # then edit SECRET_KEY / JWT_SECRET_KEY

flask init-db
flask seed-db                   # creates demo admin + user accounts

flask run
```

Visit `http://127.0.0.1:5000`. Seeded credentials are printed to the console after `flask seed-db`.

➡️ See [`TESTING.md`](./TESTING.md) for a full manual QA walkthrough of both the web UI and the REST API.

## REST API Reference

Base path: `/api/v1`. Protected routes require `Authorization: Bearer <token>`.

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/auth/token` | — | Exchange email + password for a JWT |
| `GET` | `/projects` | JWT | List projects (own, or all if admin) |
| `POST` | `/projects` | JWT | Create a project |
| `GET` | `/projects/:id` | JWT | Get project with its tasks |
| `DELETE` | `/projects/:id` | JWT | Delete a project |
| `POST` | `/projects/:id/tasks` | JWT | Create a task under a project |
| `PATCH` | `/tasks/:id` | JWT | Update task fields |
| `DELETE` | `/tasks/:id` | JWT | Delete a task |
| `GET` | `/tasks/stats` | JWT | Summary stats for the caller's tasks |
| `GET` | `/admin/users` | JWT + Admin | List all users |

<details>
<summary><strong>Example: full curl workflow</strong></summary>

```bash
# Authenticate
curl -X POST http://localhost:5000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@taskflow.com","password":"admin123"}'

# Create a project
curl -X POST http://localhost:5000/api/v1/projects \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Launch Campaign","description":"Q3 marketing push"}'

# Add a task
curl -X POST http://localhost:5000/api/v1/projects/1/tasks \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Draft landing page copy","priority":"high","deadline":"2026-07-15"}'
```
</details>

## Deployment

Deploy-ready out of the box — includes `Procfile`, `runtime.txt`, and environment-driven config that auto-switches between SQLite and PostgreSQL.

➡️ **Full step-by-step instructions:** [`DEPLOYMENT.md`](./DEPLOYMENT.md)

Quick reference:

```bash
# Railway (via CLI, after railway login && railway init)
railway up
railway run flask init-db
railway run flask seed-db

# Render — set in dashboard:
# Build:  pip install -r requirements.txt
# Start:  gunicorn run:app
```

## License

MIT — free to use, modify, and learn from.
