"""The API, for running the project on your own computer.

Start it with:  bash start.sh      Then open http://127.0.0.1:8000
See every address it answers at http://127.0.0.1:8000/docs
"""
from pathlib import Path

import joblib
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from predict import predict
from score import scoreboard

HERE = Path(__file__).parent
saved = joblib.load(HERE / "model.joblib")
model, teams = saved["model"], saved["teams"]
app = FastAPI(title="Football predictor")


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(HERE / "site" / "index.html")


@app.get("/data.json", include_in_schema=False)
def page_data():
    return FileResponse(HERE / "site" / "data.json")


@app.get("/teams")
def team_list():
    return [{"name": name, **numbers} for name, numbers in teams.items()]


@app.get("/predict")
def predict_match(home: str, away: str):
    if home not in teams or away not in teams or home == away:
        raise HTTPException(400, "Choose two different Premier League teams")
    return predict(model, teams, home, away)


@app.get("/score")
def score():
    return scoreboard()
