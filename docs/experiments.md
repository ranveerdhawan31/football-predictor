# What was tried

Made by `python3 experiments.py`. Log loss: lower is better.

## Which model? (2019/20 to 2023/24)

| Model | Log loss |
|---|---|
| **Goals: two Poisson regressions** | **0.9687** |
| Logistic regression, same inputs | 0.9739 |
| Random forest, same inputs | 0.9844 |
| Gradient boosting, same inputs | 0.9967 |
| Goals, with ratings pulled to the average each summer | 0.9687 |

## Should team strength vary from run to run? (same seasons, stopped halfway)

| | Average miss | Inside the 8-in-10 range |
|---|---|---|
| **Same strength in every run** | **4.32 points** | **82%** |
| Strength varies by about 60 rating points | 4.32 points | 82% |

## Version 1 against version 2 (755 matches from 2024/25 and 2025/26)

| | Log loss |
|---|---|
| Version 1: logistic regression on rating and last 5 results | 1.0147 |
| **Version 2: goals** | **1.0023** |
| Bookmakers | 0.9950 |
