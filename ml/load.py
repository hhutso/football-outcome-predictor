import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import nflreadpy as nfl
import psycopg

EASTERN = ZoneInfo("America/New_York")  # nflverse game times are US Eastern

# Schedules use a team's abbreviation from before it moved, but load_teams() and play-by-play
# only use the current one. Mapping to current keeps one ID per franchise across all tables.
OLD_TEAM_IDS = {"STL": "LA", "SD": "LAC", "OAK": "LV"}

UPSERT_TEAMS_SQL = """
INSERT INTO teams (team_id, name, conference, division, primary_color, secondary_color)
VALUES (%(team_id)s, %(name)s, %(conference)s, %(division)s, %(primary_color)s,
        %(secondary_color)s)
ON CONFLICT (team_id) DO UPDATE SET
  name = EXCLUDED.name,
  conference = EXCLUDED.conference,
  division = EXCLUDED.division,
  primary_color = EXCLUDED.primary_color,
  secondary_color = EXCLUDED.secondary_color
"""

UPSERT_GAMES_SQL = """
INSERT INTO games (game_id, season, week, game_type, kickoff_at, home_team_id, away_team_id,
                   home_score, away_score, neutral_site, home_rest, away_rest, spread_line,
                   home_qb_id, away_qb_id)
VALUES (%(game_id)s, %(season)s, %(week)s, %(game_type)s, %(kickoff_at)s, %(home_team_id)s,
        %(away_team_id)s, %(home_score)s, %(away_score)s, %(neutral_site)s, %(home_rest)s,
        %(away_rest)s, %(spread_line)s, %(home_qb_id)s, %(away_qb_id)s)
-- On rerun, take nflverse's latest values, since games can be moved or corrected
ON CONFLICT (game_id) DO UPDATE SET
  season = EXCLUDED.season,
  week = EXCLUDED.week,
  game_type = EXCLUDED.game_type,
  kickoff_at = EXCLUDED.kickoff_at,
  home_team_id = EXCLUDED.home_team_id,
  away_team_id = EXCLUDED.away_team_id,
  neutral_site = EXCLUDED.neutral_site,
  home_score = EXCLUDED.home_score,
  away_score = EXCLUDED.away_score,
  home_rest = EXCLUDED.home_rest,
  away_rest = EXCLUDED.away_rest,
  spread_line = EXCLUDED.spread_line,
  home_qb_id = EXCLUDED.home_qb_id,
  away_qb_id = EXCLUDED.away_qb_id
"""

seasons = [int(s) for s in sys.argv[1:]]
if not seasons:
    sys.exit("Usage: python load.py SEASON [SEASON ...]")

teams = [
    {
        "team_id": t["team_abbr"],
        "name": t["team_name"],
        "conference": t["team_conf"],
        "division": t["team_division"],
        "primary_color": t["team_color"],
        "secondary_color": t["team_color2"],
    }
    for t in nfl.load_teams().to_dicts()
]

games = [
    {
        "game_id": g["game_id"],
        "season": g["season"],
        "week": g["week"],
        "game_type": g["game_type"],  # REG, WC, DIV, CON, SB
        "kickoff_at": datetime.fromisoformat(f"{g['gameday']} {g['gametime']}").replace(tzinfo=EASTERN),
        "home_team_id": OLD_TEAM_IDS.get(g["home_team"], g["home_team"]),
        "away_team_id": OLD_TEAM_IDS.get(g["away_team"], g["away_team"]),
        "home_score": g["home_score"],
        "away_score": g["away_score"],
        "neutral_site": g["location"] == "Neutral",
        "home_rest": g["home_rest"],
        "away_rest": g["away_rest"],
        "spread_line": g["spread_line"],
        "home_qb_id": g["home_qb_id"],  # projected starter until the game is played
        "away_qb_id": g["away_qb_id"],
    }
    for g in nfl.load_schedules(seasons).to_dicts()
]

# Not DB_URL like Java: psycopg needs a postgresql:// URL, not a jdbc: one. Set it for Neon later.
with psycopg.connect(
    os.environ.get("DATABASE_URL", "postgresql://app@localhost:5433/football"),
    password=os.environ["DB_PASSWORD"],
) as conn:
    with conn.cursor() as cur:
        cur.executemany(UPSERT_TEAMS_SQL, teams)  # teams first: games reference them
        cur.executemany(UPSERT_GAMES_SQL, games)
# Leaving the "with" block commits; an error anywhere rolls everything back

print(f"Loaded {len(teams)} teams and {len(games)} games for seasons {seasons}")
