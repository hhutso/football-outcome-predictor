CREATE TABLE teams (
  team_id      TEXT PRIMARY KEY,        -- 'DEN', 'KC'
  name         TEXT NOT NULL,
  conference   TEXT NOT NULL,
  division     TEXT NOT NULL
);

CREATE TABLE games (
  game_id       TEXT PRIMARY KEY,       -- nflverse's game_id
  season        INT NOT NULL,
  week          INT NOT NULL,
  game_type     TEXT NOT NULL,          -- regular season or playoff round
  kickoff_at    TIMESTAMPTZ NOT NULL,
  home_team_id  TEXT NOT NULL REFERENCES teams,
  away_team_id  TEXT NOT NULL REFERENCES teams,
  home_score    INT,                    -- NULL until played
  away_score    INT,
  neutral_site  BOOLEAN NOT NULL DEFAULT FALSE,
  home_rest     INT,
  away_rest     INT,
  spread_line   NUMERIC,                -- betting baseline
  CHECK (home_team_id <> away_team_id)
);

-- What happened during a game, so predictions may only use earlier games
CREATE TABLE team_game_stats (
  game_id        TEXT REFERENCES games,
  team_id        TEXT REFERENCES teams,
  off_epa_play   REAL,
  def_epa_play   REAL,
  success_rate   REAL,
  pass_yards     INT,
  rush_yards     INT,
  turnovers      INT,
  PRIMARY KEY (game_id, team_id)
);

CREATE TABLE predictions (
  prediction_id   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  game_id         TEXT NOT NULL REFERENCES games,
  model_version   TEXT NOT NULL,
  home_win_prob   REAL NOT NULL CHECK (home_win_prob BETWEEN 0 AND 1),
  features        JSONB NOT NULL,       -- snapshot of model inputs
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (game_id, model_version)
);
