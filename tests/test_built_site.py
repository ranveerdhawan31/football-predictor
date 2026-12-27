"""Checks on the finished page. Run "python3 run.py build" first, or these are skipped."""
import json
import shutil
import subprocess

import pytest

from predictor import ROOT, SITE

if not (SITE / "data.json").exists():
    pytest.skip("Build the site first", allow_module_level=True)

from fastapi.testclient import TestClient  # noqa: E402

from predictor.api import app  # noqa: E402

DATA = json.loads((SITE / "data.json").read_text())
client = TestClient(app)


def test_chances_on_the_page_add_up():
    assert sum(t["title"] for t in DATA["teams"]) == pytest.approx(1, abs=0.01)
    assert sum(t["topFour"] for t in DATA["teams"]) == pytest.approx(4, abs=0.01)
    assert sum(t["relegated"] for t in DATA["teams"]) == pytest.approx(3, abs=0.01)


def test_every_match_is_either_played_or_left():
    assert DATA["played"] + len(DATA["left"]) == 380
    assert all(t["played"] + t["left"] == 38 for t in DATA["teams"])


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_browser_and_python_agree():
    """The what-if tool runs its own simulation. It has to match the published numbers."""
    script = """
        const { Season } = require("./web/season.js"), data = require("./site/data.json");
        const season = new Season(data.teams, data.left);
        const first = data.left[0] && { [data.left[0][0] + "|" + data.left[0][1]]: "home" };
        console.log(JSON.stringify([season.base.teams, season.play(first || {}).teams, season.base.teams]));
    """
    ran = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, check=True)
    base, changed, afterwards = json.loads(ran.stdout)
    for team in DATA["teams"]:
        assert base[team["name"]]["points"] == pytest.approx(team["points"], abs=0.5)
        for race in ["title", "topFour", "relegated"]:
            assert base[team["name"]][race] == pytest.approx(team[race], abs=0.025)
    assert afterwards == base  # trying a result must not alter the forecast itself
    if DATA["left"]:
        home = DATA["left"][0][0]
        assert changed[home]["points"] > base[home]["points"]
    else:
        assert changed == base


def test_api_gives_the_same_forecast_as_the_page():
    api = {t["team"]: t["title"] for t in client.get("/forecast").json()}
    assert api == pytest.approx({t["name"]: t["title"] for t in DATA["teams"]}, abs=0.0001)


@pytest.mark.parametrize("home, away", [("Arsenal", "Arsenal"), ("Arsenal", "Real Madrid")])
def test_api_refuses_matches_that_cannot_happen(home, away):
    assert client.get("/predict", params={"home": home, "away": away}).status_code == 404
