"""Step 7: put everything the web page needs into one file, site/data.json.

The page is only files, with no server, so GitHub can host it for free.
"""
import json
import shutil
from pathlib import Path

import joblib
import pandas as pd

from predict import predict
from score import MATCH, scoreboard

HERE = Path(__file__).parent


def site_data():
    saved = joblib.load(HERE / "model.joblib")
    model, teams = saved["model"], saved["teams"]
    record = pd.read_csv(HERE / "data" / "predictions.csv").sort_values(MATCH)
    # Every possible match, so visitors can try any two teams.
    pairs = {home: {away: [round(p["HomeGoals"], 3), round(p["AwayGoals"], 3)]
                    for away in teams if away != home and (p := predict(model, teams, home, away))} for home in teams}
    return {
        "lastMatch": saved["last_match"], "trainedOn": saved["matches"], "test": saved["test"],
        "teams": sorted(({"name": t, **n} for t, n in teams.items()), key=lambda t: -t["rating"]),
        "pairs": pairs, "predictions": json.loads(record.to_json(orient="records")), "live": scoreboard(),
    }


def main():
    site = HERE / "site"
    site.mkdir(exist_ok=True)
    shutil.copy(HERE / "web" / "index.html", site / "index.html")
    (site / "data.json").write_text(json.dumps(site_data()))
    print("Built the web page in site/")


if __name__ == "__main__":
    main()
