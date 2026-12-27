"""The awkward weeks of the year, using the real data files."""
import pandas as pd
import pytest

from predictor import DATA
from predictor.forecast import current_season, forecast_history, make_forecast


@pytest.fixture(scope="module")
def matches():
    seasons = ["2324", "2425", "2526"]
    return pd.concat([pd.read_csv(DATA / f"E0_{s}.csv").assign(Season=s) for s in seasons], ignore_index=True)


def test_a_new_season_waits_until_every_team_has_played(matches):
    first_night = matches[matches["Season"] == "2526"].iloc[:4].assign(Season="2627", Date="2026-08-14")
    with_new = pd.concat([matches, first_night], ignore_index=True)
    assert current_season(with_new) == "2526"
    forecast = make_forecast(with_new, matches[matches["Season"] == "2526"], "2526")
    assert len(forecast.teams) == 20


def test_a_finished_season_has_a_certain_champion(matches):
    season = matches[matches["Season"] == "2526"]
    forecast = make_forecast(matches, season, "2526")
    assert sorted(t["title"] for t in forecast.teams)[-2:] == [0, 1]
    assert sum(t["relegated"] == 1 for t in forecast.teams) == 3
    assert set(forecast.schedule.values()) == {0.0}


def test_history_only_uses_what_was_known_then(matches):
    """Rewriting rounds 5 and 6 must not change what the model said before them."""
    matches = matches.iloc[: 760 + 60]
    changed = matches.copy()
    changed.loc[760 + 40:, ["FTHG", "FTAG", "HST", "AST"]] = [9, 0, 20, 0]
    before, after = forecast_history(matches, "2526"), forecast_history(changed, "2526")
    early = sum(h["played"] <= 40 for h in before)
    assert before[:early] == after[:early]
    assert before[early:] != after[early:]
