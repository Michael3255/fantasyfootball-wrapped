"""Who played, who sat, and the best lineup a team could have used."""

from dataclasses import dataclass

BENCH = 20
INJURED_RESERVE = 21
KICKER = 5
DEFENSE = 16


@dataclass(frozen=True)
class Player:
    id: int
    name: str
    position: int
    slot: int
    allowed_slots: tuple[int, ...]
    points: float
    projected: float

    @property
    def is_starter(self):
        return self.slot not in (BENCH, INJURED_RESERVE)

    @property
    def is_benched(self):
        return self.slot == BENCH


def read_lineup(side):
    """Turn one team's side of an ESPN matchup into players."""
    return [
        read_player(entry) for entry in side["rosterForCurrentScoringPeriod"]["entries"]
    ]


def read_player(entry):
    pool_entry = entry["playerPoolEntry"]
    player = pool_entry["player"]
    return Player(
        id=player["id"],
        name=player["fullName"],
        position=player["defaultPositionId"],
        slot=entry["lineupSlotId"],
        allowed_slots=tuple(player["eligibleSlots"]),
        points=pool_entry["appliedStatTotal"],
        # ESPN marks its own projections with source 1 and real stats with 0.
        projected=sum(
            stat.get("appliedTotal", 0)
            for stat in player["stats"]
            if stat["statSourceId"] == 1
        ),
    )


def starters(lineup):
    return [player for player in lineup if player.is_starter]


def benched(lineup):
    return [player for player in lineup if player.is_benched]


def total(players):
    """Rounded, because adding decimals such as 0.1 leaves tiny errors behind."""
    return round(sum(player.points for player in players), 2)


def best_possible_total(lineup, slots):
    """The most points any legal lineup from this roster would have scored.

    Each player is tried in every open slot they are allowed in. `best` maps a set
    of filled slots (as the bits of a number) to the most points found for it.
    """
    best = {0: 0.0}
    for player in lineup:
        if player.slot == INJURED_RESERVE:
            continue
        updated = dict(best)
        for filled, points in best.items():
            for position, slot in enumerate(slots):
                bit = 1 << position
                if filled & bit or slot not in player.allowed_slots:
                    continue
                candidate = points + player.points
                if candidate > updated.get(filled | bit, float("-inf")):
                    updated[filled | bit] = candidate
        best = updated
    return round(max(best.values()), 2)
