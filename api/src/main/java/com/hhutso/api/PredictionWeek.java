package com.hhutso.api;

// A week that has predictions, for the frontend's week dropdown.
// gameType says whether it's a regular season week (REG) or a playoff round (WC, DIV, CON, SB).
public record PredictionWeek(int season, int week, String gameType) {
}
