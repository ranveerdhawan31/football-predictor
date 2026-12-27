"""Builds the public page: copies web/ and writes everything it shows into data.json."""
import json
import shutil
from collections import Counter

import pandas as pd

from predictor import DATA, SITE, WEB
from predictor.evaluate import match_test, season_test
from predictor.record import match_ids
from predictor.score import scoreboard
from predictor.season import RUNS, remaining_matches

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
    hardness = {t: -points for t, points in forecast.schedule.items()}
    to_play = Counter(team for match in left for team in match)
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
            "scheduleRank": rank(hardness, name), "left": to_play[name],
            "history": [{"date": h["date"], **{k: round(h["teams"][name][k], 4) for k in SHOWN}} for h in history],
            "last": last_matches(forecast.played, name),
        })
    return pages


def next_matches():
    """Predictions still waiting for a result, at the newest known kickoff time."""
    record, fixtures = pd.read_csv(DATA / "predictions.csv"), pd.read_csv(DATA / "fixtures.csv")
    done = set(match_ids(pd.read_csv(DATA / "results.csv"), "Date"))
    moved = dict(zip(match_ids(fixtures, "Kickoff"), fixtures["Kickoff"]))
    waiting = [{"kickoff": moved.get(match, m.Kickoff), "home": m.HomeTeam, "away": m.AwayTeam}
               for match, m in zip(match_ids(record, "Kickoff"), record.itertuples()) if match not in done]
    # A match with no result days after kickoff was postponed. It returns when it has a new date.
    oldest = (pd.Timestamp.now("UTC") - pd.Timedelta(days=4)).isoformat()
    return sorted((m for m in waiting if m["kickoff"] > oldest), key=lambda m: m["kickoff"])


def opta():
    """Opta's published forecast, typed in by hand from the article it links to."""
    rows = pd.read_csv(DATA / "opta.csv")
    return {**OPTA, "teams": {r.Team: {"points": r.Points, "title": None if pd.isna(r.Title) else r.Title}
                              for r in rows.itertuples()}}


def page_data(matches, forecast, table, history):
    left = remaining_matches(forecast.strengths, forecast.played)
    return {
        "season": f"20{forecast.season[:2]}/{forecast.season[2:]}", "runs": RUNS,
        "played": len(forecast.played), "lastMatch": forecast.played["Date"].max(), "learnedFrom": len(matches),
        "teams": team_pages(forecast, table, history, left),
        "left": [[home, away, *(round(g, 4) for g in forecast.goals[home, away])] for home, away in left],
        "next": next_matches(), "live": scoreboard(), "opta": opta(),
        "matchTest": match_test(matches), "seasonTest": season_test(matches),
    }


def build(data):
    shutil.copytree(WEB, SITE, dirs_exist_ok=True)
    (SITE / "data.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
