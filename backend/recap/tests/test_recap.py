import json
import os

import pytest

from recap.tests.invented_season import invented_season


@pytest.fixture
def data_folder(settings, tmp_path):
    settings.DATA_FOLDER = tmp_path
    return tmp_path


def save(folder, season, name="espn-2026.json"):
    path = folder / name
    path.write_text(json.dumps(season), encoding="utf-8")
    return path


def get_cards(client):
    response = client.get("/api/recap/")
    assert response.status_code == 200
    return {card["id"]: card for card in response.json()["cards"]}


def texts(card):
    return [beat["text"] for beat in card["beats"]]


def test_sends_the_cards_in_order(client, data_folder):
    save(data_folder, invented_season())

    recap = client.get("/api/recap/").json()

    assert recap["season"] == 2026
    assert [card["id"] for card in recap["cards"]] == [
        "behavior",
        "best-offense",
        "player-card",
    ]


def test_behavior_counts_pickups_and_trades(client, data_folder):
    season = invented_season()
    moves = season["league"]["teams"][0]["transactionCounter"]
    moves.update(acquisitions=1, trades=2)
    save(data_folder, season)

    assert texts(get_cards(client)["behavior"])[:2] == ["1 pickup.", "2 trades."]


def test_behavior_spells_out_zero(client, data_folder):
    save(data_folder, invented_season())

    assert "Zero trades." in texts(get_cards(client)["behavior"])


def test_best_offense_shows_the_numbers(client, data_folder):
    save(data_folder, invented_season())

    card = get_cards(client)["best-offense"]

    assert "You got the third seed." in texts(card)
    assert card["facts"] == [
        {"label": "Points", "value": "1,500.50"},
        {"label": "Scoring rank", "value": "1st of 3"},
        {"label": "Record", "value": "10-4"},
    ]


@pytest.mark.parametrize("change", [{"playoffSeed": 1}, {"points": 1400}])
def test_best_offense_is_left_out_when_it_is_not_true(client, data_folder, change):
    season = invented_season()
    team = season["league"]["teams"][0]
    if "points" in change:
        team["record"]["overall"]["pointsFor"] = change["points"]
    else:
        team.update(change)
    save(data_folder, season)

    assert "best-offense" not in get_cards(client)


def test_uses_the_latest_season_and_notices_a_new_download(client, data_folder):
    save(data_folder, invented_season(), "espn-2025.json")
    season = invented_season()
    path = save(data_folder, season)
    get_cards(client)

    season["league"]["teams"][0]["transactionCounter"]["acquisitions"] = 99
    save(data_folder, season)
    os.utime(path, ns=(1, 1))

    assert "99 pickups." in texts(get_cards(client)["behavior"])


@pytest.mark.parametrize("content", [None, "", "{", "null", "{}"])
def test_says_what_to_do_when_the_season_is_not_ready(client, data_folder, content):
    if content is not None:
        (data_folder / "espn-2026.json").write_text(content)

    response = client.get("/api/recap/")

    assert response.status_code == 404
    assert "download_season" in response.json()["detail"]
