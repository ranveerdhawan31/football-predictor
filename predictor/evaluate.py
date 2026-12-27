"""Two tests. In both, the model only learns from matches played before the ones it predicts.

1. Single matches: is it as good as the bookmakers?
2. Whole seasons: stop a past season halfway, forecast the rest, compare with what happened.

The settings in features.py were chosen on five of the seasons in the second test, so its
result is also given for the seasons that had no part in that choice.
"""
import numpy as np
import pandas as pd

from predictor.features import build_features
from predictor.model import GoalModel
from predictor.season import Table, simulate, summarise

SETTINGS_SEASONS = ["1920", "2021", "2122", "2223", "2324"]
TEST_SEASONS = ["2425", "2526"]
MATCHES = 380  # in one season
HALFWAY = MATCHES // 2
RESULTS = ["H", "D", "A"]


def bookmaker_chances(odds):
    """Turn odds into chances, with the bookmaker's cut removed."""
    raw = 1 / odds[["B365H", "B365D", "B365A"]].to_numpy(dtype=float)
    return raw / raw.sum(axis=1, keepdims=True)


def marks(chances, results):
    """How often the favourite won, and the average penalty (log loss, lower is better)."""
    actual = results.map({r: i for i, r in enumerate(RESULTS)}).to_numpy()
    given = chances[np.arange(len(actual)), actual]  # chance given to what really happened
    return {"right": float((chances.argmax(axis=1) == actual).mean()),
            "penalty": float(-np.log(given).mean())}


def honesty(chances, results):
    """When the model says 60%, does it happen 60% of the time?"""
    said = chances.ravel()
    happened = np.column_stack([results == r for r in RESULTS]).ravel()
    groups = []
    for low in np.arange(0, 1, 0.1):
        inside = (said >= low) & (said < low + 0.1)
        if inside.sum() >= 30:  # with fewer, luck decides
            groups.append({"said": float(said[inside].mean()), "happened": float(happened[inside].mean()),
                           "count": int(inside.sum())})
    return groups


def match_test(matches):
    """Before each test season, learn only from the seasons that came before it."""
    features, _ = build_features(matches)
    tests = [features[features["Season"] == s] for s in TEST_SEASONS]
    chances = np.vstack([GoalModel().fit(features[features["Season"] < s]).chances(t)
                         for s, t in zip(TEST_SEASONS, tests)])
    test = pd.concat(tests)
    return {"matches": len(test), "alwaysHome": float((test["FTR"] == "H").mean()),
            "model": marks(chances, test["FTR"]),
            "bookmakers": marks(bookmaker_chances(test), test["FTR"]),
            "honesty": honesty(chances, test["FTR"])}


def halfway_forecast(matches, season):
    """Forget everything after the halfway point, then forecast the final table."""
    whole = matches[matches["Season"] == season]
    half = whole.iloc[:HALFWAY]
    features, strengths = build_features(pd.concat([matches[matches["Season"] < season], half]))
    goals = GoalModel().fit(features).every_pairing(strengths)
    forecast = summarise(simulate(strengths, half, goals))

    final, halfway = Table(strengths).add_played(whole), Table(strengths).add_played(half)
    final_places, halfway_places = final.places()[0], halfway.places()[0]
    games = pd.concat([half["HomeTeam"], half["AwayTeam"]]).value_counts()
    return [{**team, "season": season,
             "real": int(final.points[0, i]), "realPlace": int(final_places[i]),
             "halfwayPlace": int(halfway_places[i]),
             "samePace": float(halfway.points[0, i] / games[team["team"]] * 38)}
            for i, team in enumerate(forecast)]


def average_miss(teams, guess):
    return float(np.mean([abs(t[guess] - t["real"]) for t in teams]))


def season_test(matches, first="1819"):
    """Every finished season with at least two earlier seasons to learn from."""
    sizes = matches.groupby("Season").size()
    seasons = [s for s in sizes.index if s >= first and sizes[s] == MATCHES]
    teams = [row for s in seasons for row in halfway_forecast(matches, s)]
    unseen = [t for t in teams if t["season"] not in SETTINGS_SEASONS]
    champions = [t for t in teams if t["realPlace"] == 1]
    favourites = {s: max((t for t in teams if t["season"] == s), key=lambda t: t["title"])["team"] for s in seasons}
    return {
        "seasons": len(seasons), "teams": len(teams),
        "miss": average_miss(teams, "points"), "samePaceMiss": average_miss(teams, "samePace"),
        "unseenSeasons": len({t["season"] for t in unseen}),
        "unseenMiss": average_miss(unseen, "points"), "unseenSamePaceMiss": average_miss(unseen, "samePace"),
        "insideRange": float(np.mean([t["low"] <= t["real"] <= t["high"] for t in teams])),
        "champions": sum(favourites[t["season"]] == t["team"] for t in champions),
        "leadersWhoWon": sum(t["halfwayPlace"] == 1 for t in champions),
        "each": [{"season": t["season"], "team": t["team"], "forecast": round(t["points"], 1), "real": t["real"]}
                 for t in teams],
    }
