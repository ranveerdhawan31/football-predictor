"""All results live in one SQLite database, rebuilt from the CSV files in data/."""
import sqlite3
from contextlib import closing

import pandas as pd

from predictor import DATA, DATABASE

# One row per team per match, then add up. Ties go to goal difference, then goals.
TABLE_SQL = """
WITH sides AS (
    SELECT HomeTeam AS Team, FTHG AS Scored, FTAG AS Conceded FROM played WHERE Season = :season
    UNION ALL
    SELECT AwayTeam, FTAG, FTHG FROM played WHERE Season = :season
)
SELECT Team,
       COUNT(*) AS Played,
       SUM(CASE WHEN Scored > Conceded THEN 3 WHEN Scored = Conceded THEN 1 ELSE 0 END) AS Points,
       SUM(Scored - Conceded) AS GoalDifference,
       SUM(Scored) AS Goals
FROM sides
GROUP BY Team
ORDER BY Points DESC, GoalDifference DESC, Goals DESC, Team
"""


def season_of(day):
    """A season starts in August. "2026-12-26" -> "2627"."""
    year, month = int(day[2:4]), int(day[5:7])
    start = year if month >= 8 else year - 1
    return f"{start:02d}{start + 1:02d}"


def build():
    """Read every season file and save two tables: matches and played."""
    files = sorted(DATA.glob("E0_*.csv"))
    seasons = [pd.read_csv(f).assign(Season=f.stem.replace("E0_", "")) for f in files]
    matches = pd.concat(seasons, ignore_index=True).sort_values("Date", kind="stable")

    # Scores can reach results.csv a day or two before the full match stats arrive.
    # The league table should count them straight away, so "played" holds both.
    scores = pd.read_csv(DATA / "results.csv")
    scores["Season"] = [season_of(day) for day in scores["Date"]]
    columns = ["Season", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]
    played = pd.concat([matches[columns], scores[columns]]).drop_duplicates(["Season", "HomeTeam", "AwayTeam"])

    with closing(sqlite3.connect(DATABASE)) as db:
        matches.to_sql("matches", db, if_exists="replace", index=False)
        played.to_sql("played", db, if_exists="replace", index=False)
    return len(matches)


def load_matches():
    """Every match with full stats, oldest first."""
    with closing(sqlite3.connect(DATABASE)) as db:
        return pd.read_sql("SELECT * FROM matches ORDER BY Date", db)


def load_played(season):
    """Every score of one season, including ones still waiting for stats."""
    with closing(sqlite3.connect(DATABASE)) as db:
        return pd.read_sql("SELECT * FROM played WHERE Season = ? ORDER BY Date", db, params=[season])


def league_table(season):
    with closing(sqlite3.connect(DATABASE)) as db:
        return pd.read_sql(TABLE_SQL, db, params={"season": season})
