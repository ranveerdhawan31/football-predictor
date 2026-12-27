"""The public record. Predictions go in before kickoff and are never edited afterwards.

data/predictions.csv  one line per match, written once
data/forecasts.csv    the season forecast, one block each time new scores come in
Git keeps the time of every change, so anyone can check.

Two teams meet once a season at each ground, so season + home + away names a match.
If a match is moved to another day, its first prediction still stands.
"""
from datetime import datetime, timezone

import pandas as pd

from predictor import DATA
from predictor.database import season_of
from predictor.evaluate import bookmaker_chances
from predictor.model import likely_score, outcome_chances, score_grid

PREDICTIONS = DATA / "predictions.csv"
FORECASTS = DATA / "forecasts.csv"
FORECAST_COLUMNS = ["SavedAt", "Played", "Team", "Points", "Title", "TopFour", "Relegated"]
VERSION = "v2 goals"


def match_ids(rows, day):
    """Season, home and away for every row. day is the name of the date column."""
    return [(season_of(d), h, a) for d, h, a in zip(rows[day], rows["HomeTeam"], rows["AwayTeam"])]


def has_started(kickoff, now):
    return datetime.fromisoformat(kickoff.replace("Z", "+00:00")) <= now


def new_predictions(fixtures, record, goals, now):
    """Predict matches that haven't started and aren't in the record yet."""
    done = set(match_ids(record, "Kickoff"))
    rows = []
    for match, kickoff, book in zip(match_ids(fixtures, "Kickoff"), fixtures["Kickoff"], bookmaker_chances(fixtures)):
        teams = match[1:]
        if match in done or has_started(kickoff, now) or teams not in goals:
            continue
        grid = score_grid(*goals[teams])
        chances = [round(float(c), 4) for c in [*outcome_chances(grid), *book]]
        rows.append([kickoff, *teams, *chances, now.isoformat(timespec="seconds"), VERSION, likely_score(grid)])
    return pd.DataFrame(rows, columns=record.columns)


def save_predictions(goals):
    record = pd.read_csv(PREDICTIONS)
    new = new_predictions(pd.read_csv(DATA / "fixtures.csv"), record, goals, datetime.now(timezone.utc))
    if len(new):
        pd.concat([record, new]).sort_values(["Kickoff", "HomeTeam"]).to_csv(PREDICTIONS, index=False)
    return len(new)


def save_forecast(forecast, played):
    """Add today's season forecast, but only if there are new scores since the last one."""
    record = pd.read_csv(FORECASTS) if FORECASTS.exists() else pd.DataFrame(columns=FORECAST_COLUMNS)
    if len(record) and record["Played"].iloc[-1] == played:
        return False
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = [[now, played, t["team"], round(t["points"], 1), t["title"], t["topFour"], t["relegated"]] for t in forecast]
    new = pd.DataFrame(rows, columns=FORECAST_COLUMNS)
    (pd.concat([record, new]) if len(record) else new).to_csv(FORECASTS, index=False)
    return True
