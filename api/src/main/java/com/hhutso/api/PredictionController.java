package com.hhutso.api;

import java.util.List;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class PredictionController {

	private final JdbcClient jdbc;

	public PredictionController(JdbcClient jdbc) {
		this.jdbc = jdbc;
	}

	// A game has one prediction per model version, so only one version is returned at a time.
	// The default must match MODEL_VERSION in ml/predict.py.
	@GetMapping("/predictions")
	public List<Prediction> predictions(
			@RequestParam(required = false) Integer season,
			@RequestParam(required = false) Integer week,
			@RequestParam(defaultValue = "logreg-v1") String modelVersion) {
		// Without ?season= or ?week=, that parameter is NULL and its condition matches every game.
		// CAST is needed because Postgres can't tell the type of a NULL parameter.
		// teams is joined twice, once per side, for each team's color.
		return jdbc.sql("""
				SELECT p.game_id, g.season, g.week, g.game_type, g.kickoff_at, g.home_team_id,
				       g.away_team_id, home_team.primary_color AS home_color,
				       away_team.primary_color AS away_color,
				       away_team.secondary_color AS away_secondary_color,
				       home_team.conference,
				       g.home_score, g.away_score, p.model_version, p.home_win_prob, p.created_at
				FROM predictions p
				JOIN games g ON g.game_id = p.game_id
				JOIN teams home_team ON home_team.team_id = g.home_team_id
				JOIN teams away_team ON away_team.team_id = g.away_team_id
				WHERE p.model_version = :modelVersion
				  AND (CAST(:season AS INT) IS NULL OR g.season = :season)
				  AND (CAST(:week AS INT) IS NULL OR g.week = :week)
				ORDER BY g.kickoff_at
				""")
				.param("modelVersion", modelVersion)
				.param("season", season)
				.param("week", week)
				.query(Prediction.class)
				.list();
	}

	// Every week with at least one prediction, oldest first, for the week dropdown.
	// Playoff rounds continue the week numbers (e.g. week 19 is the wild-card round), so ordering by week works.
	@GetMapping("/predictions/weeks")
	public List<PredictionWeek> predictionWeeks(@RequestParam(defaultValue = "logreg-v1") String modelVersion) {
		return jdbc.sql("""
				SELECT DISTINCT g.season, g.week, g.game_type
				FROM predictions p
				JOIN games g ON g.game_id = p.game_id
				WHERE p.model_version = :modelVersion
				ORDER BY g.season, g.week
				""")
				.param("modelVersion", modelVersion)
				.query(PredictionWeek.class)
				.list();
	}

	// Accuracy is calculated from scores each time instead of stored, so it grows as the week's games finish.
	// The pick is the home team at 50% or more. Unplayed games and ties (no winner) are left out.
	// COUNT returns BIGINT, so it is cast to INT to match the record.
	@GetMapping("/predictions/accuracy")
	public WeekAccuracy weekAccuracy(
			@RequestParam int season,
			@RequestParam int week,
			@RequestParam(defaultValue = "logreg-v1") String modelVersion) {
		return jdbc.sql("""
				SELECT CAST(COUNT(*) FILTER (
				           WHERE (p.home_win_prob >= 0.5) = (g.home_score > g.away_score)) AS INT) AS correct,
				       CAST(COUNT(*) AS INT) AS played
				FROM predictions p
				JOIN games g ON g.game_id = p.game_id
				WHERE p.model_version = :modelVersion
				  AND g.season = :season
				  AND g.week = :week
				  AND g.home_score IS NOT NULL
				  AND g.home_score <> g.away_score
				""")
				.param("modelVersion", modelVersion)
				.param("season", season)
				.param("week", week)
				.query(WeekAccuracy.class)
				.single();
	}

	// "This week" = the week of the earliest predicted game that hasn't been played yet.
	// Games already played that week stay in, so their scores show next to the picks.
	// When nothing is left to play, the subquery finds no row and the list is empty.
	@GetMapping("/predictions/upcoming")
	public List<Prediction> upcomingPredictions(@RequestParam(defaultValue = "logreg-v1") String modelVersion) {
		return jdbc.sql("""
				SELECT p.game_id, g.season, g.week, g.game_type, g.kickoff_at, g.home_team_id,
				       g.away_team_id, home_team.primary_color AS home_color,
				       away_team.primary_color AS away_color,
				       away_team.secondary_color AS away_secondary_color,
				       home_team.conference,
				       g.home_score, g.away_score, p.model_version, p.home_win_prob, p.created_at
				FROM predictions p
				JOIN games g ON g.game_id = p.game_id
				JOIN teams home_team ON home_team.team_id = g.home_team_id
				JOIN teams away_team ON away_team.team_id = g.away_team_id
				WHERE p.model_version = :modelVersion
				  AND (g.season, g.week) = (
				      SELECT ug.season, ug.week
				      FROM predictions up
				      JOIN games ug ON ug.game_id = up.game_id
				      WHERE up.model_version = :modelVersion AND ug.home_score IS NULL
				      ORDER BY ug.kickoff_at
				      LIMIT 1)
				ORDER BY g.kickoff_at
				""")
				.param("modelVersion", modelVersion)
				.query(Prediction.class)
				.list();
	}
}
