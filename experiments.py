"""Ideas that were tried, including the ones that failed. Rerun with: python3 experiments.py

Models and settings are compared on 2019/20 to 2023/24 only, never on the final test seasons.
The results are saved in docs/experiments.md.
"""
from collections import defaultdict

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from predictor import ROOT, database, evaluate, features
from predictor.evaluate import RESULTS, SETTINGS_SEASONS, TEST_SEASONS, marks
from predictor.model import INPUTS, WARM_UP, GoalModel
from predictor.season import RUNS, Table, simulate, summarise


def log_loss(data, seasons, predict):
    """predict(past, test) returns a chance for H, D and A. It only ever sees earlier seasons."""
    tests = [data[data["Season"] == s] for s in seasons]
    chances = [predict(data[data["Season"] < s].iloc[WARM_UP:], t) for s, t in zip(seasons, tests)]
    return marks(np.vstack(chances), pd.concat(tests)["FTR"])["penalty"]


def goals_model(past, test):
    return GoalModel().fit(past).chances(test)


def classifier(model, inputs=INPUTS):
    """Any scikit-learn model that picks H, D or A directly."""
    def predict(past, test):
        model.fit(past[inputs], past["FTR"])
        order = [list(model.classes_).index(r) for r in RESULTS]
        return model.predict_proba(test[inputs])[:, order]
    return predict


def version_1(matches):
    """The first version's inputs: a plain Elo rating and goal difference over the last 5 matches."""
    ratings, recent, rows = defaultdict(lambda: 1400), defaultdict(list), []
    for m in matches.itertuples():
        home, away = m.HomeTeam, m.AwayTeam
        ready = min(len(recent[home]), len(recent[away])) >= 5
        form = np.mean(recent[home][-5:]) - np.mean(recent[away][-5:]) if ready else np.nan
        rows.append(((ratings[home] - ratings[away]) / 100, form))
        actual = {"H": 1, "D": 0.5, "A": 0}[m.FTR]
        change = 20 * (actual - features.expected_result(ratings[home], ratings[away]))
        ratings[home] += change
        ratings[away] -= change
        recent[home].append(m.FTHG - m.FTAG)
        recent[away].append(m.FTAG - m.FTHG)
    return matches.assign(OldRating=[r[0] for r in rows], Form=[r[1] for r in rows])


def with_summer_reset(matches, keep=0.8):
    """Pull every rating 20% back towards the average between seasons."""
    original = features.new_season

    def reset(ratings, last_teams, teams):
        average = sum(ratings[t] for t in last_teams) / len(last_teams)
        for team in ratings:
            ratings[team] = average + keep * (ratings[team] - average)
        original(ratings, last_teams, teams)

    features.new_season = reset
    try:
        return features.build_features(matches)[0]
    finally:
        features.new_season = original


def season_miss(matches, spread):
    """Halfway test where each run gives every team a slightly different rating."""
    misses, inside = [], []
    for season in SETTINGS_SEASONS:
        whole = matches[matches["Season"] == season]
        half = whole.iloc[:evaluate.HALFWAY]
        data, strengths = features.build_features(pd.concat([matches[matches["Season"] < season], half]))
        model = GoalModel().fit(data)
        rng = np.random.default_rng(2)
        luck = {team: rng.normal(0, spread, RUNS) / 100 for team in strengths}
        goals = {(h, a): (home * np.exp(model.home.coef_[0] * (luck[h] - luck[a])),
                          away * np.exp(model.away.coef_[0] * (luck[h] - luck[a])))
                 for (h, a), (home, away) in model.every_pairing(strengths).items()}
        real = Table(strengths).add_played(whole).points[0]
        for team, points in zip(summarise(simulate(strengths, half, goals)), real):
            misses.append(abs(team["points"] - points))
            inside.append(team["low"] <= points <= team["high"])
    return np.mean(misses), np.mean(inside)


def main():
    database.build()
    matches = database.load_matches()
    now = features.build_features(matches)[0]
    both = version_1(now).dropna(subset=["Form"])  # only matches that both versions can predict
    test = both[both["Season"].isin(TEST_SEASONS)]
    forest = RandomForestClassifier(400, min_samples_leaf=40, random_state=0)
    boosting = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.03, max_iter=120, random_state=0)
    (steady, steady_range), (shaky, shaky_range) = season_miss(matches, 0), season_miss(matches, 60)

    lines = [
        "# What was tried", "",
        "Made by `python3 experiments.py`. Log loss: lower is better.", "",
        "## Which model? (2019/20 to 2023/24)", "", "| Model | Log loss |", "|---|---|",
        f"| **Goals: two Poisson regressions** | **{log_loss(now, SETTINGS_SEASONS, goals_model):.4f}** |",
        f"| Logistic regression, same inputs | {log_loss(now, SETTINGS_SEASONS, classifier(LogisticRegression())):.4f} |",
        f"| Random forest, same inputs | {log_loss(now, SETTINGS_SEASONS, classifier(forest)):.4f} |",
        f"| Gradient boosting, same inputs | {log_loss(now, SETTINGS_SEASONS, classifier(boosting)):.4f} |",
        f"| Goals, with ratings pulled to the average each summer | "
        f"{log_loss(with_summer_reset(matches), SETTINGS_SEASONS, goals_model):.4f} |", "",
        "## Should team strength vary from run to run? (same seasons, stopped halfway)", "",
        "| | Average miss | Inside the 8-in-10 range |", "|---|---|---|",
        f"| **Same strength in every run** | **{steady:.2f} points** | **{steady_range:.0%}** |",
        f"| Strength varies by about 60 rating points | {shaky:.2f} points | {shaky_range:.0%} |", "",
        f"## Version 1 against version 2 ({len(test)} matches from 2024/25 and 2025/26)", "",
        "| | Log loss |", "|---|---|",
        f"| Version 1: logistic regression on rating and last 5 results | "
        f"{log_loss(both, TEST_SEASONS, classifier(LogisticRegression(), ['OldRating', 'Form'])):.4f} |",
        f"| **Version 2: goals** | **{log_loss(both, TEST_SEASONS, goals_model):.4f}** |",
        f"| Bookmakers | {marks(evaluate.bookmaker_chances(test), test['FTR'])['penalty']:.4f} |", "",
    ]
    (ROOT / "docs" / "experiments.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
