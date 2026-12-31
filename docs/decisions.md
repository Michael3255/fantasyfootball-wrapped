# Decisions

Each entry says what was chosen, why, and what it costs. Newest first.

## 2026-12-31: Use ESPN for league data

- **Why:** Sleeper released its own season recap in December 2026.
- **Cost:** ESPN's data feed is unofficial and can change without notice. Private leagues also need login cookies.

## 2026-12-31: Keep the frontend and backend in one repository

- **Why:** one pull request can change both sides of a feature together.
- **Cost:** the automatic checks have to cover two languages.

## 2026-12-31: Start with SQLite

- **Why:** it is Django's default and needs no separate database server.
- **Cost:** hosting may call for a move to PostgreSQL later.
