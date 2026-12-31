# Decisions

Each entry says what was chosen, why, and what it costs. Newest first.

## 2026-12-31: Write the cards in the backend

- **Why:** each joke depends on a stat, so one function checks that it's true and fills in the names and numbers. A card whose joke isn't true for a season is left out. The code can be public without containing anyone's league.
- **Cost:** changing the wording of a card means changing Python, not the page.

## 2026-12-31: Write the frontend in TypeScript

- **Why:** TypeScript is JavaScript with type checks, so a misspelled field or a missing value shows up before the app runs.
- **Cost:** the shape of the backend's data has to be described in code.

## 2026-12-31: Use Django 5.2 instead of 6.1

- **Why:** 5.2 is a long-term support release, with security fixes until April 2028. Support for 6.1 ends in December 2027.
- **Cost:** no access to features added in 6.0 and 6.1.

## 2026-12-31: Save ESPN's answers in a file

- **Why:** the login cookies stay on one computer, the stats can be reworked without asking ESPN again, and the recap keeps working if ESPN changes its feed.
- **One change:** member IDs are replaced, because ESPN uses the `SWID` cookie as a person's ID.
- **Cost:** the file has to be downloaded again to pick up new scores.

## 2026-12-31: Leave out Django's login system

- **Why:** the API has no user accounts, so it needs fewer packages and settings.
- **Cost:** no Django admin site unless it is added back.

## 2026-12-31: Use ESPN for league data

- **Why:** Sleeper released its own season recap in December 2026.
- **Cost:** ESPN's data feed is unofficial and can change without notice. Private leagues also need login cookies.

## 2026-12-31: Keep the frontend and backend in one repository

- **Why:** one pull request can change both sides of a feature together.
- **Cost:** the automatic checks have to cover two languages.

## 2026-12-31: Start with SQLite

- **Why:** it is Django's default and needs no separate database server.
- **Cost:** hosting may call for a move to PostgreSQL later.
