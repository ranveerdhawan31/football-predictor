"""The one file you run.

  python3 run.py update   get new results, fixtures and odds
  python3 run.py build    rebuild the forecast and the page
  python3 run.py publish  same, and add new predictions to the public record
  python3 run.py serve    open the page and the API on http://127.0.0.1:8000
"""
import argparse
import webbrowser
from threading import Timer

from predictor import database, record, site, update
from predictor.forecast import current_season, forecast_history, make_forecast


def build(publish=False):
    database.build()
    matches = database.load_matches()
    season = current_season(matches)
    forecast = make_forecast(matches, database.load_played(season), season)

    if publish:
        added = record.save_predictions(forecast.goals)
        saved = record.save_forecast(forecast.teams, len(forecast.played))
        print(f"Public record: {added} new match predictions, season forecast {'saved' if saved else 'unchanged'}.")

    data = site.page_data(matches, forecast, database.league_table(season), forecast_history(matches, season))
    site.build(data)

    best = forecast.teams[0]
    test = data["seasonTest"]
    print(f"{best['team']} win the league in {best['title']:.0%} of {data['runs']:,} seasons.")
    print(f"Tested on {test['seasons']} past seasons: {test['miss']:.1f} points off per team, "
          f"against {test['samePaceMiss']:.1f} for assuming the same pace.")
    print("The page is in site/")


def serve():
    import uvicorn  # only needed here, so the other commands start faster
    Timer(3, webbrowser.open, ["http://127.0.0.1:8000"]).start()
    uvicorn.run("predictor.api:app", port=8000)


if __name__ == "__main__":
    commands = {"update": update.main, "build": build, "publish": lambda: build(publish=True), "serve": serve}
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=commands)
    commands[parser.parse_args().command]()
