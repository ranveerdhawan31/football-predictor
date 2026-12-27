"""Marks the public predictions once the matches are over."""
import math

import pandas as pd

from predictor import DATA
from predictor.record import match_ids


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
    scores = {match: row for match, row in zip(match_ids(results, "Date"), results.itertuples())}
    done = []
    for match, p in zip(match_ids(record, "Kickoff"), record.itertuples()):
        real = scores.get(match)
        if real is None:
            continue
        # Too late if it was made after kickoff, or if the match was brought forward to an earlier day.
        if p.PredictedAt[:19] >= p.Kickoff[:19] or p.PredictedAt[:10] > real.Date:
            continue
        result = result_letter(real.FTHG, real.FTAG)
        model = {"H": p.H, "D": p.D, "A": p.A}
        book = {"H": p.BookH, "D": p.BookD, "A": p.BookA}
        done.append({"date": real.Date, "home": p.HomeTeam, "away": p.AwayTeam, "score": [real.FTHG, real.FTAG],
                     "version": p.Model.split()[0], "model": model[result], "bookmakers": book[result],
                     "modelRight": favourite(model) == result, "bookmakersRight": favourite(book) == result})
    return done


def scoreboard():
    """Marks for each version of the model, because a new version starts from zero."""
    done = finished_matches(pd.read_csv(DATA / "predictions.csv"), pd.read_csv(DATA / "results.csv"))
    board = {}
    for m in done:
        total = board.setdefault(m["version"], {"played": 0, "model": {"right": 0, "penalty": 0},
                                                "bookmakers": {"right": 0, "penalty": 0}})
        total["played"] += 1
        for who in ["model", "bookmakers"]:
            total[who]["right"] += m[f"{who}Right"]
            total[who]["penalty"] += penalty(m[who])
    for total in board.values():
        for who in ["model", "bookmakers"]:
            total[who]["penalty"] /= total["played"]
    return {"matches": done, "versions": board}
