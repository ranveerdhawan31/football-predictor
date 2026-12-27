"""The same forecast as an API. Start it with: python3 run.py serve

The page itself doesn't need this. It is for anyone who wants the numbers in their own program.
Every address is described at http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from predictor import SITE, database
from predictor.forecast import current_season, make_forecast
from predictor.model import likely_score, outcome_chances, score_grid

app = FastAPI(title="Premier League forecast")
_matches = database.load_matches()
_season = current_season(_matches)
forecast = make_forecast(_matches, database.load_played(_season), _season)


@app.get("/forecast")
def season_forecast():
    """Every team's chances for the season, best first."""
    return forecast.teams


@app.get("/predict")
def predict_match(home: str, away: str):
    """Chances for one match between two teams in this season."""
    if (home, away) not in forecast.goals:
        raise HTTPException(404, f"Choose two different teams from: {', '.join(sorted(forecast.strengths))}")
    grid = score_grid(*forecast.goals[home, away])
    win, draw, loss = (float(c) for c in outcome_chances(grid))
    home_goals, away_goals = forecast.goals[home, away]
    return {"home": home, "away": away, "homeWin": win, "draw": draw, "awayWin": loss,
            "homeGoals": home_goals, "awayGoals": away_goals, "likelyScore": likely_score(grid)}


if SITE.exists():
    app.mount("/", StaticFiles(directory=SITE, html=True))
