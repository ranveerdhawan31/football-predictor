"""Step 3: the model. It predicts how many goals each team will score.

Two Poisson regressions, one for home goals and one for away goals. Poisson is the
usual maths for counting things that happen now and then, like goals. From the two
averages we get the chance of every score, and adding those up gives win, draw, loss.
"""
import numpy as np
from sklearn.linear_model import PoissonRegressor

INPUTS = ["RatingGap", "ShotGap"]  # what the model is allowed to see
MOST_GOALS = 10


class GoalModel:
    def fit(self, matches):
        self.home = PoissonRegressor(alpha=1e-4).fit(matches[INPUTS], matches["FTHG"])
        self.away = PoissonRegressor(alpha=1e-4).fit(matches[INPUTS], matches["FTAG"])
        return self

    def goals(self, matches):
        """Average goals to expect for the home and away team."""
        return self.home.predict(matches[INPUTS]), self.away.predict(matches[INPUTS])

    def chances(self, matches):
        """One row per match: chance of a home win, draw, away win."""
        return np.array([outcome_chances(score_grid(h, a)) for h, a in zip(*self.goals(matches))])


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
