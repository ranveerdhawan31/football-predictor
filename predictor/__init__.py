"""Forecasts the Premier League season and keeps score of its own predictions."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WEB = ROOT / "web"
SITE = ROOT / "site"
DATABASE = ROOT / "football.db"
