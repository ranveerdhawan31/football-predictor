"""Puts the pieces together: results in, season forecast out."""
from dataclasses import dataclass

import pandas as pd

from predictor.features import build_features
from predictor.model import GoalModel, outcome_chances, score_grid
from predictor.season import remaining_matches, simulate, summarise

TEAMS = 20
ROUND = 10  # matches in one full round


@dataclass
class Forecast:
    season: str
    played: pd.DataFrame  # scores so far
    strengths: dict       # team -> rating and shots
    goals: dict           # (home, away) -> expected goals for each side
    schedule: dict        # team -> points per match an average team would take from its matches left
    teams: list           # one summary per team, best first


def current_season(matches):
    """The newest season in which every team has played at least once."""
    return max(season for season, rows in matches.groupby("Season")
               if len(set(rows["HomeTeam"]) | set(rows["AwayTeam"])) == TEAMS)


def schedules(model, strengths, left):
    """How hard is each team's schedule? Give it to an average team and count the points.

    Comparing opponents' ratings alone would be unfair: home matches are easier, and the best
    team never has to play itself.
    """
    average = {key: sum(s[key] for s in strengths.values()) / len(strengths) for key in ["rating", "shots"]}
    goals = model.every_pairing({**strengths, "average": average})
    points = {team: [] for team in strengths}
    for home, away in left:
        win, draw, _ = outcome_chances(score_grid(*goals["average", away]))
        points[home].append(3 * win + draw)
        _, draw, win = outcome_chances(score_grid(*goals[home, "average"]))
        points[away].append(3 * win + draw)
    return {team: float(sum(p) / len(p)) if p else 0.0 for team, p in points.items()}


def make_forecast(matches, played, season):
    """matches: everything known, with stats. played: this season's scores."""
    # In August the next season may have started, but only for some teams. Ignore it until all have played.
    features, strengths = build_features(matches[matches["Season"] <= season])
    model = GoalModel().fit(features)
    goals = model.every_pairing(strengths)
    summary = summarise(simulate(strengths, played, goals))
    schedule = schedules(model, strengths, remaining_matches(strengths, played))
    return Forecast(season, played, strengths, goals, schedule, sorted(summary, key=lambda t: -t["points"]))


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
