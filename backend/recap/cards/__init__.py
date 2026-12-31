"""The recap's cards, in the order they are swiped.

Each function takes the season and returns one card, or None when its joke
wouldn't be true for this season.
"""

from recap.cards import decisions, ending, opening, pain

CARDS = [
    opening.behavior,
    opening.best_offense,
    decisions.draft_steal,
    decisions.pickup_addict,
    decisions.late_night_pickup,
    decisions.one_that_got_away,
    decisions.worst_starter,
    decisions.toxic_relationship,
    pain.perfect_lineup,
    pain.closest_loss,
    pain.excuse,
    pain.truth,
    pain.best_week,
    ending.final,
    ending.player_card,
]


def build_cards(season):
    cards = (build(season) for build in CARDS)
    return [card for card in cards if card is not None]
