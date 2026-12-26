"""Step 2: load every season into one database file, football.db.

Run this again whenever the files in data/ change. It rebuilds the table from scratch.
"""
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent

# Read each season's file and remember which season it came from.
# "E0_2526.csv" -> "2526"
seasons = []
for file in sorted((HERE / "data").glob("E0_*.csv")):
    season = pd.read_csv(file)
    season.insert(0, "Season", file.stem.replace("E0_", ""))
    seasons.append(season)

# Stack the seasons on top of each other into one long table.
matches = pd.concat(seasons, ignore_index=True)

# Save it as a table called "matches".
db = sqlite3.connect(HERE / "football.db")
matches.to_sql("matches", db, if_exists="replace", index=False)
db.close()

print(f"Saved {len(matches)} matches from {len(seasons)} seasons to football.db")
