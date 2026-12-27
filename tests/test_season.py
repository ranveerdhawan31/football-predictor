import numpy as np
import pandas as pd
import pytest

from predictor.season import positions, remaining_matches, simulate, summarise

TEAMS = ["A", "B", "C", "D"]


def scores(*rows):
    return pd.DataFrame(rows, columns=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])


def test_every_pair_meets_home_and_away():
    left = remaining_matches(TEAMS, scores(("A", "B", 1, 0)))
    assert len(left) == 4 * 3 - 1
    assert ("A", "B") not in left and ("B", "A") in left


def test_a_finished_season_has_only_one_ending():
    """With nothing left to play, the forecast must be the real table."""
    rows = [(h, a, 2 if h < a else 0, 1) for h in TEAMS for a in TEAMS if h != a]  # A beats all, then B, then C
    teams, points, place = simulate(TEAMS, scores(*rows), None, runs=50)
    assert (points == [18, 12, 6, 0]).all()
    assert (place == [1, 2, 3, 4]).all()


def test_equal_teams_get_equal_chances():
    teams, points, place = simulate(TEAMS, scores(), lambda h, a: (1.4, 1.4), runs=20_000)
    title = [t["title"] for t in summarise(teams, points, place)]
    assert title == pytest.approx([0.25] * 4, abs=0.015)


def test_exactly_one_champion_and_three_relegated_every_time():
    teams, points, place = simulate(TEAMS, scores(), lambda h, a: (1.4, 1.1), runs=500)
    summary = summarise(teams, points, place)
    assert sum(t["title"] for t in summary) == pytest.approx(1)
    assert sum(t["relegated"] for t in summary) == pytest.approx(3)
    assert (np.sort(place, axis=1) == [1, 2, 3, 4]).all()


def test_ties_go_to_goal_difference_then_goals():
    points, difference, goals = np.array([[10, 10, 10]]), np.array([[3, 5, 5]]), np.array([[30, 12, 15]])
    place = positions(points, difference, goals, np.random.default_rng(0))
    assert place.tolist() == [[3, 2, 1]]


def test_negative_goal_difference_still_beats_fewer_points():
    place = positions(np.array([[11, 10]]), np.array([[-60, 60]]), np.array([[5, 90]]), np.random.default_rng(0))
    assert place.tolist() == [[1, 2]]
