"""Plays the rest of the season many times to see how often each team ends up where.

Every pair of teams meets twice, once at each ground. So the matches still to play are
simply all the pairs we haven't seen yet, and no fixture list is needed.
"""
from itertools import permutations

import numpy as np

RUNS = 10_000


def remaining_matches(teams, played):
    done = set(zip(played["HomeTeam"], played["AwayTeam"]))
    return [pair for pair in permutations(sorted(teams), 2) if pair not in done]


def simulate(teams, played, expected_goals, runs=RUNS, seed=0):
    """Return the points and finishing position of every team in every run.

    expected_goals(home, away) gives the average goals for each side.
    Both results are arrays with one row per run and one column per team.
    """
    teams = sorted(teams)
    column = {team: i for i, team in enumerate(teams)}
    rng = np.random.default_rng(seed)
    points, difference, goals = (np.zeros((runs, len(teams)), dtype=np.int32) for _ in range(3))

    def add(home, away, home_goals, away_goals):
        h, a = column[home], column[away]
        points[:, h] += np.where(home_goals > away_goals, 3, home_goals == away_goals)
        points[:, a] += np.where(away_goals > home_goals, 3, home_goals == away_goals)
        difference[:, h] += home_goals - away_goals
        difference[:, a] += away_goals - home_goals
        goals[:, h] += home_goals
        goals[:, a] += away_goals

    for m in played.itertuples():
        add(m.HomeTeam, m.AwayTeam, np.full(runs, m.FTHG), np.full(runs, m.FTAG))
    for home, away in remaining_matches(teams, played):
        home_average, away_average = expected_goals(home, away)
        add(home, away, rng.poisson(home_average, runs), rng.poisson(away_average, runs))

    return teams, points, positions(points, difference, goals, rng)


def positions(points, difference, goals, rng):
    """1 is first. Points, then goal difference, then goals, then a coin toss."""
    score = points * 1e6 + (difference + 500) * 1e3 + goals + rng.random(points.shape) * 0.5
    order = np.argsort(-score, axis=1)
    place = np.empty_like(order)
    np.put_along_axis(place, order, np.arange(1, points.shape[1] + 1)[None, :], axis=1)
    return place


def summarise(teams, points, place):
    """One row per team with the numbers people care about."""
    relegated = len(teams) - 3  # the bottom three go down
    return [{
        "team": team,
        "points": float(points[:, i].mean()),
        "low": int(np.quantile(points[:, i], 0.1)),
        "high": int(np.quantile(points[:, i], 0.9)),
        "title": float((place[:, i] == 1).mean()),
        "topFour": float((place[:, i] <= 4).mean()),
        "relegated": float((place[:, i] > relegated).mean()),
        "places": [float((place[:, i] == p).mean()) for p in range(1, len(teams) + 1)],
    } for i, team in enumerate(teams)]
