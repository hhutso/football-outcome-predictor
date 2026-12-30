-- nflverse player IDs of each team's starting QB: the actual starter once played,
-- a projected starter for upcoming games, NULL when not yet known
ALTER TABLE games
  ADD COLUMN home_qb_id TEXT,
  ADD COLUMN away_qb_id TEXT;
