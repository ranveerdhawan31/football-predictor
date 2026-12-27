"""Get the newest results, fixtures and odds from football-data.co.uk.

GitHub runs this every day (see .github/workflows/daily.yml), so nobody has to.
"""
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

DATA = Path(__file__).parent / "data"
SITE = "https://www.football-data.co.uk"
WHO = {"User-Agent": "football-predictor (github.com/ranveerdhawan31/football-predictor)"}
COLUMNS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HS", "AS", "HST", "AST", "B365H", "B365D", "B365A"]
ODDS = ["B365H", "B365D", "B365A"]
MATCH = ["Kickoff", "HomeTeam", "AwayTeam"]


def season_code(today):
    """A season starts in August. December 2026 -> "2627"."""
    start = today.year if today.month >= 8 else today.year - 1
    return f"{start % 100:02d}{(start + 1) % 100:02d}"


def kickoff_utc(day, time):
    """The site gives UK time. "26/12/2026", "15:00" -> "2026-12-26T15:00:00Z"."""
    uk = datetime.strptime(f"{day} {time}", "%d/%m/%Y %H:%M").replace(tzinfo=ZoneInfo("Europe/London"))
    return uk.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean_season(raw):
    """Keep finished matches and the columns we use."""
    done = raw.dropna(subset=COLUMNS)[COLUMNS].copy()
    done["Date"] = pd.to_datetime(done["Date"], dayfirst=True, format="mixed").dt.strftime("%Y-%m-%d")
    whole = ["FTHG", "FTAG", "HS", "AS", "HST", "AST"]
    done[whole] = done[whole].astype(int)
    return done


def clean_fixtures(raw):
    """Premier League matches that have odds."""
    e0 = raw[raw["Div"] == "E0"].dropna(subset=["Date", "Time", *ODDS])
    kickoff = [kickoff_utc(d, t) for d, t in zip(e0["Date"], e0["Time"])]
    return e0.assign(Kickoff=kickoff)[MATCH + ODDS]


def new_results(record, results, season):
    """Find the final score of every match we predicted that is still missing one."""
    known = set(results[MATCH].itertuples(index=False, name=None))
    scores = {(m.HomeTeam, m.AwayTeam, m.Date): (m.FTHG, m.FTAG) for m in season.itertuples()}
    rows = []
    for match in record[MATCH].itertuples(index=False, name=None):
        score = scores.get((match[1], match[2], match[0][:10]))
        if match not in known and score:
            rows.append([*match, *score])
    return pd.DataFrame(rows, columns=results.columns)


def download(address):
    return pd.read_csv(f"{SITE}/{address}", storage_options=WHO, encoding_errors="replace")


def main():
    code = season_code(date.today())
    file = DATA / f"E0_{code}.csv"
    season = clean_season(download(f"mmz4281/{code}/E0.csv"))
    before = len(pd.read_csv(file)) if file.exists() else 0
    if len(season) < before:
        raise SystemExit(f"The new file has {len(season)} matches but we already have {before}. Keeping ours.")
    if len(season):
        season.to_csv(file, index=False)

    clean_fixtures(download("fixtures.csv")).to_csv(DATA / "fixtures.csv", index=False)

    results = pd.read_csv(DATA / "results.csv")
    new = new_results(pd.read_csv(DATA / "predictions.csv"), results, season)
    if len(new):
        pd.concat([results, new]).sort_values(MATCH).to_csv(DATA / "results.csv", index=False)
    print(f"{len(season) - before} new matches, {len(new)} new results for our predictions.")


if __name__ == "__main__":
    main()
