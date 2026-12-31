import { error } from '@sveltejs/kit';
import { API_URL } from '$app/env/private';
import type { Prediction, PredictionWeek, WeekAccuracy } from '#lib';
import type { PageServerLoad } from './$types';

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

	// Asked for after the predictions, because "this week" is only known once they arrive
	const accuracy = predictions[0] ? await loadAccuracy(predictions[0]) : null;
	return { predictions, weeks, accuracy };

	async function loadAccuracy(game: Prediction): Promise<WeekAccuracy> {
		const query = new URLSearchParams({ season: `${game.season}`, week: `${game.week}` });
		const response = await fetch(`${API_URL}/predictions/accuracy?${query}`);
		if (!response.ok) {
			error(502, 'Could not load accuracy from the API');
		}
		return response.json();
	}
};
