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
			@RequestParam(defaultValue = "logreg-v1") String modelVersion) {
		// Without ?season=, season is NULL and the season condition matches every game.
		// CAST is needed because Postgres can't tell the type of a NULL parameter.
		return jdbc.sql("""
				SELECT p.game_id, g.season, g.week, g.game_type, g.kickoff_at, g.home_team_id,
				       g.away_team_id, g.home_score, g.away_score, p.model_version, p.home_win_prob,
				       p.created_at
				FROM predictions p
				JOIN games g ON g.game_id = p.game_id
				WHERE p.model_version = :modelVersion
				  AND (CAST(:season AS INT) IS NULL OR g.season = :season)
				ORDER BY g.kickoff_at
				""")
				.param("modelVersion", modelVersion)
				.param("season", season)
				.query(Prediction.class)
				.list();
	}
}
