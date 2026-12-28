package com.hhutso.api;

import java.math.BigDecimal;
import java.time.OffsetDateTime;

// Integer (not int) for columns that can be NULL, e.g. scores before a game is played
public record Game(
		String gameId,
		int season,
		int week,
		String gameType,
		OffsetDateTime kickoffAt,
		String homeTeamId,
		String awayTeamId,
		Integer homeScore,
		Integer awayScore,
		boolean neutralSite,
		Integer homeRest,
		Integer awayRest,
		// Points the home team is favored by (negative means the away team is favored)
		BigDecimal spreadLine) {
}
