// Types shared by the pages, imported through the `#lib` alias.

// Same fields as Prediction.java; dates arrive from JSON as ISO strings
export type Prediction = {
	gameId: string;
	season: number;
	week: number;
	gameType: string;
	kickoffAt: string;
	homeTeamId: string;
	awayTeamId: string;
	homeColor: string | null;
	awayColor: string | null;
	awaySecondaryColor: string | null;
	conference: string;
	homeScore: number | null;
	awayScore: number | null;
	modelVersion: string;
	homeWinProb: number;
	createdAt: string;
};

// Same fields as PredictionWeek.java
export type PredictionWeek = {
	season: number;
	week: number;
	gameType: string;
};

// Same fields as WeekAccuracy.java
export type WeekAccuracy = {
	correct: number;
	played: number;
};
