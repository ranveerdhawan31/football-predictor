"""The public record must stay honest: no late predictions and no changes."""
import math
from datetime import datetime, timezone

import pandas as pd
import pytest

from predictor import record, score, update

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)
COLUMNS = ["Kickoff", "HomeTeam", "AwayTeam", "H", "D", "A", "BookH", "BookD", "BookA", "PredictedAt", "Model", "Score"]


@pytest.fixture
def fixtures():
    return pd.DataFrame([
        ["2026-12-27T11:00:00Z", "A", "B", 2.0, 3.5, 3.6],   # already started
        ["2026-12-27T15:00:00Z", "B", "A", 2.0, 3.5, 3.6],   # already predicted
        ["2026-12-28T15:00:00Z", "A", "B", 2.0, 3.5, 3.6],   # new
    ], columns=["Kickoff", "HomeTeam", "AwayTeam", "B365H", "B365D", "B365A"])


def test_only_new_matches_that_have_not_started_are_predicted(fixtures):
    saved = pd.DataFrame([["2026-12-27T15:00:00Z", "B", "A", .4, .3, .3, .4, .3, .3, "x", "v1", ""]], columns=COLUMNS)
    new = record.new_predictions(fixtures, saved, {("A", "B"): (1.8, 0.9), ("B", "A"): (1.2, 1.4)}, NOW)
    assert list(new["Kickoff"]) == ["2026-12-28T15:00:00Z"]
    assert new[["BookH", "BookD", "BookA"]].iloc[0].sum() == pytest.approx(1, abs=0.001)
    assert new[["H", "D", "A"]].iloc[0].sum() == pytest.approx(1, abs=0.001)


def test_season_forecast_is_saved_once_per_set_of_scores(tmp_path, monkeypatch):
    monkeypatch.setattr(record, "FORECASTS", tmp_path / "forecasts.csv")
    team = [{"team": "A", "points": 80.04, "title": 0.5, "topFour": 1.0, "relegated": 0.0}]
    assert record.save_forecast(team, 160)
    assert not record.save_forecast(team, 160)
    assert record.save_forecast(team, 161)
    assert pd.read_csv(tmp_path / "forecasts.csv")["Played"].tolist() == [160, 161]


def test_late_predictions_do_not_count():
    row = ["2026-12-27T15:00:00Z", "A", "B", .5, .3, .2, .4, .3, .3]
    saved = pd.DataFrame([[*row, "2026-12-27T14:59:59+00:00", "v2", "1-0"]], columns=COLUMNS)
    results = pd.DataFrame([["2026-12-27T15:00:00Z", "A", "B", 2, 1]], columns=["Kickoff", "HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    done = score.finished_matches(saved, results)
    assert done[0]["modelRight"] and done[0]["modelPenalty"] == pytest.approx(-math.log(0.5))
    saved["PredictedAt"] = "2026-12-27T15:00:01+00:00"
    assert score.finished_matches(saved, results) == []


def test_uk_times_become_utc_in_winter_and_summer():
    assert update.kickoff_utc("26/12/2026", "15:00") == "2026-12-26T15:00:00Z"
    assert update.kickoff_utc("22/08/2026", "15:00") == "2026-08-22T14:00:00Z"


def test_season_code_changes_in_august():
    assert update.season_code(datetime(2027, 5, 20)) == "2627"
    assert update.season_code(datetime(2027, 8, 14)) == "2728"


def test_new_results_only_fill_gaps():
    saved = pd.DataFrame([["2026-12-26T15:00:00Z", "A", "B"], ["2026-12-26T17:00:00Z", "C", "D"]], columns=update.MATCH)
    results = pd.DataFrame([["2026-12-26T15:00:00Z", "A", "B", 1, 0]], columns=[*update.MATCH, "FTHG", "FTAG"])
    season = pd.DataFrame([["2026-12-26", "A", "B", 1, 0], ["2026-12-26", "C", "D", 2, 2]],
                          columns=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    new = update.new_results(saved, results, season)
    assert new.values.tolist() == [["2026-12-26T17:00:00Z", "C", "D", 2, 2]]


def test_unfinished_matches_and_other_leagues_are_dropped():
    raw = pd.DataFrame([["20/12/2026", "A", "B", 1, 0, "H", 9, 8, 4, 3, 2, 3, 4], ["28/12/2026", "A", "C"] + [None] * 10],
                       columns=update.COLUMNS)
    assert update.clean_season(raw)["Date"].tolist() == ["2026-12-20"]
    raw = pd.DataFrame([["E0", "26/12/2026", "15:00", "A", "B", 2, 3, 4], ["SP1", "26/12/2026", "15:00", "C", "D", 2, 3, 4]],
                       columns=["Div", "Date", "Time", "HomeTeam", "AwayTeam", *update.ODDS])
    assert update.clean_fixtures(raw)["HomeTeam"].tolist() == ["A"]
