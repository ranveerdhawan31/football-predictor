"""Step 6: the scorekeeper. Is the model better than the bookmakers on real matches?"""
import math
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
MATCH = ["Kickoff", "HomeTeam", "AwayTeam"]


def result_letter(home_goals, away_goals):
    """2-0 -> H (home win), 1-1 -> D (draw), 0-3 -> A (away win)."""
    return "H" if home_goals > away_goals else "A" if home_goals < away_goals else "D"


def favourite(chances):
    """The outcome with the biggest chance. {"H": 0.55, "D": 0.24, "A": 0.21} -> "H"."""
    return max(chances, key=chances.get)


def penalty(chance):
    """Log loss: small if you gave the real result a big chance, large if you didn't."""
    return -math.log(chance)


def finished_matches(record, results):
    """Mark every prediction that was made before kickoff and now has a result."""
    done = []
    for m in record.merge(results, on=MATCH).itertuples():
        if m.PredictedAt[:19] >= m.Kickoff[:19]:
            continue  # too late to count
        result = result_letter(m.FTHG, m.FTAG)
        model = {"H": m.H, "D": m.D, "A": m.A}
        book = {"H": m.BookH, "D": m.BookD, "A": m.BookA}
        done.append({"Kickoff": m.Kickoff, "HomeTeam": m.HomeTeam, "AwayTeam": m.AwayTeam,
                     "Final": f"{m.FTHG}-{m.FTAG}", "Result": result,
                     "ModelRight": favourite(model) == result, "BookRight": favourite(book) == result,
                     "ModelPenalty": penalty(model[result]), "BookPenalty": penalty(book[result])})
    return done


def scoreboard():
    done = finished_matches(pd.read_csv(HERE / "data" / "predictions.csv"), pd.read_csv(HERE / "data" / "results.csv"))
    total = {"played": len(done)}
    for name in ["Model", "Book"]:
        total[name.lower()] = {"right": sum(m[f"{name}Right"] for m in done),
                               "penalty": sum(m[f"{name}Penalty"] for m in done) / len(done) if done else None}
    return {"matches": done, "total": total}


if __name__ == "__main__":
    s = scoreboard()
    for m in s["matches"]:
        words = ["right" if m[k] else "wrong" for k in ("ModelRight", "BookRight")]
        print(f"{m['HomeTeam']:>14} {m['Final']} {m['AwayTeam']:<14} model {words[0]}, bookmakers {words[1]}")
    if s["matches"]:
        for name, key in [("Model", "model"), ("Bookmakers", "book")]:
            print(f"{name}: {s['total'][key]['right']} of {s['total']['played']} right, "
                  f"average penalty {s['total'][key]['penalty']:.2f}")
