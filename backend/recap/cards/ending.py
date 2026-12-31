from recap.cards.story import count, figure, line, ordinal, story
from recap.season import team_ids


def final(season):
    result = championship_result(season)
    if result is None:
        return None
    pickups = season.my_team["transactionCounter"]["acquisitions"]
    beats = {
        "pending": [
            line("One game left."),
            line("Everything you did this season led to this."),
            line("No pressure."),
        ],
        "won": [
            line(count(pickups, "pickup") + "."),
            figure("Champion."),
            line("There is no lesson here."),
        ],
        "lost": [
            line("All that."),
            *([line("The pickups.")] if pickups else []),
            line("For second place."),
        ],
    }
    return story("final", beats[result])


def player_card(season):
    """The whole season as one collectible card, so it is never left out."""
    moves = season.my_team["transactionCounter"]
    my_points = season.my_record["pointsFor"]
    rank = 1 + sum(points > my_points for points in season.rival_points)
    results = {"pending": "One game left", "won": "Champion", "lost": "Runner-up"}
    # ESPN ranks every team, but only playoff teams have a seed.
    place = season.my_team["playoffSeed"]
    playoff_teams = season.league["settings"]["scheduleSettings"]["playoffTeamCount"]
    finish = f"{ordinal(place)} {'seed' if place <= playoff_teams else 'place'}"
    stats = [
        ("Offense", f"{ordinal(rank)} of {len(season.teams)}"),
        ("Defense", "Please don’t ask"),
        ("Pickups", str(moves["acquisitions"])),
        ("Trades", str(moves["trades"])),
        ("Sleep", "Questionable"),
    ]
    return {
        "id": "player-card",
        "kind": "player",
        "season": season.year,
        "name": season.my_team["name"],
        "position": "Waiver Wire Wizard",
        "result": results.get(championship_result(season), finish),
        "stats": [{"label": label, "value": value} for label, value in stats],
        "signature": "Benching the right player",
    }


def championship_result(season):
    """ "pending", "won" or "lost", or None when I'm not in the championship game."""
    my_id = season.my_team["id"]
    bracket = [
        game
        for game in season.league["schedule"]
        if game.get("playoffTierType") == "WINNERS_BRACKET"
    ]
    periods = season.league["settings"]["scheduleSettings"]["matchupPeriods"]
    last_period = max(int(period) for period in periods)
    # A team that already lost can still be in the bracket, playing for third place.
    knocked_out = {
        game[side]["teamId"]
        for game in bracket
        if game["matchupPeriodId"] < last_period
        for side, winner in (("home", "AWAY"), ("away", "HOME"))
        if side in game and game["winner"] == winner
    }
    for game in bracket:
        teams = team_ids(game)
        if (
            game["matchupPeriodId"] == last_period
            and my_id in teams
            and len(teams) == 2
            and knocked_out.isdisjoint(teams)
        ):
            my_side = "HOME" if game["home"]["teamId"] == my_id else "AWAY"
            other_side = "AWAY" if my_side == "HOME" else "HOME"
            # ESPN's own verdict, because a game that hasn't started is 0-0.
            results = {"UNDECIDED": "pending", my_side: "won", other_side: "lost"}
            return results.get(game["winner"])
    return None
