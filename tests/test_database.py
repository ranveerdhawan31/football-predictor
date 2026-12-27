import pandas as pd
import pytest

from predictor import database
from predictor.season import Table


@pytest.fixture
def small_database(tmp_path, monkeypatch):
    stats = {"FTR": "H", "HS": 9, "AS": 8, "HST": 4, "AST": 3, "B365H": 2, "B365D": 3, "B365A": 4}
    rows = [("2026-08-20", "A", "B", 2, 0), ("2026-08-21", "C", "A", 1, 1)]
    season = pd.DataFrame([dict(zip(["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"], r)) | stats for r in rows])
    season.to_csv(tmp_path / "E0_2627.csv", index=False)
    pd.DataFrame([
        ["2026-08-20", "A", "B", 2, 0],   # already in the season file
        ["2026-08-28", "B", "C", 0, 3],   # score known, stats still to come
        ["2026-05-20", "C", "B", 5, 5],   # last season
    ], columns=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]).to_csv(tmp_path / "results.csv", index=False)
    monkeypatch.setattr(database, "DATA", tmp_path)
    monkeypatch.setattr(database, "DATABASE", tmp_path / "test.db")
    database.build()


def test_new_scores_count_once_and_only_this_season(small_database):
    assert len(database.load_matches()) == 2
    assert len(database.load_played("2627")) == 3


def test_league_table(small_database):
    table = database.league_table("2627")
    assert table["Team"].tolist() == ["C", "A", "B"]  # C and A have 4 points, C has the better goal difference
    assert table["Points"].tolist() == [4, 4, 0]
    assert table["GoalDifference"].tolist() == [3, 2, -5]


def test_sql_and_simulator_agree_on_the_table(small_database):
    """The league table is worked out in SQL for the page, and in numpy for the simulation."""
    sql = database.league_table("2627").set_index("Team")
    table = Table(["A", "B", "C"]).add_played(database.load_played("2627"))
    assert table.points[0].tolist() == sql.loc[table.teams, "Points"].tolist()
    assert table.difference[0].tolist() == sql.loc[table.teams, "GoalDifference"].tolist()
