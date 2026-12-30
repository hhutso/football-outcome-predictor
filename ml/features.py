import polars as pl
from psycopg.rows import dict_row

# The model's inputs. Java inference must use the same names, order and calculations.
FEATURE_COLUMNS = ["off_epa_diff", "def_epa_diff", "off_success_diff", "rest_diff", "home_field"]

FORM_GAMES = 16  # how many recent games a team's form averages over

GAMES_SQL = """
SELECT game_id, season, week, game_type, kickoff_at, home_team_id, away_team_id,
       home_score, away_score, neutral_site, home_rest, away_rest, spread_line
FROM games
"""

STATS_SQL = "SELECT game_id, team_id, off_epa_play, def_epa_play, success_rate FROM team_game_stats"


def load_features(conn):
    # Reads games and stats from the database and returns one row of features per game.
    with conn.cursor(row_factory=dict_row) as cur:
        games = pl.DataFrame(cur.execute(GAMES_SQL).fetchall(), infer_schema_length=None)
        stats = pl.DataFrame(cur.execute(STATS_SQL).fetchall(), infer_schema_length=None)
    return build_features(games, stats)


def build_features(games, stats):
    form = team_form(games, stats)
    games = games.sort("kickoff_at")
    games = add_form_before_kickoff(games, form, "home")
    games = add_form_before_kickoff(games, form, "away")
    return games.with_columns(
        off_epa_diff=pl.col("home_off_epa_form") - pl.col("away_off_epa_form"),
        # def EPA is what the defense allowed, so a lower value is better
        def_epa_diff=pl.col("home_def_epa_form") - pl.col("away_def_epa_form"),
        off_success_diff=pl.col("home_success_form") - pl.col("away_success_form"),
        rest_diff=pl.col("home_rest") - pl.col("away_rest"),
        home_field=(~pl.col("neutral_site")).cast(pl.Int8),
        home_win=(pl.col("home_score") > pl.col("away_score")).cast(pl.Int8),  # null until played
    )


def team_form(games, stats):
    # Each team's average EPA and success rate over its last FORM_GAMES games,
    # as of the end of each game it played.
    # min_samples=1: until a team has FORM_GAMES games, average however many it has, so its
    # early games still get features. Java inference must do the same.
    return (
        stats.join(games.select("game_id", "kickoff_at"), on="game_id")
        .sort("kickoff_at")
        .with_columns(
            off_epa_form=pl.col("off_epa_play").rolling_mean(FORM_GAMES, min_samples=1).over("team_id"),
            def_epa_form=pl.col("def_epa_play").rolling_mean(FORM_GAMES, min_samples=1).over("team_id"),
            success_form=pl.col("success_rate").rolling_mean(FORM_GAMES, min_samples=1).over("team_id"),
        )
        .select("team_id", "kickoff_at", "off_epa_form", "def_epa_form", "success_form")
    )


def add_form_before_kickoff(games, form, side):
    # Adds the home or away team's form from its latest game that kicked off before this one.
    return games.join_asof(
        form.rename({
            "team_id": f"{side}_team_id",
            "off_epa_form": f"{side}_off_epa_form",
            "def_epa_form": f"{side}_def_epa_form",
            "success_form": f"{side}_success_form",
        }),
        on="kickoff_at",
        by=f"{side}_team_id",
        strategy="backward",
        # Strictly earlier games only, so a game's own stats never leak into its features
        allow_exact_matches=False,
        check_sortedness=False,  # both are sorted by kickoff_at in build_features and team_form
    )

