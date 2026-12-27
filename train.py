"""Step 4: test the model fairly, then train the final one on every match."""
import sqlite3
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from features import build_features
from model import GoalModel

HERE = Path(__file__).parent
TEST_SEASONS = ["2425", "2526"]  # kept aside. Settings were chosen on 2019/20 to 2023/24.
WARM_UP = 100                    # the first matches teach us little, because every team starts equal


def load_matches():
    db = sqlite3.connect(HERE / "football.db")
    matches = pd.read_sql("SELECT * FROM matches ORDER BY Date", db)
    db.close()
    return matches


def bookmaker_chances(odds):
    """Turn odds into chances, with the bookmaker's cut removed."""
    raw = 1 / odds[["B365H", "B365D", "B365A"]].to_numpy(dtype=float)
    return raw / raw.sum(axis=1, keepdims=True)


def marks(chances, results):
    """How often the favourite won, and the average penalty (log loss, lower is better)."""
    actual = results.map({"H": 0, "D": 1, "A": 2}).to_numpy()
    given = chances[np.arange(len(actual)), actual]  # chance given to what really happened
    return {"right": float((chances.argmax(axis=1) == actual).mean()),
            "penalty": float(-np.log(given).mean())}


def honesty(chances, results):
    """When the model says 60%, does it happen 60% of the time?"""
    happened = np.column_stack([results == r for r in "HDA"]).ravel()
    said = chances.ravel()
    groups = []
    for low in np.arange(0, 1, 0.1):
        inside = (said >= low) & (said < low + 0.1)
        if inside.sum() >= 30:  # too few to judge otherwise
            groups.append({"said": float(said[inside].mean()), "happened": float(happened[inside].mean()),
                           "count": int(inside.sum())})
    return groups


def fair_test(matches):
    """Before each test season, learn only from the seasons that came before it."""
    tests, guesses = [], []
    for season in TEST_SEASONS:
        past = matches[matches["Season"] < season].iloc[WARM_UP:]
        test = matches[matches["Season"] == season]
        guesses.append(GoalModel().fit(past).chances(test))
        tests.append(test)
    test, chances = pd.concat(tests), np.vstack(guesses)
    return {"matches": len(test), "home": float((test["FTR"] == "H").mean()),
            "model": marks(chances, test["FTR"]), "book": marks(bookmaker_chances(test), test["FTR"]),
            "honesty": honesty(chances, test["FTR"])}


def main():
    matches, teams = build_features(load_matches())
    test = fair_test(matches)
    print(f"Tested on {test['matches']} matches the model had never seen:")
    print(f"  Always 'home win'   {test['home']:.1%} right")
    for name, key in [("The model", "model"), ("Bookmakers", "book")]:
        print(f"  {name:<18}  {test[key]['right']:.1%} right, penalty {test[key]['penalty']:.4f}")

    # Testing is finished, so now learn from every match we have.
    model = GoalModel().fit(matches.iloc[WARM_UP:])
    joblib.dump({"model": model, "teams": teams, "test": test, "matches": len(matches),
                 "last_match": matches["Date"].max()}, HERE / "model.joblib")


if __name__ == "__main__":
    main()
