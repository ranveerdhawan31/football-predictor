"""The public record must stay honest: no late predictions and no changes."""
import math
from datetime import datetime, timezone

import pandas as pd
import pytest

from predictor import record, score, update
from predictor.database import season_of

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)
RESULTS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]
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
    results = pd.DataFrame([["2026-12-27", "A", "B", 2, 1]], columns=RESULTS)
    done = score.finished_matches(saved, results)
    assert done[0]["modelRight"] and done[0]["model"] == 0.5
    saved["PredictedAt"] = "2026-12-27T15:00:01+00:00"
    assert score.finished_matches(saved, results) == []


def test_uk_times_become_utc_in_winter_and_summer():
    assert update.kickoff_utc("26/12/2026", "15:00") == "2026-12-26T15:00:00Z"
    assert update.kickoff_utc("22/08/2026", "15:00") == "2026-08-22T14:00:00Z"


def test_a_season_starts_in_august():
    assert season_of("2027-05-20") == "2627"
    assert season_of("2027-08-14T15:00:00Z") == "2728"


def test_new_results_only_fill_gaps():
    saved = pd.DataFrame([["2026-12-26T15:00:00Z", "A", "B"], ["2026-12-26T17:00:00Z", "C", "D"]],
                         columns=["Kickoff", "HomeTeam", "AwayTeam"])
    results = pd.DataFrame([["2026-12-26", "A", "B", 1, 0]], columns=RESULTS)
    season = pd.DataFrame([["2026-12-26", "A", "B", 1, 0], ["2026-12-26", "C", "D", 2, 2]], columns=RESULTS)
    assert update.new_results(saved, results, season, "2627").values.tolist() == [["2026-12-26", "C", "D", 2, 2]]


def test_a_moved_match_is_predicted_and_marked_once():
    """Storms and TV move matches. The first prediction stands, and the new date finds its result."""
    row = ["A", "B", .5, .3, .2, .4, .3, .3, "2026-12-26T10:00:00+00:00", "v2 goals", "1-0"]
    saved = pd.DataFrame([["2026-12-28T15:00:00Z", *row]], columns=COLUMNS)
    moved = pd.DataFrame([["2027-02-03T19:30:00Z", "A", "B", 2.0, 3.5, 3.6]],
                         columns=["Kickoff", "HomeTeam", "AwayTeam", "B365H", "B365D", "B365A"])
    assert record.new_predictions(moved, saved, {("A", "B"): (1.8, 0.9)}, NOW).empty
    season = pd.DataFrame([["2027-02-03", "A", "B", 2, 1]], columns=RESULTS)
    results = update.new_results(saved, pd.DataFrame(columns=RESULTS), season, "2627")
    assert len(score.finished_matches(saved, results)) == 1


def test_a_match_brought_forward_past_its_prediction_does_not_count():
    row = ["A", "B", .5, .3, .2, .4, .3, .3, "2026-12-27T10:00:00+00:00", "v2 goals", "1-0"]
    saved = pd.DataFrame([["2026-12-28T15:00:00Z", *row]], columns=COLUMNS)
    results = pd.DataFrame([["2026-12-26", "A", "B", 2, 1]], columns=RESULTS)
    assert score.finished_matches(saved, results) == []


def test_penalty_punishes_confident_mistakes():
    assert score.penalty(0.9) < score.penalty(0.5) < score.penalty(0.1)
    assert score.penalty(0.5) == pytest.approx(math.log(2))


def test_unfinished_matches_and_other_leagues_are_dropped():
    played = ["20/12/2026", "A", "B", 1, 0, "H", 9, 8, 4, 3, 2, 3, 4]
    not_yet = ["28/12/2026", "A", "C"] + [None] * 10
    raw = pd.DataFrame([played, not_yet], columns=update.COLUMNS)
    assert update.clean_season(raw)["Date"].tolist() == ["2026-12-20"]
    england = ["E0", "26/12/2026", "15:00", "A", "B", 2, 3, 4]
    spain = ["SP1", "26/12/2026", "15:00", "C", "D", 2, 3, 4]
    raw = pd.DataFrame([england, spain], columns=["Div", "Date", "Time", "HomeTeam", "AwayTeam", *update.ODDS])
    assert update.clean_fixtures(raw)["HomeTeam"].tolist() == ["A"]
