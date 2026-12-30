import os

import polars as pl
import psycopg
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from features import FEATURE_COLUMNS, load_features

# One season is under 300 games, too few to tell a real improvement from luck,
# so model choices are compared on several seasons together
CHECK_SEASONS = [2022, 2023, 2024]
TEST_SEASON = 2025  # only look at this once the model is chosen


def train_and_predict(games, season):
    # Split by season, never randomly: train only on seasons before this one,
    # so the model is tested on games after the ones it learned from
    train = games.filter(pl.col("season") < season)
    # Scaling puts rest days (around ±7) and EPA (around ±0.2) on the same scale, which
    # logistic regression's built-in regularization needs to treat the features fairly
    model = make_pipeline(StandardScaler(), LogisticRegression())  # must match predict.py
    model.fit(train.select(FEATURE_COLUMNS).to_numpy(), train["home_win"].to_numpy())

    season_games = games.filter(pl.col("season") == season)
    # predict_proba gives [P(home loses), P(home wins)] for each game; column 1 is the home win
    home_win_prob = model.predict_proba(season_games.select(FEATURE_COLUMNS).to_numpy())[:, 1]
    return model, season_games.with_columns(home_win_prob=pl.Series(home_win_prob))


def print_results(label, results):
    home_won = results["home_win"].to_numpy()
    home_win_prob = results["home_win_prob"].to_numpy()
    # A positive spread_line means the home team is favored; a pick'em (0) counts as home
    home_favored = (results["spread_line"].cast(pl.Float64) >= 0).to_numpy()

    print(f"\n{label} ({len(results)} games)")
    print(f"  model accuracy:          {accuracy_score(home_won, home_win_prob > 0.5):.3f}")
    print(f"  model log loss:          {log_loss(home_won, home_win_prob):.3f}")
    print(f"  home team always wins:   {home_won.mean():.3f}")
    print(f"  betting favorite wins:   {accuracy_score(home_won, home_favored):.3f}")


with psycopg.connect(
    os.environ.get("DATABASE_URL", "postgresql://app@localhost:5433/football"),
    password=os.environ["DB_PASSWORD"],
) as conn:
    games = load_features(conn)

# Played games with every input. Dropping games without a spread keeps the
# betting baseline on exactly the same games as the model. Ties are too rare to predict.
games = games.drop_nulls(FEATURE_COLUMNS + ["home_win", "spread_line"]).filter(
    pl.col("home_score") != pl.col("away_score")
)

check_results = []
for season in CHECK_SEASONS:
    _, results = train_and_predict(games, season)
    print_results(f"{season} check (trained on seasons before {season})", results)
    check_results.append(results)

# Log loss is the main number for comparing model choices: it uses the probabilities,
# so it notices smaller improvements than accuracy does
print_results("All check seasons", pl.concat(check_results))

model, test_results = train_and_predict(games, TEST_SEASON)
print(f"\nCoefficients of the model trained on seasons before {TEST_SEASON} (per standard deviation):")
# model[-1] is the pipeline's last step: the logistic regression, after the scaler
for name, coef in zip(FEATURE_COLUMNS, model[-1].coef_[0]):
    print(f"  {name}: {coef:+.3f}")
print_results(f"{TEST_SEASON} test (trained on seasons before {TEST_SEASON})", test_results)
