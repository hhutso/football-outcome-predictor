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
		// Hex primary colors such as "#241773"; null until load.py has saved them
		String homeColor,
		String awayColor,
		// The frontend uses this when the away color looks too much like the home color
		String awaySecondaryColor,
		// The home team's conference ("AFC" or "NFC"); both teams share it in every playoff game but the Super Bowl
		String conference,
		// Integer (not int) because scores are NULL until the game is played
		Integer homeScore,
		Integer awayScore,
		String modelVersion,
		double homeWinProb,
		OffsetDateTime createdAt) {
}
