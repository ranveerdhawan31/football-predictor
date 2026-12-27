"""The match model. It predicts how many goals each team will score.

Two Poisson regressions, one for home goals and one for away goals. Poisson is the
usual maths for counting things that happen now and then, like goals. From the two
averages we get the chance of every score, and adding those up gives win, draw, loss.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor

INPUTS = ["RatingGap", "ShotGap"]
WARM_UP = 100  # the first matches teach us little, because every team starts equal
MOST_GOALS = 10


class GoalModel:
    def fit(self, matches):
        matches = matches.iloc[WARM_UP:]
        self.home = PoissonRegressor(alpha=1e-4).fit(matches[INPUTS], matches["FTHG"])
        self.away = PoissonRegressor(alpha=1e-4).fit(matches[INPUTS], matches["FTAG"])
        return self

    def goals(self, matches):
        """Average goals to expect for the home and away team, one row per match."""
        return np.column_stack([self.home.predict(matches[INPUTS]), self.away.predict(matches[INPUTS])])

    def chances(self, matches):
        """One row per match: chance of a home win, draw, away win."""
        return np.array([outcome_chances(score_grid(h, a)) for h, a in self.goals(matches)])

    def every_pairing(self, strengths):
        """Expected goals for every possible match between these teams."""
        pairs = [(h, a) for h in strengths for a in strengths if h != a]
        gaps = pd.DataFrame([{
            "RatingGap": (strengths[h]["rating"] - strengths[a]["rating"]) / 100,
            "ShotGap": strengths[h]["shots"] - strengths[a]["shots"],
        } for h, a in pairs])
        return {pair: (float(h), float(a)) for pair, (h, a) in zip(pairs, self.goals(gaps))}


def score_grid(home_average, away_average):
    """Chance of every score. grid[2, 1] is the chance of 2-1."""
    goals = np.arange(MOST_GOALS + 1)
    factorial = np.cumprod(np.maximum(goals, 1).astype(float))
    home = np.exp(-home_average) * home_average ** goals / factorial
    away = np.exp(-away_average) * away_average ** goals / factorial
    grid = np.outer(home, away)
    return grid / grid.sum()


def outcome_chances(grid):
    """Add up the scores that are home wins, draws and away wins."""
    return np.tril(grid, -1).sum(), np.trace(grid), np.triu(grid, 1).sum()


def likely_score(grid):
    home, away = np.unravel_index(grid.argmax(), grid.shape)
    return f"{home}-{away}"
