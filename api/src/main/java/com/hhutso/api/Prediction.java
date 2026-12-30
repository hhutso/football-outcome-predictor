package com.hhutso.api;

import java.time.OffsetDateTime;

// A stored prediction together with the game it is for, so the frontend needs only one request
public record Prediction(
		String gameId,
		int season,
		int week,
		String gameType,
		OffsetDateTime kickoffAt,
		String homeTeamId,
		String awayTeamId,
		// Integer (not int) because scores are NULL until the game is played
		Integer homeScore,
		Integer awayScore,
		String modelVersion,
		double homeWinProb,
		OffsetDateTime createdAt) {
}
