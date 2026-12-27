"""Step 5: write down predictions for the next matches.

The record is data/predictions.csv. Each match is predicted once, before kickoff,
and that line is never changed. Git keeps the time of every change, so anyone can check.
"""
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

from model import INPUTS, likely_score, outcome_chances, score_grid
from train import bookmaker_chances

HERE = Path(__file__).parent
RECORD = HERE / "data" / "predictions.csv"
VERSION = "v2 goals"
MATCH = ["Kickoff", "HomeTeam", "AwayTeam"]


def predict(model, teams, home, away):
    """Everything the model thinks about one match."""
    gaps = {"RatingGap": (teams[home]["rating"] - teams[away]["rating"]) / 100,
            "ShotGap": teams[home]["shots"] - teams[away]["shots"]}
    home_goals, away_goals = (float(g[0]) for g in model.goals(pd.DataFrame([gaps])[INPUTS]))
    grid = score_grid(home_goals, away_goals)
    h, d, a = (float(x) for x in outcome_chances(grid))
    return {"H": h, "D": d, "A": a, "HomeGoals": home_goals, "AwayGoals": away_goals, "Score": likely_score(grid)}


def new_predictions(fixtures, record, model, teams, now):
    """Predict matches that haven't started and aren't in the record yet."""
    done = set(record[MATCH].itertuples(index=False, name=None))
    rows = []
    for i, book in zip(fixtures.index, bookmaker_chances(fixtures)):
        match = tuple(fixtures.loc[i, MATCH])
        started = datetime.fromisoformat(match[0].replace("Z", "+00:00")) <= now
        if match in done or started or match[1] not in teams or match[2] not in teams:
            continue
        p = predict(model, teams, match[1], match[2])
        rows.append({**dict(zip(MATCH, match)), "H": round(p["H"], 4), "D": round(p["D"], 4), "A": round(p["A"], 4),
                     **{f"Book{r}": round(float(x), 4) for r, x in zip("HDA", book)},
                     "PredictedAt": now.isoformat(timespec="seconds"), "Model": VERSION, "Score": p["Score"]})
    return pd.DataFrame(rows, columns=record.columns)


def main():
    saved = joblib.load(HERE / "model.joblib")
    record = pd.read_csv(RECORD)
    new = new_predictions(pd.read_csv(HERE / "data" / "fixtures.csv"), record, saved["model"], saved["teams"],
                          datetime.now(timezone.utc))
    if len(new):
        pd.concat([record, new]).sort_values(MATCH).to_csv(RECORD, index=False)
    print(f"{len(new)} new predictions, {len(record) + len(new)} in the record.")


if __name__ == "__main__":
    main()
