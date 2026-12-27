"""Plays the rest of the season many times to see how often each team ends up where.

Every pair of teams meets twice, once at each ground. So the matches still to play are
simply all the pairs we haven't seen yet, and the simulation needs no fixture list.
"""
from itertools import permutations

import numpy as np

RUNS = 10_000


class Table:
    """Points, goal difference and goals: one row per run, one column per team."""

    def __init__(self, teams, runs=1):
        self.teams = sorted(teams)
        self.column = {team: i for i, team in enumerate(self.teams)}
        shape = (runs, len(self.teams))
        self.points, self.difference, self.goals = (np.zeros(shape, dtype=np.int32) for _ in range(3))

    def add(self, home, away, home_goals, away_goals):
        """Add one match. The goals can be single numbers, or one number per run."""
        h, a = self.column[home], self.column[away]
        self.points[:, h] += np.where(home_goals > away_goals, 3, home_goals == away_goals)
        self.points[:, a] += np.where(away_goals > home_goals, 3, home_goals == away_goals)
        self.difference[:, h] += home_goals - away_goals
        self.difference[:, a] += away_goals - home_goals
        self.goals[:, h] += home_goals
        self.goals[:, a] += away_goals

    def add_played(self, matches):
        for m in matches.itertuples():
            self.add(m.HomeTeam, m.AwayTeam, np.int32(m.FTHG), np.int32(m.FTAG))
        return self

    def places(self, seed=0):
        """1 is first. Points, then goal difference, then goals, then a coin toss."""
        coin = np.random.default_rng(seed).random(self.points.shape)
        score = self.points * 1e6 + (self.difference + 500) * 1e3 + self.goals + coin * 0.5
        order = np.argsort(-score, axis=1)
        places = np.empty_like(order)
        np.put_along_axis(places, order, np.arange(1, len(self.teams) + 1)[None, :], axis=1)
        return places


def remaining_matches(teams, played):
    done = set(zip(played["HomeTeam"], played["AwayTeam"]))
    return [pair for pair in permutations(sorted(teams), 2) if pair not in done]


def simulate(teams, played, goals, runs=RUNS, seed=1):
    """Finish the season `runs` times. goals[home, away] is the average goals for each side."""
    rng = np.random.default_rng(seed)
    table = Table(teams, runs).add_played(played)
    for home, away in remaining_matches(teams, played):
        home_average, away_average = goals[home, away]
        table.add(home, away, rng.poisson(home_average, runs), rng.poisson(away_average, runs))
    return table


def summarise(table):
    """One row per team with the numbers people care about."""
    places, count = table.places(), len(table.teams)
    return [{
        "team": team,
        "points": float(table.points[:, i].mean()),
        "low": int(np.quantile(table.points[:, i], 0.1)),
        "high": int(np.quantile(table.points[:, i], 0.9)),
        "title": float((places[:, i] == 1).mean()),
        "topFour": float((places[:, i] <= 4).mean()),
        "relegated": float((places[:, i] > count - 3).mean()),
        "places": [float((places[:, i] == p).mean()) for p in range(1, count + 1)],
    } for i, team in enumerate(table.teams)]
