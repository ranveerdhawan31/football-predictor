"""Puts the pieces together: results in, season forecast out."""
from dataclasses import dataclass

import pandas as pd

from predictor.features import build_features
from predictor.model import GoalModel
from predictor.season import simulate, summarise

TEAMS = 20
ROUND = 10  # matches in one full round


@dataclass
class Forecast:
    season: str
    played: pd.DataFrame  # scores so far
    strengths: dict       # team -> rating and shots
    goals: dict           # (home, away) -> expected goals for each side
    teams: list           # one summary per team, best first


def current_season(matches):
    """The newest season in which every team has played at least once."""
    return max(season for season, rows in matches.groupby("Season")
               if len(set(rows["HomeTeam"]) | set(rows["AwayTeam"])) == TEAMS)


def make_forecast(matches, played, season):
    """matches: everything known, with stats. played: this season's scores."""
    # In August the next season may have started, but only for some teams. Ignore it until all have played.
    features, strengths = build_features(matches[matches["Season"] <= season])
    goals = GoalModel().fit(features).every_pairing(strengths)
    summary = summarise(*simulate(strengths, played, lambda home, away: goals[home, away]))
    return Forecast(season, played, strengths, goals, sorted(summary, key=lambda t: -t["points"]))


def forecast_history(matches, season):
    """What the model would have said after each round, using only what was known by then."""
    earlier, this = matches[matches["Season"] < season], matches[matches["Season"] == season]
    history = []
    for count in range(ROUND, len(this) + 1, ROUND):
        so_far = this.iloc[:count]
        if len(set(so_far["HomeTeam"]) | set(so_far["AwayTeam"])) < TEAMS:
            continue
        forecast = make_forecast(pd.concat([earlier, so_far]), so_far, season)
        history.append({"played": count, "date": so_far["Date"].iloc[-1],
                        "teams": {t["team"]: t for t in forecast.teams}})
    return history
