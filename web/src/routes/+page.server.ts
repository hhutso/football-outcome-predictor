import { error } from '@sveltejs/kit';
import { API_URL } from '$app/env/private';
import type { PageServerLoad } from './$types';

// Same fields as Prediction.java; dates arrive from JSON as ISO strings
type Prediction = {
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
	homeScore: number | null;
	awayScore: number | null;
	modelVersion: string;
	homeWinProb: number;
	createdAt: string;
};

// Same fields as PredictionWeek.java
type PredictionWeek = {
	season: number;
	week: number;
	gameType: string;
};

// Runs on the SvelteKit server, so the browser never calls the Java API directly (no CORS needed).
// It runs again whenever the URL's ?season=&week= changes.
export const load: PageServerLoad = async ({ fetch, url }) => {
	const season = url.searchParams.get('season');
	const week = url.searchParams.get('week');

	// A chosen week from the dropdown, otherwise this week's games.
	// URLSearchParams escapes the values, so odd input can't change the API path.
	const predictionsPath =
		season && week
			? `/predictions?${new URLSearchParams({ season, week })}`
			: '/predictions/upcoming';

	// Both requests run at the same time instead of one after the other
	const [predictionsResponse, weeksResponse] = await Promise.all([
		fetch(`${API_URL}${predictionsPath}`),
		fetch(`${API_URL}/predictions/weeks`)
	]);
	if (!predictionsResponse.ok || !weeksResponse.ok) {
		error(502, 'Could not load predictions from the API');
	}

	const predictions: Prediction[] = await predictionsResponse.json();
	const weeks: PredictionWeek[] = await weeksResponse.json();
	return { predictions, weeks };
};
