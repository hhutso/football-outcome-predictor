import os

import polars as pl
import psycopg
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from features import FEATURE_COLUMNS, load_features

LAST_TRAIN_SEASON = 2023
CHECK_SEASON = 2024  # for comparing model choices
TEST_SEASON = 2025  # only look at this once the model is chosen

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

# Split by season, never randomly: the model must be tested on games after the ones it learned from
train = games.filter(pl.col("season") <= LAST_TRAIN_SEASON)

# Scaling puts rest days (around ±7) and EPA (around ±0.2) on the same scale, which
# logistic regression's built-in regularization needs to treat the features fairly
model = make_pipeline(StandardScaler(), LogisticRegression())
model.fit(train.select(FEATURE_COLUMNS).to_numpy(), train["home_win"].to_numpy())

print(f"Trained on {len(train)} games ({train['season'].min()}-{LAST_TRAIN_SEASON})")
print("Coefficients (per standard deviation of each feature):")
for name, coef in zip(FEATURE_COLUMNS, model[-1].coef_[0]):
    print(f"  {name}: {coef:+.3f}")

for season in (CHECK_SEASON, TEST_SEASON):
    games_in_season = games.filter(pl.col("season") == season)
    home_won = games_in_season["home_win"].to_numpy()
    home_win_prob = model.predict_proba(games_in_season.select(FEATURE_COLUMNS).to_numpy())[:, 1]
    # A positive spread_line means the home team is favored; a pick'em (0) counts as home
    home_favored = (games_in_season["spread_line"].cast(pl.Float64) >= 0).to_numpy()

    print(f"\n{season} ({len(games_in_season)} games)")
    print(f"  model accuracy:          {accuracy_score(home_won, home_win_prob > 0.5):.3f}")
    print(f"  model log loss:          {log_loss(home_won, home_win_prob):.3f}")
    print(f"  home team always wins:   {home_won.mean():.3f}")
    print(f"  betting favorite wins:   {accuracy_score(home_won, home_favored):.3f}")
