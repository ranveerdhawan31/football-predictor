import numpy as np
import pandas as pd
import pytest

from predictor.season import Table, remaining_matches, simulate, summarise

TEAMS = ["A", "B", "C", "D"]


def scores(*rows):
    return pd.DataFrame(rows, columns=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])


def every_match(home_average, away_average):
    return {pair: (home_average, away_average) for pair in remaining_matches(TEAMS, scores())}


def test_every_pair_meets_home_and_away():
    left = remaining_matches(TEAMS, scores(("A", "B", 1, 0)))
    assert len(left) == 4 * 3 - 1
    assert ("A", "B") not in left and ("B", "A") in left


def test_a_finished_season_has_only_one_ending():
    """With nothing left to play, the forecast must be the real table."""
    rows = [(h, a, 2 if h < a else 0, 1) for h in TEAMS for a in TEAMS if h != a]  # A beats all, then B, then C
    table = simulate(TEAMS, scores(*rows), {}, runs=50)
    assert (table.points == [18, 12, 6, 0]).all()
    assert (table.places() == [1, 2, 3, 4]).all()


def test_equal_teams_get_equal_chances():
    summary = summarise(simulate(TEAMS, scores(), every_match(1.4, 1.4), runs=20_000))
    assert [t["title"] for t in summary] == pytest.approx([0.25] * 4, abs=0.015)


def test_one_champion_and_three_relegated_every_time():
    table = simulate(TEAMS, scores(), every_match(1.4, 1.1), runs=500)
    summary = summarise(table)
    assert sum(t["title"] for t in summary) == pytest.approx(1)
    assert sum(t["relegated"] for t in summary) == pytest.approx(3)
    assert (np.sort(table.places(), axis=1) == [1, 2, 3, 4]).all()


@pytest.mark.parametrize("points, difference, goals, expected", [
    ([10, 10, 10], [3, 5, 5], [30, 12, 15], [3, 2, 1]),   # goal difference, then goals
    ([11, 10, 9], [-60, 60, 0], [5, 90, 0], [1, 2, 3]),   # one more point beats any goal difference
])
def test_tie_breaks(points, difference, goals, expected):
    table = Table(["A", "B", "C"])
    table.points[:], table.difference[:], table.goals[:] = points, difference, goals
    assert table.places().tolist() == [expected]
