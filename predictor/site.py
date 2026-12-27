"""Builds the public page: copies web/ and writes everything it shows into data.json."""
import json
import shutil

import pandas as pd

from predictor import DATA, SITE, WEB
from predictor.evaluate import match_test, season_test
from predictor.season import RUNS, remaining_matches
from predictor.score import scoreboard

SHOWN = ["points", "low", "high", "title", "topFour", "relegated"]
OPTA = {"date": "2026-12-25",
        "source": "https://www.si.com/soccer/supercomputer-predicts-final-premier-league-standings-christmas-day-2026"}


def rank(values, team):
    """1 for the biggest number."""
    return 1 + sum(v > values[team] for v in values.values())


def last_matches(played, team, count=5):
    mine = played[(played["HomeTeam"] == team) | (played["AwayTeam"] == team)].tail(count)
    return [{"home": m.HomeTeam, "away": m.AwayTeam, "score": [int(m.FTHG), int(m.FTAG)], "date": m.Date}
            for m in mine.itertuples()]


def team_pages(forecast, table, history, left):
    """Everything about each team, best forecast first."""
    ratings = {t: s["rating"] for t, s in forecast.strengths.items()}
    shots = {t: s["shots"] for t, s in forecast.strengths.items()}
    opponents = {t: [a if h == t else h for h, a in left if t in (h, a)] for t in ratings}
    difficulty = {t: sum(ratings[o] for o in names) / len(names) if names else 0 for t, names in opponents.items()}
    rows = table.set_index("Team")

    pages = []
    for t in forecast.teams:
        name, row = t["team"], rows.loc[t["team"]]
        pages.append({
            "name": name,
            "played": int(row.Played), "now": int(row.Points),
            "difference": int(row.GoalDifference), "goals": int(row.Goals),
            **{k: round(t[k], 4) for k in SHOWN}, "places": [round(p, 4) for p in t["places"]],
            "ratingRank": rank(ratings, name), "shotsRank": rank(shots, name),
            "difficultyRank": rank(difficulty, name), "left": len(opponents[name]),
            "history": [{"date": h["date"], **{k: round(h["teams"][name][k], 4) for k in SHOWN}} for h in history],
            "last": last_matches(forecast.played, name),
        })
    return pages


def next_matches(finished):
    """Predictions still waiting for a result."""
    record = pd.read_csv(DATA / "predictions.csv")
    done = {(m["home"], m["away"], m["kickoff"]) for m in finished}
    return [{"kickoff": m.Kickoff, "home": m.HomeTeam, "away": m.AwayTeam,
             "model": [m.H, m.D, m.A], "bookmakers": [m.BookH, m.BookD, m.BookA]}
            for m in record.itertuples() if (m.HomeTeam, m.AwayTeam, m.Kickoff) not in done]


def opta():
    """Opta's published forecast, typed in by hand from the article it links to."""
    rows = pd.read_csv(DATA / "opta.csv")
    return {**OPTA, "teams": {r.Team: {"points": r.Points, "title": None if pd.isna(r.Title) else r.Title}
                              for r in rows.itertuples()}}


def page_data(matches, forecast, table, history):
    left = remaining_matches(forecast.strengths, forecast.played)
    live = scoreboard()
    return {
        "season": f"20{forecast.season[:2]}/{forecast.season[2:]}", "runs": RUNS,
        "played": len(forecast.played), "lastMatch": forecast.played["Date"].max(), "learnedFrom": len(matches),
        "teams": team_pages(forecast, table, history, left),
        "left": [[home, away, *(round(g, 4) for g in forecast.goals[home, away])] for home, away in left],
        "next": next_matches(live["matches"]), "live": live, "opta": opta(),
        "matchTest": match_test(matches), "seasonTest": season_test(matches),
    }


def build(data):
    shutil.copytree(WEB, SITE, dirs_exist_ok=True)
    (SITE / "data.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
