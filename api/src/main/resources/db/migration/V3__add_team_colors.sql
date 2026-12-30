-- Hex colors from nflverse, e.g. '#241773'; NULL until load.py is rerun.
-- The secondary color is kept for when two teams' primary colors look too alike.
ALTER TABLE teams
  ADD COLUMN primary_color TEXT,
  ADD COLUMN secondary_color TEXT;
