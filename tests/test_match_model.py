import numpy as np
import pandas as pd
import pytest

from predictor import features, model
from predictor.model import GoalModel, likely_score, outcome_chances, score_grid


@pytest.fixture
def matches():
    """Two small made-up seasons. D goes down and E comes up."""
    rng, rows = np.random.default_rng(1), []
    for season, teams in [("2425", "ABCD"), ("2526", "ABCE")]:
        for i, (h, a) in enumerate((h, a) for h in teams for a in teams if h != a):
            hg, ag = rng.poisson(1.6), rng.poisson(1.2)
            rows.append({"Season": season, "Date": f"20{season[:2]}-09-{i + 1:02d}", "HomeTeam": h, "AwayTeam": a,
                         "FTHG": hg, "FTAG": ag, "FTR": "H" if hg > ag else "A" if ag > hg else "D",
                         "HST": hg + 3, "AST": ag + 2})
    return pd.DataFrame(rows)


def test_no_peeking_at_the_result(matches):
    """Changing a match's result must not change what we knew before it."""
    before, _ = features.build_features(matches)
    changed = matches.copy()
    changed.loc[10, ["FTHG", "FTAG", "HST", "AST"]] = [9, 0, 20, 0]
    after, _ = features.build_features(changed)
    columns = ["RatingGap", "ShotGap"]
    pd.testing.assert_frame_equal(before.loc[:10, columns], after.loc[:10, columns])
    assert not before.loc[11:, columns].equals(after.loc[11:, columns])


def test_big_wins_and_surprises_move_ratings_more():
    assert features.rating_change(1400, 1400, 4, 0) > features.rating_change(1400, 1400, 1, 0) > 0
    assert features.rating_change(1300, 1600, 1, 0) > features.rating_change(1600, 1300, 1, 0)


def test_promoted_team_starts_below_average():
    ratings = {"A": 1500, "B": 1300}
    features.new_season(ratings, {"A", "B"}, {"A", "C"})
    assert ratings["C"] == 1400 + features.PROMOTED


def test_chances_add_up():
    grid = score_grid(1.8, 0.9)
    assert grid.sum() == pytest.approx(1)
    assert sum(outcome_chances(grid)) == pytest.approx(1)


def test_better_attack_is_favourite_and_swapping_teams_swaps_chances():
    h, d, a = outcome_chances(score_grid(2.2, 0.8))
    assert h > a
    assert outcome_chances(score_grid(0.8, 2.2)) == pytest.approx((a, d, h))
    assert likely_score(score_grid(2.2, 0.8)) == "2-0"


def test_model_trains_and_gives_real_chances(matches, monkeypatch):
    monkeypatch.setattr(model, "WARM_UP", 0)
    data, _ = features.build_features(matches)
    chances = GoalModel().fit(data).chances(data)
    assert chances.shape == (len(data), 3)
    assert (chances > 0).all() and np.allclose(chances.sum(axis=1), 1)


def test_same_answer_for_a_pairing_and_a_match(matches, monkeypatch):
    """The season simulator and the match test must use the same numbers."""
    monkeypatch.setattr(model, "WARM_UP", 0)
    data, strengths = features.build_features(matches)
    trained = GoalModel().fit(data)
    gaps = pd.DataFrame([{"RatingGap": (strengths["A"]["rating"] - strengths["B"]["rating"]) / 100,
                          "ShotGap": strengths["A"]["shots"] - strengths["B"]["shots"]}])
    assert trained.every_pairing(strengths)["A", "B"] == pytest.approx(tuple(trained.goals(gaps)[0]))
