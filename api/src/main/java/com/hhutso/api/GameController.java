package com.hhutso.api;

import java.util.List;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class GameController {

	private final JdbcClient jdbc;

	public GameController(JdbcClient jdbc) {
		this.jdbc = jdbc;
	}

	@GetMapping("/games")
	public List<Game> games(@RequestParam(required = false) Integer season) {
		// Without ?season=, season is NULL and the WHERE matches every game.
		// CAST is needed because Postgres can't tell the type of a NULL parameter.
		return jdbc.sql("""
				SELECT game_id, season, week, game_type, kickoff_at, home_team_id, away_team_id,
				       home_score, away_score, neutral_site, home_rest, away_rest, spread_line
				FROM games
				WHERE CAST(:season AS INT) IS NULL OR season = :season
				ORDER BY kickoff_at
				""")
				.param("season", season)
				.query(Game.class)
				.list();
	}
}
