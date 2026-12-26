"""Step 3: turn past matches into numbers the model can learn from.

Two numbers per team:
  form    how well it did in its last 5 matches (short term)
  rating  how strong it is overall (long term), known as an Elo rating
"""
from collections import defaultdict

START = 1400     # every team begins here
HOME_BONUS = 65  # playing at home is worth about this many rating points
SPEED = 20       # how fast ratings move after a match


def recent_form(goal_diffs):
    """Average goal difference over the last 5 matches. None if fewer than 5."""
    if len(goal_diffs) < 5:
        return None
    return sum(goal_diffs[-5:]) / 5


def expected_result(home_rating, away_rating):
    """How well the home team should do, from 0 (sure loss) to 1 (sure win)."""
    gap = home_rating + HOME_BONUS - away_rating
    return 1 / (1 + 10 ** (-gap / 400))


def build_features(matches):
    """Go through matches in date order, noting form and rating BEFORE each one."""
    history = defaultdict(list)
    ratings = defaultdict(lambda: START)
    rating_gap, form_gap = [], []

    for m in matches.itertuples():
        home, away = m.HomeTeam, m.AwayTeam

        # 1. Write down what we knew before kickoff.
        rating_gap.append((ratings[home] - ratings[away]) / 100)
        home_form, away_form = recent_form(history[home]), recent_form(history[away])
        known = home_form is not None and away_form is not None
        form_gap.append(home_form - away_form if known else None)

        # 2. Then learn from the result. The winner takes points from the loser,
        #    and a surprise moves more points than an expected win.
        actual = {"H": 1, "D": 0.5, "A": 0}[m.FTR]
        change = SPEED * (actual - expected_result(ratings[home], ratings[away]))
        ratings[home] += change
        ratings[away] -= change
        history[home].append(m.FTHG - m.FTAG)
        history[away].append(m.FTAG - m.FTHG)

    return matches.assign(RatingGap=rating_gap, FormGap=form_gap), history, ratings
