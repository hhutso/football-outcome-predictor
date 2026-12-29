import os
import sys

import nflreadpy as nfl
import polars as pl
import psycopg

UPSERT_STATS_SQL = """
INSERT INTO team_game_stats (game_id, team_id, off_epa_play, def_epa_play, success_rate,
                             pass_yards, rush_yards, turnovers)
VALUES (%(game_id)s, %(team_id)s, %(off_epa_play)s, %(def_epa_play)s, %(success_rate)s,
        %(pass_yards)s, %(rush_yards)s, %(turnovers)s)
ON CONFLICT (game_id, team_id) DO UPDATE SET
  off_epa_play = EXCLUDED.off_epa_play,
  def_epa_play = EXCLUDED.def_epa_play,
  success_rate = EXCLUDED.success_rate,
  pass_yards = EXCLUDED.pass_yards,
  rush_yards = EXCLUDED.rush_yards,
  turnovers = EXCLUDED.turnovers
"""

seasons = [int(s) for s in sys.argv[1:]]
if not seasons:
    sys.exit("Usage: python load_stats.py SEASON [SEASON ...]")

# Only real pass and run plays: kneels, spikes, penalties with no play and special teams
# don't show how good an offense is. Sacks count as pass plays and scrambles as run plays.
plays = nfl.load_pbp(seasons).filter(
    pl.col("play_type").is_in(["pass", "run"]) & pl.col("epa").is_not_null()
)

offense = plays.group_by("game_id", "posteam").agg(
    off_epa_play=pl.col("epa").mean(),
    success_rate=pl.col("success").mean(),
    pass_yards=pl.col("passing_yards").sum().cast(pl.Int32),
    rush_yards=pl.col("rushing_yards").sum().cast(pl.Int32),
    # Offensive turnovers only: fumbles on punts and kick returns are filtered out above
    turnovers=(pl.col("interception") + pl.col("fumble_lost")).sum().cast(pl.Int32),
)

# A team's defensive EPA is the EPA its opponent's offense gained against it
defense = plays.group_by("game_id", "defteam").agg(def_epa_play=pl.col("epa").mean())

stats = offense.join(
    defense, left_on=["game_id", "posteam"], right_on=["game_id", "defteam"]
).rename({"posteam": "team_id"})

# Same connection settings as load.py; run load.py first, since stats reference games
with psycopg.connect(
    os.environ.get("DATABASE_URL", "postgresql://app@localhost:5433/football"),
    password=os.environ["DB_PASSWORD"],
) as conn:
    with conn.cursor() as cur:
        cur.executemany(UPSERT_STATS_SQL, stats.to_dicts())

print(f"Loaded {len(stats)} team game stats for seasons {seasons}")
