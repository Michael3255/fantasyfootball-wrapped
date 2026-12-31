# Download your ESPN season

This command saves one season of your league to `data/espn-2026.json`. Git ignores the `data/` folder, so it stays on your computer. The file can include your league mates' real names, so don't share it. Your cookies are not in it.

## 1. Find your league ID

Open your league on [fantasy.espn.com](https://fantasy.espn.com). The league ID is the number after `leagueId=` in the address.

## 2. Copy your two cookies

A cookie is a small value your browser keeps so that a site remembers you are signed in. A private league needs two of them.

1. Stay signed in on fantasy.espn.com and press `F12`.
2. In Chrome or Edge, open **Application**, then **Cookies**, then the `espn.com` address. In Firefox, open **Storage**, then **Cookies**.
3. Find `espn_s2` and `SWID`, and copy each one's **Value**.

**These two values work like your password.** Don't put them in a chat, a screenshot, an issue or a commit.

## 3. Put them in `backend/.env.espn`

```sh
cd backend
cp .env.espn.example .env.espn
```

Open `.env.espn` in your editor and paste each value after its `=` sign, without spaces or quotes. Only this command reads the file, so the web server never sees your cookies.

## 4. Run it

```sh
uv run manage.py download_season
```

It finishes with every team's record and points. Compare a few with the ESPN app before trusting the file.

If matchups are still being played, the command says so. Run it again after the season ends to replace the file.

## If something goes wrong

| Message | What to do |
| --- | --- |
| ESPN refused the login | The cookies are wrong or expired. Sign in again and copy new ones. |
| A setting doesn't look right | Copy only the **Value**, not the cookie's name. |
| The ESPN account doesn't own a team here | Use the cookies of the person whose recap this is. |
| ESPN has no such league | Check the league ID and season. |
| ESPN's answer has changed shape | ESPN changed its unofficial data feed, so the code needs an update. |
