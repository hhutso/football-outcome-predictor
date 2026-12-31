import { error } from '@sveltejs/kit';
import { API_URL } from '$app/env/private';
import type { Prediction, PredictionWeek } from '#lib';
import type { PageServerLoad } from './$types';

// Loads the playoff predictions of the newest season that has any predictions
export const load: PageServerLoad = async ({ fetch }) => {
	const weeksResponse = await fetch(`${API_URL}/predictions/weeks`);
	if (!weeksResponse.ok) {
		error(502, 'Could not load predictions from the API');
	}
	const weeks: PredictionWeek[] = await weeksResponse.json();

	// Weeks come oldest first, so the last one is from the newest season
	const season = weeks.at(-1)?.season ?? null;
	if (season === null) {
		return { season, games: [] };
	}

	const response = await fetch(
		`${API_URL}/predictions?${new URLSearchParams({ season: `${season}` })}`
	);
	if (!response.ok) {
		error(502, 'Could not load predictions from the API');
	}
	const predictions: Prediction[] = await response.json();

	// Regular season games are REG; every other game type is a playoff round
	return { season, games: predictions.filter((game) => game.gameType !== 'REG') };
};
