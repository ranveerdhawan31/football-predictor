"""Step 5: the API. The web page asks these addresses for data.

Start it with:  python3 -m uvicorn api:app
Then open:      http://127.0.0.1:8000
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import joblib
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from score import scoreboard
from train import predict

HERE = Path(__file__).parent
saved = joblib.load(HERE / "model.joblib")
model, teams = saved["model"], saved["teams"]
app = FastAPI(title="Football predictor")


def database():
    db = sqlite3.connect(HERE / "football.db")
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS picks (
        Kickoff TEXT, HomeTeam TEXT, AwayTeam TEXT, Pick TEXT, PickedAt TEXT,
        PRIMARY KEY (Kickoff, HomeTeam, AwayTeam))""")
    return db


def started(kickoff):
    return datetime.fromisoformat(kickoff.replace("Z", "+00:00")) <= datetime.now(timezone.utc)


@app.get("/")
def page():
    return FileResponse(HERE / "web" / "index.html")


@app.get("/teams")
def team_list():
    return [{"name": name, **numbers} for name, numbers in teams.items()]


@app.get("/predict")
def predict_match(home: str, away: str):
    if home not in teams or away not in teams or home == away:
        raise HTTPException(400, "Choose two different Premier League teams")
    return predict(model, teams, home, away)


@app.get("/matches")
def upcoming():
    db = database()
    rows = db.execute("""
        SELECT p.*, k.Pick
        FROM predictions p
        LEFT JOIN picks k USING (Kickoff, HomeTeam, AwayTeam)
        ORDER BY p.Kickoff, p.HomeTeam
    """).fetchall()
    db.close()
    return [{**dict(r), "Started": started(r["Kickoff"])} for r in rows]


@app.get("/score")
def score():
    return scoreboard()


class Pick(BaseModel):
    kickoff: str
    home: str
    away: str
    pick: Literal["H", "D", "A"]


@app.post("/pick")
def save_pick(p: Pick):
    db = database()
    try:
        match = (p.kickoff, p.home, p.away)
        if not db.execute("SELECT 1 FROM predictions WHERE Kickoff=? AND HomeTeam=? AND AwayTeam=?", match).fetchone():
            raise HTTPException(404, "No such match")
        if started(p.kickoff):
            raise HTTPException(409, "Too late, this match has kicked off")
        db.execute("INSERT OR REPLACE INTO picks VALUES (?,?,?,?,?)",
                   (*match, p.pick, datetime.now(timezone.utc).isoformat(timespec="seconds")))
        db.commit()
    finally:
        db.close()
    return {"saved": True}
