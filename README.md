# League Wrapped

An animated, swipeable recap of an ESPN fantasy football season.

> **Status:** early setup. The backend runs and answers a health check. There is no recap to see yet.

## Planned stack

- **Frontend:** React, Motion, Vite and TypeScript
- **Backend:** Django REST Framework

The backend will fetch a season from ESPN, work out the stats and send the frontend one finished recap.

## Project layout

| Path | What it holds |
| --- | --- |
| `backend/` | The Django API |
| `frontend/` | The React app (coming next) |
| `docs/decisions.md` | Why the project is built the way it is |
| `docs/espn-data.md` | How to download your season from ESPN |
| `CONTRIBUTING.md` | How a change goes from idea to `main` |

## Run the backend

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the right Python version and packages for you.

```sh
cd backend
cp .env.example .env
uv run --env-file .env manage.py runserver
```

Then open <http://localhost:8000/api/health/>. It should answer `{"status":"ok"}`.

## Check the backend

Run these from `backend/`. GitHub runs the same checks on every pull request.

```sh
uv run ruff check .
uv run ruff format --check .
uv run pytest
```
