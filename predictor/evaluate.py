"""Two honest tests, both on matches the model had not seen.

1. Single matches: is it as good as the bookmakers?
2. Whole seasons: stop a past season halfway, forecast the rest, compare with what happened.
"""
import numpy as np
import pandas as pd

from predictor.features import build_features
from predictor.model import GoalModel
from predictor.season import simulate, summarise

TEST_SEASONS = ["2425", "2526"]  # kept aside. Settings were chosen on 2019/20 to 2023/24.
HALFWAY = 190                    # a season has 380 matches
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


def final_table(season):
    """Real points and position of every team."""
    home = pd.DataFrame({"team": season["HomeTeam"], "scored": season["FTHG"], "conceded": season["FTAG"]})
    away = pd.DataFrame({"team": season["AwayTeam"], "scored": season["FTAG"], "conceded": season["FTHG"]})
    sides = pd.concat([home, away])
    sides["points"] = np.select([sides["scored"] > sides["conceded"], sides["scored"] == sides["conceded"]], [3, 1], 0)
    sides["difference"] = sides["scored"] - sides["conceded"]
    table = sides.groupby("team").agg(points=("points", "sum"), difference=("difference", "sum"),
                                      scored=("scored", "sum"), played=("points", "size"))
    table = table.sort_values(["points", "difference", "scored"], ascending=False)
    return table.assign(position=range(1, len(table) + 1))


def halfway_forecast(matches, season):
    """Forget everything after the halfway point, then forecast the final table."""
    whole = matches[matches["Season"] == season]
    first_half = whole.iloc[:HALFWAY]
    features, strengths = build_features(pd.concat([matches[matches["Season"] < season], first_half]))
    goals = GoalModel().fit(features).every_pairing(strengths)
    forecast = summarise(*simulate(strengths, first_half, lambda h, a: goals[h, a]))

    real, half = final_table(whole), final_table(first_half)
    return [{**team, "season": season, "real": int(real.points[team["team"]]),
             "realPosition": int(real.position[team["team"]]),
             "halfwayPosition": int(half.position[team["team"]]),
             "samePace": float(half.points[team["team"]] / half.played[team["team"]] * 38)} for team in forecast]


def season_test(matches, first="1819"):
    """Every finished season with at least two earlier seasons to learn from."""
    sizes = matches.groupby("Season").size()
    seasons = [s for s in sizes.index if s >= first and sizes[s] == 380]
    teams = [row for s in seasons for row in halfway_forecast(matches, s)]
    champions = [t for t in teams if t["realPosition"] == 1]
    favourites = {s: max((t for t in teams if t["season"] == s), key=lambda t: t["title"])["team"] for s in seasons}
    return {
        "seasons": len(seasons), "teams": len(teams),
        "miss": float(np.mean([abs(t["points"] - t["real"]) for t in teams])),
        "samePaceMiss": float(np.mean([abs(t["samePace"] - t["real"]) for t in teams])),
        "insideRange": float(np.mean([t["low"] <= t["real"] <= t["high"] for t in teams])),
        "champions": sum(favourites[t["season"]] == t["team"] for t in champions),
        "leadersWhoWon": sum(t["halfwayPosition"] == 1 for t in champions),
        "each": [{"season": t["season"], "team": t["team"], "forecast": round(t["points"], 1), "real": t["real"]}
                 for t in teams],
    }
