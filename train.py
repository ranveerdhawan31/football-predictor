"""Step 4: train the model, test it fairly, and save predictions for the next matches."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression

from features import build_features, recent_form

HERE = Path(__file__).parent
INPUTS = ["RatingGap", "FormGap"]  # what the model is allowed to see
RECORD = HERE / "data" / "predictions.csv"  # public record of every prediction, kept in Git


def bookmaker_chances(table):
    """Turn odds into chances, with the bookmaker's cut removed."""
    raw = 1 / table[["B365H", "B365D", "B365A"]]
    chances = raw.div(raw.sum(axis=1), axis=0)
    chances.columns = ["H", "D", "A"]
    return chances


def main():
    db = sqlite3.connect(HERE / "football.db")
    matches = pd.read_sql("SELECT * FROM matches ORDER BY Date", db)
    features, history, ratings = build_features(matches)
    features = features.dropna(subset=INPUTS)

    # Learn from old seasons, test on newer ones the model has never seen.
    train = features[features["Season"] < "2425"]
    test = features[features["Season"].isin(["2425", "2526"])]
    model = LogisticRegression().fit(train[INPUTS], train["FTR"])

    actual = test["FTR"]
    print("How often each one picked the right result:")
    print(f"  Always 'home win'   {(actual == 'H').mean():.1%}")
    print(f"  Your model          {(model.predict(test[INPUTS]) == actual).mean():.1%}")
    print(f"  Bookmakers          {(bookmaker_chances(test).idxmax(axis=1) == actual).mean():.1%}")

    # Testing is finished, so now learn from every match we have.
    model.fit(features[INPUTS], features["FTR"])
    current = sorted(matches.loc[matches["Season"] == matches["Season"].max(), "HomeTeam"].unique())
    teams = {t: {"rating": ratings[t], "form": recent_form(history[t])} for t in current}
    joblib.dump({"model": model, "teams": teams}, HERE / "model.joblib")

    # Save predictions, but never touch one after its match has kicked off.
    fixtures = pd.read_csv(HERE / "data" / "fixtures.csv")
    book = bookmaker_chances(fixtures)
    now = datetime.now(timezone.utc)
    db.execute("""CREATE TABLE IF NOT EXISTS predictions (
        Kickoff TEXT, HomeTeam TEXT, AwayTeam TEXT, H REAL, D REAL, A REAL,
        BookH REAL, BookD REAL, BookA REAL, PredictedAt TEXT,
        PRIMARY KEY (Kickoff, HomeTeam, AwayTeam))""")
    # Load the public record first, so a fresh copy of the project keeps its history.
    if RECORD.exists():
        old = pd.read_csv(RECORD).itertuples(index=False, name=None)
        db.executemany("INSERT OR IGNORE INTO predictions VALUES (?,?,?,?,?,?,?,?,?,?)", list(old))
    saved = 0
    for i, f in fixtures.iterrows():
        if datetime.fromisoformat(f["Kickoff"].replace("Z", "+00:00")) <= now:
            continue
        p = predict(model, teams, f["HomeTeam"], f["AwayTeam"])
        db.execute("INSERT OR REPLACE INTO predictions VALUES (?,?,?,?,?,?,?,?,?,?)",
                   (f["Kickoff"], f["HomeTeam"], f["AwayTeam"], p["H"], p["D"], p["A"],
                    *book.loc[i, ["H", "D", "A"]].astype(float), now.isoformat(timespec="seconds")))
        saved += 1
    db.commit()
    pd.read_sql("SELECT * FROM predictions ORDER BY Kickoff, HomeTeam", db).round(4).to_csv(RECORD, index=False)
    db.close()
    print(f"\nSaved {saved} predictions. Now start the app: python3 -m uvicorn api:app")


def predict(model, teams, home, away):
    """Chances of a home win (H), draw (D) and away win (A) for any two teams."""
    row = pd.DataFrame([{
        "RatingGap": (teams[home]["rating"] - teams[away]["rating"]) / 100,
        "FormGap": teams[home]["form"] - teams[away]["form"],
    }])
    return dict(zip(model.classes_, map(float, model.predict_proba(row)[0])))


if __name__ == "__main__":
    main()
