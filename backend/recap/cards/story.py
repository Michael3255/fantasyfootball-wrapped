"""The shape of a story card, and wording that several cards share."""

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
