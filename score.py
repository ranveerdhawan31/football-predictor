"""Step 6: the scorekeeper. Who predicts best: you, your model or the bookmakers?

Results go in data/results.csv. Run this file to see the score.
"""
import csv
import math
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent


def result_letter(home_goals, away_goals):
    """2-0 -> H (home win), 1-1 -> D (draw), 0-3 -> A (away win)."""
    if home_goals > away_goals:
        return "H"
    if home_goals < away_goals:
        return "A"
    return "D"


def favourite(chances):
    """The outcome with the biggest chance. {"H": 0.55, "D": 0.24, "A": 0.21} -> "H"."""
    return max(chances, key=chances.get)


def penalty(chance):
    """Log loss: small if you gave the real result a big chance, large if you didn't."""
    return -math.log(chance)


def scoreboard():
    """Compare every saved prediction with the real result."""
    db = sqlite3.connect(HERE / "football.db")
    db.row_factory = sqlite3.Row
    saved = {(r["Kickoff"], r["HomeTeam"], r["AwayTeam"]): r for r in db.execute("SELECT * FROM predictions")}
    has_picks = db.execute("SELECT 1 FROM sqlite_master WHERE name = 'picks'").fetchone()
    picks = {(r["Kickoff"], r["HomeTeam"], r["AwayTeam"]): r["Pick"] for r in db.execute("SELECT * FROM picks")} if has_picks else {}
    db.close()

    finished = []
    with open(HERE / "data" / "results.csv") as file:
        for r in csv.DictReader(file):
            match = (r["Kickoff"], r["HomeTeam"], r["AwayTeam"])
            p = saved.get(match)
            # Only count predictions that were saved before kickoff.
            if p is None or p["PredictedAt"][:19] >= r["Kickoff"][:19]:
                continue
            actual = result_letter(int(r["FTHG"]), int(r["FTAG"]))
            model = {"H": p["H"], "D": p["D"], "A": p["A"]}
            book = {"H": p["BookH"], "D": p["BookD"], "A": p["BookA"]}
            finished.append({
                "Kickoff": r["Kickoff"], "HomeTeam": r["HomeTeam"], "AwayTeam": r["AwayTeam"],
                "Score": f"{r['FTHG']}-{r['FTAG']}", "Result": actual, "PredictedAt": p["PredictedAt"],
                "YouRight": picks[match] == actual if match in picks else None,
                "ModelRight": favourite(model) == actual, "BookRight": favourite(book) == actual,
                "ModelPenalty": penalty(model[actual]), "BookPenalty": penalty(book[actual]),
            })

    yours = [m["YouRight"] for m in finished if m["YouRight"] is not None]
    n = len(finished)
    return {
        "matches": finished,
        "you": {"right": sum(yours), "played": len(yours)},
        "model": {"right": sum(m["ModelRight"] for m in finished), "played": n,
                  "penalty": sum(m["ModelPenalty"] for m in finished) / n if n else None},
        "book": {"right": sum(m["BookRight"] for m in finished), "played": n,
                 "penalty": sum(m["BookPenalty"] for m in finished) / n if n else None},
    }


if __name__ == "__main__":
    s = scoreboard()
    for m in s["matches"]:
        model = "right" if m["ModelRight"] else "wrong"
        book = "right" if m["BookRight"] else "wrong"
        print(f"{m['HomeTeam']:>12} {m['Score']} {m['AwayTeam']:<12} model {model}, bookmakers {book}")
    for name, key in [("You", "you"), ("Your model", "model"), ("Bookmakers", "book")]:
        x = s[key]
        extra = f", average penalty {x['penalty']:.2f}" if x.get("penalty") is not None else ""
        print(f"{name}: {x['right']} of {x['played']} right{extra}")
