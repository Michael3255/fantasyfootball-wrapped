"""Cards about close calls, excuses and the odd week that went right."""

from recap.cards.story import (
    display_name,
    figure,
    line,
    number_word,
    ordinal,
    ordinal_word,
    points_scored,
    points_text,
    score_text,
    story,
)
from recap.lineups import benched, starters

CLOSE_LOSS = 5
EXCUSABLE_LOSS = 3
MOST_FACTS = 3


def perfect_lineup(season):
    league_size = len(season.teams)
    games = [
        game
        for game in season.my_games
        if game.is_win
        and is_ranked(season, game)
        and game.points == game.best_possible
        # The middle team of an odd league is in neither half.
        and game.rank > (league_size + 1) / 2
    ]
    if not games:
        return None
    game = max(games, key=lambda game: game.rank)
    return story(
        "perfect-lineup",
        [
            line(f"Week {game.week}. You set the perfect lineup."),
            line("Every single choice was right."),
            line(
                f"It was the {ordinal_word(game.rank)}-best score "
                f"in {article(league_size)} {number_word(league_size)}-team league."
            ),
            line("You won."),
        ],
        facts=[
            ("Score", score_text(game.points, game.opponent_points)),
            ("League rank", league_rank(season, game)),
        ],
    )


def closest_loss(season):
    losses = [game for game in season.my_games if game.is_loss]
    if not losses:
        return None
    game = min(losses, key=margin)
    if margin(game) >= CLOSE_LOSS:
        return None
    beats = [
        figure(points_text(margin(game))),
        line(f"That’s how much you lost week {game.week} by."),
    ]
    facts = [("Score", score_text(game.points, game.opponent_points))]
    swap = winning_swap(game)
    if swap:
        bench_player, starter = swap
        # "the Bears defense" starts the sentence here.
        name = display_name(bench_player)
        bench_name = name[0].upper() + name[1:]
        beats += [
            line(f"{bench_name} had {points_scored(bench_player.points)}."),
            line("On your bench."),
        ]
        facts.append(
            (f"Instead of {display_name(starter)}", points_scored(starter.points))
        )
    return story("closest-loss", beats, facts)


def excuse(season):
    losses = excusable_losses(season)
    if len(losses) < 2:
        return None
    combined = round(sum(margin(game) for game in losses), 2)
    # With too many to list, the closest ones are the best excuses.
    listed = sorted(losses, key=margin)[:MOST_FACTS]
    return story(
        "excuse",
        [
            line(
                f"{number_word(len(losses)).capitalize()} of your losses came by "
                f"a combined {points_scored(combined)}."
            ),
            line(f"You were that close to {dream_record(season, len(losses))}."),
        ],
        facts=[
            (f"Week {game.week}", points_scored(margin(game)))
            for game in sorted(listed, key=lambda game: game.week)
        ],
    )


def truth(season):
    """Answers the excuse, so it only makes sense right after that card."""
    if excuse(season) is None:
        return None
    games = regular_season(season)
    expected = sum(share_outscored(game) for game in games)
    wins = season.my_record["wins"]
    # Well short of the expected wins really is bad luck.
    if round(expected - wins, 2) > 0.5:
        return None
    return story(
        "truth",
        [
            line("But we checked."),
            line(
                "If you played every team every week, "
                f"you’d deserve {expected:.1f} wins."
            ),
            line(f"You got {wins}."),
            line("You weren’t unlucky. You were just loud about it."),
        ],
        facts=[("Record against every team", every_team_record(games))],
    )


def best_week(season):
    if not season.my_games:
        return None
    game = max(season.my_games, key=lambda game: game.points)
    lineup = starters(game.lineup)
    projected = round(sum(player.projected for player in lineup), 2)
    # ESPN's prediction is incomplete when someone who scored has none.
    if any(player.points and not player.projected for player in lineup):
        return None
    if (
        not is_ranked(season, game)
        or game.rank > 1
        or not game.is_win
        or projected >= game.points
    ):
        return None
    return story(
        "best-week",
        [
            line(f"Week {game.week}."),
            figure(points_text(game.points)),
            line(f"ESPN predicted {projected:.1f}."),
            line("For one week, you were the problem."),
        ],
        facts=[
            ("League rank", league_rank(season, game)),
            ("Winning margin", points_scored(margin(game))),
        ],
    )


def margin(game):
    """Points between the two teams, whoever won."""
    return round(abs(game.points - game.opponent_points), 2)


def winning_swap(game):
    """The bench player and starter whose swap gains most, if it wins the game."""
    swaps = [
        (bench_player, starter)
        for bench_player in benched(game.lineup)
        for starter in starters(game.lineup)
        if starter.slot in bench_player.allowed_slots
    ]
    if not swaps:
        return None
    best = max(swaps, key=swap_gain)
    # Gaining exactly the margin would only have tied it.
    return best if swap_gain(best) > margin(game) else None


def swap_gain(swap):
    bench_player, starter = swap
    return round(bench_player.points - starter.points, 2)


def regular_season(season):
    return [game for game in season.my_games if not game.is_playoff]


def excusable_losses(season):
    return [
        game
        for game in regular_season(season)
        if game.is_loss and margin(game) < EXCUSABLE_LOSS
    ]


def dream_record(season, flipped):
    """My real record, with this many losses turned into wins."""
    record = season.my_record
    return record_text(
        record["wins"] + flipped, record["losses"] - flipped, record["ties"]
    )


def share_outscored(game):
    """The share of the league I would have beaten that week."""
    wins, _, ties = against_everyone(game)
    return (wins + ties / 2) / len(game.rival_points)


def every_team_record(games):
    results = [against_everyone(game) for game in games]
    return record_text(*(sum(column) for column in zip(*results, strict=True)))


def against_everyone(game):
    """Wins, losses and ties if I had played every other team that week."""
    wins = sum(points < game.points for points in game.rival_points)
    ties = sum(points == game.points for points in game.rival_points)
    return wins, len(game.rival_points) - wins - ties, ties


def record_text(wins, losses, ties):
    return f"{wins}-{losses}-{ties}" if ties else f"{wins}-{losses}"


def is_ranked(season, game):
    """A rank only means something in a week when every team played."""
    return len(game.rival_points) == len(season.teams) - 1


def article(number):
    """ "an eight-team league" but "a ten-team league"."""
    return "an" if number in (8, 11, 18) else "a"


def league_rank(season, game):
    return f"{ordinal(game.rank)} of {len(season.teams)}"
