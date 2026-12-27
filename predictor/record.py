"""The public record. Predictions go in before kickoff and are never edited afterwards.

data/predictions.csv  one line per match, written once
data/forecasts.csv    the season forecast, one block each time new scores come in
Git keeps the time of every change, so anyone can check.
"""
from datetime import datetime, timezone

import pandas as pd

from predictor import DATA
from predictor.evaluate import bookmaker_chances
from predictor.model import likely_score, outcome_chances, score_grid

PREDICTIONS = DATA / "predictions.csv"
FORECASTS = DATA / "forecasts.csv"
FORECAST_COLUMNS = ["SavedAt", "Played", "Team", "Points", "Title", "TopFour", "Relegated"]
VERSION = "v2 goals"
MATCH = ["Kickoff", "HomeTeam", "AwayTeam"]


def new_predictions(fixtures, record, goals, now):
    """Predict matches that haven't started and aren't in the record yet."""
    done = set(record[MATCH].itertuples(index=False, name=None))
    rows = []
    for fixture, book in zip(fixtures.itertuples(), bookmaker_chances(fixtures)):
        match = (fixture.Kickoff, fixture.HomeTeam, fixture.AwayTeam)
        started = datetime.fromisoformat(fixture.Kickoff.replace("Z", "+00:00")) <= now
        if started or match in done or match[1:] not in goals:
            continue
        grid = score_grid(*goals[match[1:]])
        rows.append([*match, *(round(float(c), 4) for c in outcome_chances(grid)), *(round(float(c), 4) for c in book),
                     now.isoformat(timespec="seconds"), VERSION, likely_score(grid)])
    return pd.DataFrame(rows, columns=record.columns)


def save_predictions(goals):
    record = pd.read_csv(PREDICTIONS)
    new = new_predictions(pd.read_csv(DATA / "fixtures.csv"), record, goals, datetime.now(timezone.utc))
    if len(new):
        pd.concat([record, new]).sort_values(MATCH).to_csv(PREDICTIONS, index=False)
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
