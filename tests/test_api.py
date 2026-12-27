"""Needs a trained model, so it is skipped until train.py has run once."""
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
if not (ROOT / "model.joblib").exists():
    pytest.skip("Run train.py first", allow_module_level=True)

from fastapi.testclient import TestClient  # noqa: E402

from api import app  # noqa: E402

client = TestClient(app)


def test_predict_two_teams():
    p = client.get("/predict", params={"home": "Arsenal", "away": "Chelsea"}).json()
    assert p["H"] + p["D"] + p["A"] == pytest.approx(1)


@pytest.mark.parametrize("home, away", [("Arsenal", "Arsenal"), ("Arsenal", "Real Madrid")])
def test_bad_teams_are_refused(home, away):
    assert client.get("/predict", params={"home": home, "away": away}).status_code == 400
