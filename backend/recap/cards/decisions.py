"""Cards about what you did: who you drafted, signed, dropped, started and benched."""

from dataclasses import dataclass
from datetime import timedelta

from recap.cards.story import (
    display_name,
    line,
    number_word,
    points_scored,
    points_text,
    score_text,
    story,
)
from recap.lineups import DEFENSE, benched, starters
from recap.season import Game

LATE_ROUND = 8
LATE_NIGHT_ENDS = 6  # The hour, so 5:59 AM still counts.
THANKSGIVING_DINNER = 17  # 5 PM
MISSED_POINTS = 50

POSITION_NOUNS = {
    1: "a quarterback",
    2: "a running back",
    3: "a receiver",
    4: "a tight end",
    5: "a kicker",
    DEFENSE: "a defense",
}
NAME_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


@dataclass(frozen=True)
class Mistake:
    """One week when a player should have been swapped with a teammate."""

    game: Game
    points: float  # What the player scored.
    cost: float  # What the best single swap would have added.

    @property
    def lost_by(self):
        """None unless the swap would have turned a loss into a win."""
        if not self.game.is_loss:
            return None
        margin = round(self.game.opponent_points - self.game.points, 2)
        return margin if self.cost > margin else None


def draft_steal(season):
    ranking = sorted(
        season.my_points_by_player.items(), key=lambda item: item[1], reverse=True
    )
    if not ranking:
        return None
    best_id, best_points = ranking[0]
    round_id = my_draft_round(season, best_id)
    if round_id is None or round_id < LATE_ROUND:
        return None
    players = players_by_id(season)
    facts = [("Points for you", f"{best_points:.2f}")]
    if len(ranking) > 1:
        runner_up_id, points = ranking[1]
        name = display_name(players[runner_up_id])
        facts.append((f"Next best: {name}", f"{points:.2f}"))
    return story(
        "draft-steal",
        [
            line(
                f"In round {round_id}, with everyone half asleep, "
                f"you took {display_name(players[best_id])}."
            ),
            line("They became your best player."),
            line("We will never hear the end of this."),
        ],
        facts,
    )


def pickup_addict(season):
    mine = season.my_team["transactionCounter"]["acquisitions"]
    next_most = max(
        (
            team["transactionCounter"]["acquisitions"]
            for team in season.teams
            if team is not season.my_team
        ),
        default=0,
    )
    unused = [
        move
        for move in finished_pickups(season)
        if move.player_id not in season.my_starter_ids
    ]
    if mine <= next_most or len(unused) < 2:
        return None
    amount = number_word(len(unused)).capitalize()
    return story(
        "pickup-addict",
        [
            line("You made the most pickups in the league."),
            line(f"{amount} of them never played a single game for you."),
            line("They just wanted to feel included."),
        ],
        facts=[("Your pickups", str(mine)), ("Next most", str(next_most))],
    )


def late_night_pickup(season):
    pickups = finished_pickups(season)
    late = [
        move for move in pickups if move.is_instant and move.time.hour < LATE_NIGHT_ENDS
    ]
    if not late:
        return None
    best = max(late, key=lambda move: points_since(season, move))
    points = points_since(season, best)
    if points <= 0:
        return None
    if points == max(points_since(season, move) for move in pickups):
        ending = "They were your best pickup of the year."
    else:
        ending = f"They scored {points_scored(points)} for you. Worth it."
    player = players_by_id(season)[best.player_id]
    noun = POSITION_NOUNS.get(player.position, "a player")
    return story(
        "late-night",
        [
            line(f"{day_text(best.time)}. {clock_text(best.time)}."),
            line("Normal people were asleep."),
            line(f"You were signing {noun}."),
            line(ending),
        ],
        facts=[(display_name(player), points_scored(points))],
    )


def one_that_got_away(season):
    drops = [
        (drop, starts_elsewhere(season, drop))
        for drop in season.my_moves
        if drop.kind == "DROP"
    ]
    if not drops:
        return None
    # After a tie, the later drop is the one that really let them go.
    drop, starts = max(drops, key=lambda item: (sum(item[1]), item[0].time))
    points = round(sum(starts), 1)
    if points < MISSED_POINTS:
        return None
    name = display_name(players_by_id(season)[drop.player_id])
    return story(
        "got-away",
        [
            line(how_i_had_them(season, drop, name)),
            line("Then you let them go."),
            line(f"They scored {points_text(points)} points for other people."),
            line("They look happy."),
        ],
        facts=[("Starts for other teams", str(len(starts)))],
    )


def worst_starter(season):
    starts = [
        (player, game) for game in season.my_games for player in starters(game.lineup)
    ]
    if not starts:
        return None
    player, game = min(starts, key=lambda start: start[0].points)
    points = round(player.points, 2)
    if points >= 0:
        return None
    when = "the playoffs" if is_title_run(season, game) else f"week {game.week}"
    facts = [("Week", str(game.week))]
    if game.opponent_points is not None:
        result = "Won" if game.is_win else "Lost" if game.is_loss else "Tied"
        facts.append((result, score_text(game.points, game.opponent_points)))
    return story(
        "worst-starter",
        [
            line(how_they_got_here(season, player, game)),
            line(f"In {when}, they scored negative {number_word(-points)}."),
        ],
        facts,
    )


def toxic_relationship(season):
    sat, started = lineup_mistakes(season)
    both = sat.keys() & started.keys()
    if not both:
        return None

    def regret(player_id):
        cost = sum(item.cost for item in sat[player_id] + started[player_id])
        lost_a_game = any(item.lost_by for item in sat[player_id])
        return lost_a_game, round(cost, 2), player_id

    player_id = max(both, key=regret)
    mistakes = sat[player_id] + started[player_id]
    name = last_name(players_by_id(season)[player_id])
    return story(
        "toxic",
        [
            *map(line, toxic_history(name, sat[player_id], started[player_id])),
            line("Have you two tried talking?"),
        ],
        facts=[
            ("Times you got it wrong", str(len(mistakes))),
            ("Points it cost you", points_text(sum(item.cost for item in mistakes))),
        ],
    )


def lineup_mistakes(season):
    """Two dictionaries from player ID to mistakes: wrongly benched, wrongly started."""
    sat, started = {}, {}
    for game in season.my_games:
        # Every swap that would have helped: (who sat, who started, points gained).
        swaps = [
            (sitter, starter, round(sitter.points - starter.points, 2))
            for sitter in benched(game.lineup)
            for starter in starters(game.lineup)
            if starter.slot in sitter.allowed_slots and sitter.points > starter.points
        ]
        # Smallest gain first, so each player is left with their biggest.
        swaps.sort(key=lambda swap: swap[2])
        best_for_sitter = {sitter: gain for sitter, _, gain in swaps}
        best_for_starter = {starter: gain for _, starter, gain in swaps}
        for mistakes, best in ((sat, best_for_sitter), (started, best_for_starter)):
            for player, gain in best.items():
                mistakes.setdefault(player.id, []).append(
                    Mistake(game, player.points, gain)
                )
    return sat, started


def toxic_history(name, sat, started):
    """The weeks worth telling, oldest first."""
    worst_sit = max(sat, key=lambda item: item.cost)
    worst_start = max(started, key=lambda item: item.cost)
    shown = [worst_sit, worst_start]
    other_losses = [item for item in sat if item.lost_by and item is not worst_sit]
    if other_losses:
        # The closest loss hurts the most.
        shown.append(min(other_losses, key=lambda item: item.lost_by))
    shown.sort(key=lambda item: item.game.week)

    lines = []
    was_benched = False
    for item in shown:
        points = points_text(item.points)
        if item.points < 0:
            points = f"negative {number_word(-item.points)}"
        if item is worst_start:
            text = f"you started {name}. They scored {points}."
        else:
            again = " again" if was_benched else ""
            was_benched = True
            if item.lost_by:
                who = "them" if lines else name
                text = (
                    f"you benched {who}{again} and lost by "
                    f"{points_text(item.lost_by)}. They had {points} on your bench."
                )
            else:
                text = f"you benched {name}{again}. They scored {points}."
        lines.append(f"Week {item.game.week}: {text}")
    return lines


def finished_pickups(season):
    return [
        move
        for move in season.my_moves
        if move.kind == "ADD" and move.week in season.lineups
    ]


def points_since(season, move):
    """What a pickup scored in my starting lineup after I signed them."""
    return round(
        sum(
            player.points
            for game in season.my_games
            if game.week >= move.week
            for player in starters(game.lineup)
            if player.id == move.player_id
        ),
        2,
    )


def starts_elsewhere(season, drop):
    """Points from each start another team gave a player after I dropped them."""
    return [
        player.points
        for week, lineups in season.lineups.items()
        if week >= drop.week
        for team_id, lineup in lineups.items()
        if team_id != season.my_team["id"]
        for player in starters(lineup)
        if player.id == drop.player_id
    ]


def how_i_had_them(season, drop, name):
    pickups = [
        move
        for move in season.my_moves
        if move.kind == "ADD"
        and move.player_id == drop.player_id
        and move.time < drop.time
    ]
    if pickups:
        return f"You had {name} for {duration_text(drop.time - pickups[-1].time)}."
    if my_draft_round(season, drop.player_id) is not None:
        return f"You drafted {name}."
    # They came in a trade or were kept from last year.
    return f"You had {name}."


def how_they_got_here(season, player, game):
    name = display_name(player)
    pickups = [
        move
        for move in season.my_moves
        if move.kind == "ADD" and move.player_id == player.id and move.week <= game.week
    ]
    # A waiver claim's time says nothing about when the person was at it.
    if not pickups or not pickups[-1].is_instant:
        return f"You started {name}."
    time = pickups[-1].time
    if is_thanksgiving(time) and time.hour >= THANKSGIVING_DINNER:
        return (
            f"On Thanksgiving night, at {clock_text(time)}, "
            f"you left your family to sign {name}."
        )
    return f"On {day_text(time)}, at {clock_text(time)}, you signed {name}."


def my_draft_round(season, player_id):
    """None when I didn't draft them. Keeping last year's player isn't drafting."""
    return next(
        (
            pick["roundId"]
            for pick in season.league["draftDetail"].get("picks", [])
            if pick["teamId"] == season.my_team["id"]
            and pick["playerId"] == player_id
            and not pick.get("keeper")
        ),
        None,
    )


def is_title_run(season, game):
    """Teams that miss the playoffs still play in those weeks, for nothing."""
    if not game.is_playoff:
        return False
    my_id = season.my_team["id"]
    return any(
        matchup.get("playoffTierType", "WINNERS_BRACKET") == "WINNERS_BRACKET"
        for week in season.weeks
        if week["week"] == game.week
        for matchup in week["matchups"]
        if my_id in (matchup.get(side, {}).get("teamId") for side in ("home", "away"))
    )


def players_by_id(season):
    return {
        player.id: player
        for lineups in season.lineups.values()
        for lineup in lineups.values()
        for player in lineup
    }


def last_name(player):
    if player.position == DEFENSE:
        return display_name(player)
    words = player.name.split()
    while len(words) > 2 and words[-1].rstrip(".").lower() in NAME_SUFFIXES:
        words.pop()
    # Everything after the first name, because some last names are two words.
    return " ".join(words[1:] or words)


def is_thanksgiving(time):
    """The fourth Thursday of November."""
    return time.month == 11 and time.weekday() == 3 and 22 <= time.day <= 28


# strftime can only drop the zero from "07" in a way that fails on Windows.
def day_text(time):
    return f"{time:%A, %B} {time.day}"


def clock_text(time):
    return f"{time.hour % 12 or 12}:{time:%M %p}"


def duration_text(length):
    if length < timedelta(days=1):
        return "less than a day"
    if length < timedelta(days=5):
        return "a day" if length.days == 1 else f"{number_word(length.days)} days"
    if length <= timedelta(days=10):
        return "about a week"
    if length <= timedelta(days=17):
        return "about two weeks"
    return f"{number_word(max(3, round(length.days / 7)))} weeks"
