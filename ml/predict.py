import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import polars as pl
import psycopg
from psycopg.types.json import Jsonb
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from features import FEATURE_COLUMNS, load_features

EASTERN = ZoneInfo("America/New_York")  # NFL schedules use US Eastern time

# Change this when the features or model change, so older predictions stay for comparison
MODEL_VERSION = "logreg-v1"

UPSERT_PREDICTION_SQL = """
INSERT INTO predictions (game_id, model_version, home_win_prob, features)
VALUES (%(game_id)s, %(model_version)s, %(home_win_prob)s, %(features)s)
-- A rerun replaces the prediction, so the latest one made before kickoff is the one that counts
ON CONFLICT (game_id, model_version) DO UPDATE SET
  home_win_prob = EXCLUDED.home_win_prob,
  features = EXCLUDED.features,
  created_at = now()
"""


def train_on_played_games(games):
    # The model was already chosen and measured with train.py, so no games need to be
    # held out. Ties are too rare to predict.
    played = games.drop_nulls(FEATURE_COLUMNS + ["home_win"]).filter(
        pl.col("home_score") != pl.col("away_score")
    )
    model = make_pipeline(StandardScaler(), LogisticRegression())  # must match train.py
    model.fit(played.select(FEATURE_COLUMNS).to_numpy(), played["home_win"].to_numpy())
    print(f"Trained on {len(played)} played games")
    return model


def games_to_predict(games):
    # Only games that haven't kicked off, so every stored prediction was made before its game.
    # Polars only compares times in the same time zone, so kickoff times are converted to UTC.
    kicks_off_later = pl.col("kickoff_at").dt.convert_time_zone("UTC") > datetime.now(timezone.utc)
    upcoming = games.filter(pl.col("home_score").is_null() & kicks_off_later).sort("kickoff_at")

    has_every_input = pl.all_horizontal(pl.col(FEATURE_COLUMNS).is_not_null())
    for game in upcoming.filter(~has_every_input).to_dicts():
        missing = [name for name in FEATURE_COLUMNS if game[name] is None]
        print(f"Skipped {game['game_id']}: missing {', '.join(missing)}")
    return upcoming.filter(has_every_input)


with psycopg.connect(
    os.environ.get("DATABASE_URL", "postgresql://app@localhost:5433/football"),
    password=os.environ["DB_PASSWORD"],
) as conn:
    games = load_features(conn)
    model = train_on_played_games(games)
    ready = games_to_predict(games)
    if ready.is_empty():
        sys.exit("No upcoming games have every input yet")

    # predict_proba gives [P(home loses), P(home wins)] for each game; column 1 is the home win
    home_win_prob = model.predict_proba(ready.select(FEATURE_COLUMNS).to_numpy())[:, 1]
    predicted = ready.with_columns(home_win_prob=pl.Series(home_win_prob)).to_dicts()

    with conn.cursor() as cur:
        cur.executemany(UPSERT_PREDICTION_SQL, [
            {
                "game_id": game["game_id"],
                "model_version": MODEL_VERSION,
                "home_win_prob": game["home_win_prob"],
                # Snapshot of the inputs, so a stored prediction can be explained later
                "features": Jsonb({name: game[name] for name in FEATURE_COLUMNS}),
            }
            for game in predicted
        ])
# Leaving the "with" block commits; an error anywhere rolls everything back

print(f"Predictions ({MODEL_VERSION}):")
for game in predicted:
    # Stored kickoff times are UTC, where evening games fall on the next day
    kickoff = game["kickoff_at"].astimezone(EASTERN)
    print(f"  {kickoff:%Y-%m-%d}  {game['away_team_id']} @ {game['home_team_id']}: "
          f"home win {game['home_win_prob']:.0%}")
