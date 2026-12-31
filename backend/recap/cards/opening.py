from recap.cards.story import count, figure, line, ordinal, ordinal_word, story


def behavior(season):
    moves = season.my_team["transactionCounter"]
    return story(
        "behavior",
        [
            figure(count(moves["acquisitions"], "pickup") + "."),
            figure(count(moves["trades"], "trade") + "."),
            line("One season."),
            line("Let’s talk about your behavior."),
        ],
    )


def best_offense(season):
    seed = season.my_team["playoffSeed"]
    record = season.my_record
    if seed == 1 or max(season.rival_points) >= record["pointsFor"]:
        return None
    result = f"{record['wins']}-{record['losses']}"
    if record["ties"]:
        result += f"-{record['ties']}"
    return story(
        "best-offense",
        [
            line("You scored more points than anyone in the league."),
            line(f"You got the {ordinal_word(seed)} seed."),
            line("Beautiful work."),
        ],
        facts=[
            ("Points", f"{record['pointsFor']:,.2f}"),
            ("Scoring rank", f"{ordinal(1)} of {len(season.teams)}"),
            ("Record", result),
        ],
    )
