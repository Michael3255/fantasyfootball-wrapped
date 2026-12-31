"""The shape of a story card, and wording that several cards share."""

from recap.lineups import DEFENSE

ORDINAL_WORDS = [
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
    "eleventh",
    "twelfth",
]
NUMBER_WORDS = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
]


def story(card_id, beats, facts=()):
    """Beats appear one after another. Facts are the numbers behind the joke."""
    return {
        "id": card_id,
        "kind": "story",
        "beats": beats,
        "facts": [{"label": label, "value": value} for label, value in facts],
    }


def line(text):
    return {"style": "line", "text": text}


def figure(text):
    """A number or short phrase big enough to fill the screen."""
    return {"style": "figure", "text": text}


def count(number, noun):
    """count(1, "trade") is "1 trade" and count(0, "trade") is "Zero trades"."""
    amount = "Zero" if number == 0 else str(number)
    return f"{amount} {noun}" if number == 1 else f"{amount} {noun}s"


def ordinal_word(number):
    if 1 <= number <= len(ORDINAL_WORDS):
        return ORDINAL_WORDS[number - 1]
    return ordinal(number)


def ordinal(number):
    if number % 100 in (11, 12, 13):
        return f"{number}th"
    return f"{number}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th') }"


def number_word(number):
    """Whole numbers up to twelve in words, anything else in digits."""
    if number in range(len(NUMBER_WORDS)):
        return NUMBER_WORDS[int(number)]
    return points_text(number)


def points_text(points):
    """As few decimals as needed: 10, 7.5 or 0.25."""
    return f"{points:.2f}".rstrip("0").rstrip(".")


def points_scored(points):
    """With the word, so one point isn't "1 points"."""
    amount = points_text(points)
    return f"{amount} point" if amount == "1" else f"{amount} points"


def score_text(points, other_points):
    return f"{points:.2f}–{other_points:.2f}"


def display_name(player):
    """ESPN calls a defense "Bears D/ST"."""
    if player.position == DEFENSE:
        return f"the {player.name.removesuffix(' D/ST')} defense"
    return player.name
