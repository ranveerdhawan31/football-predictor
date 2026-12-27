# Football predictor

Predicts every Premier League match before kickoff, publishes the prediction, and keeps an honest score against the bookmakers. It updates itself twice a day.

**Live page:** https://ranveerdhawan31.github.io/football-predictor/

## Does it work?

Tested on 760 matches from 2024/25 and 2025/26 that the model had never seen.

| Method | Right result | Log loss (lower is better) |
|---|---|---|
| Always pick the home team | 41.7% | |
| **This model** | **50.1%** | **1.002** |
| Bookmakers (Bet365 odds) | 51.4% | 0.995 |

The bookmakers are still better. Log loss judges the percentages, not just the favourite: it's a big penalty for being confident and wrong.

## How it works

```
football-data.co.uk
        |  update.py        new results, fixtures and odds
        v
   build_db.py              11 seasons in a SQL database
        v
   features.py              two numbers per team, worked out before each match
        v
   model.py + train.py      expected goals -> chance of every score -> win, draw, loss
        v
   predict.py               writes each prediction down once, before kickoff
        v
   score.py                 marks it when the match is over
        v
   build_site.py            the public page
```

GitHub Actions runs all of this on a schedule ([daily.yml](.github/workflows/daily.yml)) and tests it first.

**The two numbers.** An Elo rating, which goes up for wins and up more for big or surprising ones. And how much a team out-shoots its opponents, with recent matches counting more.

**Predicting goals, not results.** Two Poisson regressions predict the average goals for each side. That gives the chance of every score, and adding those up gives the chance of a win, draw or loss.

## What changed from version 1

Version 1 used logistic regression on the rating and the last five results. On the same 755 matches:

| | Right result | Log loss |
|---|---|---|
| Version 1 | 50.3% | 1.016 |
| Version 2 | 50.2% | 1.002 |
| Bookmakers | 51.5% | 0.995 |

It picks the winner about as often, but its percentages are much better: about 65% of the gap to the bookmakers is gone.

I also tried random forests, gradient boosting, and mixing models. None beat the goals model on the seasons used for choosing.

## Keeping it honest

- **No peeking.** Ratings are written down before each result is added, and a test checks this.
- **Settings were chosen on 2019/20 to 2023/24**, not on the test seasons. The test seasons had been used to check version 1, so the live record is the cleanest test.
- **Predictions can't be edited quietly.** Each one is saved once in [`data/predictions.csv`](data/predictions.csv), and Git shows when. Public commits began on December 26, 2026, so matches that started before then can't be proven. The first 10 predictions came from version 1.

## Run it yourself

Needs Python 3.9 or newer.

```
bash start.sh
```

Then open http://127.0.0.1:8000. The API is described at http://127.0.0.1:8000/docs. Run the tests with `python3 -m pytest`.

## What it doesn't know

- Injuries, suspensions and team news. Bookmakers follow these.
- How good a promoted team really is. They all start at the same low rating.
- It's a bit too sure of big favourites. When it said about 74%, it happened 65% of the time.

## Data

Results, match stats and odds come from [football-data.co.uk](https://www.football-data.co.uk/). Made for learning, not for betting.
