# How changes get made

1. **Start with an issue.** Say what should exist and how you will know it works.
2. **Write a short plan** before writing code.
3. **Work on a branch.** One branch holds one change, with a short name like `feature/swipe-cards`, `fix/score-rounding` or `docs/project-setup`.
4. **Test it.** New behavior comes with a test.
5. **Open a pull request.** Say what you tested and what you didn't.
6. **Review, try it, then merge.** Nothing goes straight to `main`.

## Keeping the history readable

- **Titles** start with a verb and say what the change does: "Add swipe between cards", not "updates" or "fix stuff".
- **Descriptions** explain why the change was needed. Add `Closes #12` when it finishes an issue.
- **Pull requests** stay small enough to review in one sitting, and are squashed into one commit on `main`.
- **The record stays honest.** Dates, test results and known gaps are reported as they are.

## Rules

- **No secrets in Git.** ESPN's `espn_s2` and `SWID` cookies work like a password. Keep them, and the league ID, in `backend/.env.espn`, which Git ignores.
- **No league data in Git.** Real names, team names and scores belong to the people in the league.
- **No made-up data.** If ESPN can't be reached, stop and fix that instead of showing invented results.
- **Record big choices** in `docs/decisions.md`.
