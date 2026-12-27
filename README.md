# Ten Thousand Seasons

I wanted to know how sure anyone can really be about a football season. So this plays the rest of the Premier League 10,000 times and counts where every team finishes. Then it checks itself against what really happened.

**[Open the live page](https://ranveerdhawan31.github.io/football-predictor/)**

![Every team's chance of finishing in each place](docs/table.png)

You can change any result on the page. Your browser plays all 10,000 seasons again and shows what moves.

## Is it any good?

I stopped 8 past seasons at the halfway point, hid the rest, and forecast the final table. These are the average misses per team, in points.

| | All 8 seasons | The 3 not used for choosing settings |
|---|---|---|
| Every team keeps its current pace | 6.1 | 6.7 |
| **This forecast** | **4.6** | **5.0** |

When it gives a range that should hold 8 times out of 10, it held 79% of the time.

It is not better at everything. Its title favourite won 5 of those 8 seasons, exactly as often as whoever was top at halfway. And on single matches the bookmakers are still ahead. On 760 matches it had never seen:

| | Picked the result | Log loss (lower is better) |
|---|---|---|
| Always the home team | 41.7% | |
| **This model** | **50.1%** | **1.002** |
| Bookmakers | 51.4% | 0.995 |

## How it works

1. **Rate the teams.** An Elo rating moves after every result. A second number tracks shots on target.
2. **Predict goals.** Two Poisson regressions turn those numbers into average goals for each side, which gives a chance for every score.
3. **Play the season.** Draw a score for every match left, add up the table, repeat 10,000 times.

`python3 run.py update` fetches new results and odds. `python3 run.py publish` retrains, adds new predictions to the public record and rebuilds the page. GitHub Actions runs both twice a day.

| Where | What |
|---|---|
| `predictor/features.py`, `model.py`, `season.py` | the three steps above |
| `predictor/evaluate.py` | both tests of the forecast |
| `predictor/record.py`, `score.py` | the public record, and marking it |
| `web/season.js` | the same simulation for the browser |

## Decisions

**Goals instead of results.** Version 1 used logistic regression to pick win, draw or loss. A season needs scores, because goal difference breaks ties. Predicting goals also turned out better: on the same 755 matches, log loss went from 1.015 to 1.002, while the bookmakers got 0.995. That closed about 60% of the gap.

**The simulation needs no fixture list.** Every pair of teams meets twice, so the matches left are the pairs that haven't met yet. Only the match predictions need real fixtures, because they come with the bookmakers' odds.

**The browser does the "what if".** With 20 teams and over 200 matches left, a server would have to replay everything for every click. In the browser it is instant and costs nothing to host. The price is having the simulation in two languages, so a test runs both and fails if they disagree.

**Predictions are files in Git.** A database would be tidier, but anyone can check when a line in [`data/predictions.csv`](data/predictions.csv) was added. That matters more here.

## What didn't work

The numbers are in [docs/experiments.md](docs/experiments.md), and `python3 experiments.py` makes them again.

- **Random forests and gradient boosting** did worse than two simple regressions. I think a few thousand matches isn't enough for them.
- **Pulling every rating towards the average each summer** made no difference on past seasons, so I took it out.
- **Making team strength uncertain in each run** made no difference to the forecast either. I kept the simpler version.
- **Naming a match by its kickoff time.** It looked safe until a match gets moved, and then it would be predicted and counted twice. Now a match is its season, home team and away team, and a test moves one.

## What it can't see

Injuries, transfers, new managers and points deductions. It assumes every team stays as strong as it is today, which is why its worst miss was Newcastle in 2021/22: 30 points forecast, 49 real, after a takeover and a big January. It may also be too sure of big favourites: when it said about 74%, it happened 65% of the time, though that is only 57 cases.

Next I'd like to try expected goals (xG) in place of shots on target, and start promoted teams from their results in the second division instead of giving them all the same low rating.

## Run it

Needs Python 3.9 or newer.

```
bash start.sh
```

This opens the page on http://127.0.0.1:8000 and the API at http://127.0.0.1:8000/docs. Tests: `python3 -m pytest`.

## Fair play

- Settings were chosen on 2019/20 to 2023/24. The 760 test matches are from the two seasons after that. I had already tested version 1 on those same matches, so the live record is the cleanest test.
- This project went public on the evening of December 26, 2026. The first seven matches were played that day, so only later ones can be proven from the history. The first 10 predictions came from version 1, and the page scores each version separately.
- Opta's numbers are copied by hand from [this article](https://www.si.com/soccer/supercomputer-predicts-final-premier-league-standings-christmas-day-2026).
- Results and odds come from [football-data.co.uk](https://www.football-data.co.uk/). Made for learning, not for betting.
