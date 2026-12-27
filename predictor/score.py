"""Marks the public predictions once the matches are over."""
import math

import pandas as pd

from predictor import DATA
from predictor.record import MATCH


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
        done.append({"kickoff": m.Kickoff, "home": m.HomeTeam, "away": m.AwayTeam,
                     "score": [m.FTHG, m.FTAG], "result": result,
                     "model": list(model.values()), "bookmakers": list(book.values()),
                     "modelRight": favourite(model) == result, "bookmakersRight": favourite(book) == result,
                     "modelPenalty": penalty(model[result]), "bookmakersPenalty": penalty(book[result])})
    return done


def scoreboard():
    done = finished_matches(pd.read_csv(DATA / "predictions.csv"), pd.read_csv(DATA / "results.csv"))
    board = {"matches": done, "played": len(done)}
    for who in ["model", "bookmakers"]:
        board[who] = {"right": sum(m[f"{who}Right"] for m in done),
                      "penalty": sum(m[f"{who}Penalty"] for m in done) / len(done) if done else None}
    return board
