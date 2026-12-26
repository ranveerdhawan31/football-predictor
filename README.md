# Football predictor

Predicts Premier League matches, shows its chances next to the bookmakers', and keeps score of who was right.

- **Pick any two teams** and see the chances of a home win, draw or away win.
- **Play against the model:** pick each result before kickoff. Picks lock when the match starts.
- **Scoreboard:** you, the model and the bookmakers, on real results.

## Does it work?

Trained on seasons before 2024/25 and tested on 755 matches it had never seen, from 2024/25 and 2025/26.

| Method | Right result | Log loss (lower is better) |
|---|---|---|
| Always pick the home team | 41.9% | |
| **This model** | **50.3%** | **1.016** |
| Bookmakers (Bet365 odds) | 51.5% | 0.995 |

The bookmakers are still better. Every prediction is saved in [`data/predictions.csv`](data/predictions.csv), so anyone can check it. Public commits began on December 26, 2026. Predictions for matches that started before the first commit were saved locally before kickoff, but can't be proven from this history.

## How it works

```
match files -> database -> team rating + recent form -> model -> API -> web page
                                                                  |
                                                real results -> scorekeeper
```

| File | Job |
|---|---|
| `build_db.py` | Loads 11 seasons (3,960 matches) into SQLite |
| `features.py` | Works out each team's Elo rating and form over its last 5 matches |
| `train.py` | Trains and tests the model, then saves the next predictions |
| `score.py` | Compares predictions with real results |
| `api.py` | FastAPI app that the web page asks for data |
| `web/index.html` | The page |

**Why Elo?** Using recent form alone, the model gave Hull a 55% chance at home to Liverpool, because it couldn't tell which team was stronger. Adding an Elo rating cut that to 24% and raised test accuracy from 47.4% to 50.3%.

**Avoiding data leakage.** Ratings and form are written down before each match's result is added, so the model never sees the match it is predicting.

## Run it

Needs Python 3.

```
bash start.sh
```

Then open http://127.0.0.1:8000.

## What it doesn't know

- Injuries, suspensions and team news. Bookmakers follow these.
- How strong a newly promoted team is. It uses their last known rating, or an average one.

## Data

Results, match stats and odds come from [football-data.co.uk](https://www.football-data.co.uk/). Made for learning, not for betting.
