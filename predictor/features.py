"""Turns past matches into two numbers per team that the model can learn from.

Two numbers per team:
  rating  how strong it is, from results (an Elo rating, like in chess)
  shots   how much it out-shoots opponents (shots on target, recent matches count more)
"""
import math

START = 1400      # every team begins here
HOME_BONUS = 65   # playing at home is worth about this many rating points
SPEED = 20        # how fast ratings move after a match
PROMOTED = -125   # new teams start this far below the average
SHOT_SPEED = 0.1  # how fast the shots number moves after a match


def expected_result(home_rating, away_rating):
    """How well the home team should do, from 0 (sure loss) to 1 (sure win)."""
    gap = home_rating + HOME_BONUS - away_rating
    return 1 / (1 + 10 ** (-gap / 400))


def rating_change(home_rating, away_rating, home_goals, away_goals):
    """Points the home team gains and the away team loses."""
    actual = 1 if home_goals > away_goals else 0 if home_goals < away_goals else 0.5
    size = 0.3 + math.log(1 + abs(home_goals - away_goals))  # a 4-0 says more than a 1-0
    return SPEED * size * (actual - expected_result(home_rating, away_rating))


def new_season(ratings, last_teams, teams):
    """Promoted teams start below the average, because most of them struggle."""
    average = sum(ratings[t] for t in last_teams) / len(last_teams)
    for t in teams - last_teams:
        ratings[t] = average + PROMOTED


def build_features(matches):
    """Go through matches in date order, noting both numbers BEFORE each one."""
    ratings, shots = {}, {}
    rating_gap, shot_gap = [], []
    teams = set()

    for _, season in matches.groupby("Season", sort=True):
        last_teams, teams = teams, set(season["HomeTeam"]) | set(season["AwayTeam"])
        if last_teams:
            new_season(ratings, last_teams, teams)
        for t in teams:
            ratings.setdefault(t, START)
            shots.setdefault(t, 0.0)

        for m in season.itertuples():
            home, away = m.HomeTeam, m.AwayTeam

            # 1. Write down what we knew before kickoff.
            rating_gap.append((ratings[home] - ratings[away]) / 100)
            shot_gap.append(shots[home] - shots[away])

            # 2. Then learn from the match.
            change = rating_change(ratings[home], ratings[away], m.FTHG, m.FTAG)
            ratings[home] += change
            ratings[away] -= change
            shots[home] += SHOT_SPEED * (m.HST - m.AST - shots[home])
            shots[away] += SHOT_SPEED * (m.AST - m.HST - shots[away])

    now = {t: {"rating": ratings[t], "shots": shots[t]} for t in sorted(teams)}
    return matches.assign(RatingGap=rating_gap, ShotGap=shot_gap), now
