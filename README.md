# League Wrapped

An animated, swipeable recap of an ESPN fantasy football season.

> **Status:** early setup. The title card and the first two recap cards work, with real numbers from a downloaded season. More cards are on the way.

## Stack

- **Frontend:** React, Motion, Vite and TypeScript
- **Backend:** Python, Django and Django REST Framework

The backend reads a season downloaded from ESPN, works out the stats and writes the cards. The frontend shows them.

## Project layout

| Path | What it holds |
| --- | --- |
| `backend/` | The Django API |
| `frontend/` | The React app |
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

## Run the frontend

You need [Node.js](https://nodejs.org/) 24.15 or newer, or 26. Keep the backend running and open a second terminal:

```sh
cd frontend
npm install
npm run dev
```

Then open <http://localhost:5173>. The card turns orange when your recap is ready. If there is no saved season yet, [download one](docs/espn-data.md) first.

## Check the backend

Run these from `backend/`. GitHub runs the same checks on every pull request.

```sh
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## Check the frontend

Run these from `frontend/`. GitHub runs these on every pull request too.

```sh
npm run lint
npm test
npm run build
```
