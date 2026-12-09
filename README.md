# CollabBoard API

A team task and project management REST API - think of it as a small, clean Jira-style backend. Users register and log in with JWT, create projects, invite teammates, and manage tasks with priorities, due dates, assignees and comments.

**Live demo:** https://collabboard-api-4yq3.onrender.com
**Interactive API docs:** https://collabboard-api-4yq3.onrender.com/docs (auto-generated Swagger UI)

## Tech stack

- **Python 3.12 / FastAPI** - async-ready REST framework with automatic OpenAPI docs
- **PostgreSQL** (production, via Render) / **SQLite** (local dev and tests) through **SQLAlchemy 2.0** ORM
- **JWT authentication** (PyJWT) with PBKDF2-HMAC-SHA256 password hashing (600k iterations, per-user salt)
- **pytest + httpx** - integration test suite covering auth, permissions, filtering and pagination
- **Docker / docker-compose** - one-command local stack (API + Postgres)
- **GitHub Actions** - CI runs the full test suite on every push
- **Render** - production deploy (`render.yaml` blueprint: web service + managed Postgres)

## Features

- JWT register/login; every protected route requires a Bearer token
- Role-based access control: project **owner** vs **member** (only owners can edit/delete a project or manage its members)
- Task CRUD with `status` (todo / in_progress / done), `priority` (low / medium / high), assignee and due date
- Filtering by status/priority/assignee, case-insensitive search over title + description, and page/page_size pagination with totals
- Threaded comments on tasks
- Consistent error responses (401 unauthenticated, 403 not a member / not owner, 404 not found, 422 invalid input)

## Architecture

```
app/
  main.py         app factory, router wiring, health check
  config.py       environment-driven settings (DATABASE_URL, JWT_SECRET)
  database.py     SQLAlchemy engine/session, Base
  models.py       User, Project, ProjectMember, Task, Comment
  schemas.py      Pydantic request/response models
  security.py     password hashing + JWT encode/decode
  deps.py         auth dependency + RBAC helpers (require_member / require_owner)
  routers/        auth, projects, tasks, comments
tests/            pytest integration suite (runs against SQLite)
```

Data model: `User` 1—n `ProjectMember` n—1 `Project` 1—n `Task` 1—n `Comment`. `ProjectMember` is the join table that carries the per-project role, which is what makes the RBAC checks cheap (one indexed lookup per request).

## API overview

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| POST | `/api/v1/auth/register` | Create an account | - |
| POST | `/api/v1/auth/login` | Get a JWT | - |
| GET/POST | `/api/v1/projects` | List my projects / create one | Bearer |
| GET/PATCH/DELETE | `/api/v1/projects/{id}` | Read / update / delete a project | member / owner / owner |
| GET/POST | `/api/v1/projects/{id}/members` | List / add members | member / owner |
| DELETE | `/api/v1/projects/{id}/members/{user_id}` | Remove a member | owner |
| GET/POST | `/api/v1/projects/{id}/tasks` | List (filter/search/paginate) / create | member |
| GET/PATCH/DELETE | `/api/v1/projects/{id}/tasks/{task_id}` | Read / update / delete a task | member |
| GET/POST | `/api/v1/projects/{id}/tasks/{task_id}/comments` | List / add comments | member |
| GET | `/health` | Health check | - |

### Quick example

```bash
# register + login
curl -X POST <URL>/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email": "me@example.com", "name": "Me", "password": "password123"}'

TOKEN=$(curl -s -X POST <URL>/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email": "me@example.com", "password": "password123"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

# create a project and a high-priority task
curl -X POST <URL>/api/v1/projects -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"name": "Website Redesign"}'

curl -X POST <URL>/api/v1/projects/1/tasks -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"title": "Fix login bug", "priority": "high"}'
```

## Run locally

```bash
pip install -r requirements-dev.txt
uvicorn app.main:app --reload          # http://127.0.0.1:8000/docs
```

Or with Docker (API + Postgres):

```bash
docker compose up --build
```

## Tests

```bash
pytest -v
```

The suite runs against a throwaway SQLite database and covers: registration/login validation, duplicate-email and wrong-password rejection, owner/member/outsider permission boundaries, task CRUD, filtering, search, pagination and comments.

## Deployment (Render)

The repo ships a `render.yaml` blueprint: **New → Blueprint** on Render, point it at this repo, and it provisions the web service plus a free managed Postgres, wires `DATABASE_URL`, and generates a strong `JWT_SECRET`. Health checks hit `/health`.

Environment variables:

| Var | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy connection string (defaults to local SQLite) |
| `JWT_SECRET` | signing key for access tokens (generated on Render) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | token lifetime, default 120 |
