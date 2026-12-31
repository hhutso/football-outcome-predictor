<script lang="ts">
	import { goto } from '$app/navigation';
	import type { PageProps } from './$types';

	// `data` is whatever load() in +page.server.ts returned
	let { data }: PageProps = $props();

	// $derived recalculates when data changes; every game in the list is from the same week.
	// The value matches one of the dropdown's options, so the dropdown shows the week on screen.
	let first = $derived(data.predictions[0]);
	let shownWeek = $derived(first ? `${first.season}-${first.week}` : '');

	// Playoff rounds show the round (e.g. WC) instead of their week number
	function weekLabel(gameType: string, week: number) {
		return gameType === 'REG' ? `Week ${week}` : gameType;
	}

	// Putting the week in the URL makes load() in +page.server.ts run again for that week,
	// and gives each week a link that works with the back button
	function changeWeek(event: Event & { currentTarget: HTMLSelectElement }) {
		const [season, week] = event.currentTarget.value.split('-');
		goto(`?season=${season}&week=${week}`);
	}

	type Game = (typeof data.predictions)[number];

	// Rounded once here so the away and home percentages always add up to 100
	function homePercent(game: Game) {
		return Math.round(game.homeWinProb * 100);
	}

	// Below this distance two colors look alike on the bar. A starting guess to check by eye,
	// not a measured number; for scale, black to white is about 441.
	const SIMILAR_COLOR_DISTANCE = 80;

	// Straight-line distance between two '#rrggbb' colors, with red, green and blue as the 3 axes
	function colorDistance(a: string, b: string) {
		// Hex digits 1–2 are red, 3–4 green, 5–6 blue
		const differences = [1, 3, 5].map(
			(i) => parseInt(a.slice(i, i + 2), 16) - parseInt(b.slice(i, i + 2), 16)
		);
		return Math.hypot(...differences);
	}

	// The home team keeps its color; the away team switches to its secondary when the two look alike
	function awayBarColor(game: Game) {
		if (
			game.homeColor &&
			game.awayColor &&
			game.awaySecondaryColor &&
			colorDistance(game.homeColor, game.awayColor) < SIMILAR_COLOR_DISTANCE
		) {
			return game.awaySecondaryColor;
		}
		return game.awayColor;
	}

	// A fixed time zone, because the page is rendered on the server, whose zone may differ from the viewer's
	function formatKickoff(kickoffAt: string) {
		return new Date(kickoffAt).toLocaleString('en-US', {
			timeZone: 'America/New_York',
			weekday: 'short',
			hour: 'numeric',
			minute: '2-digit',
			timeZoneName: 'short'
		});
	}
</script>

<header class="top-bar">
	{#if data.weeks.length > 0}
		<!-- value= (not bind:value) because the URL decides the week; the dropdown only changes the URL -->
		<select class="racing" aria-label="Week" value={shownWeek} onchange={changeWeek}>
			{#each data.weeks as w (`${w.season}-${w.week}`)}
				<option value="{w.season}-{w.week}">{weekLabel(w.gameType, w.week)}</option>
			{/each}
		</select>
	{/if}

	{#if data.accuracy}
		{@render accuracyMeter(data.accuracy.correct, data.accuracy.played)}
	{/if}

	<a href="/playoffs">Playoff bracket</a>
</header>

<main>
	{#if data.predictions.length === 0}
		<p>No upcoming games</p>
	{/if}

	<ul>
		{#each data.predictions as game (game.gameId)}
			{@render gameCard(game, homePercent(game))}
		{/each}
	</ul>
</main>

<!-- Recalculated by the API on every page load, so it fills in as the week's scores are saved -->
{#snippet accuracyMeter(correct: number, played: number)}
	<div class="accuracy">
		{#if played === 0}
			No games played yet
		{:else}
			<span>{correct} / {played} correct ({Math.round((correct / played) * 100)}%)</span>
			<div class="meter">
				<div class="meter-fill" style:width="{(correct / played) * 100}%"></div>
			</div>
		{/if}
	</div>
{/snippet}

<!-- A snippet is a reusable chunk of markup; here it lets home % be computed once per game -->
{#snippet gameCard(game: Game, home: number)}
	<li class="card">
		<h2 class="racing">{game.awayTeamId} vs. {game.homeTeamId}</h2>
		<div class="kickoff">
			{game.homeScore !== null ? 'Final' : formatKickoff(game.kickoffAt)}
		</div>

		<!-- Each class in the object is added only when its value is true -->
		<!-- Picks use the exact probability, like the API's accuracy count, not the rounded % -->
		<div class={{ team: true, picked: game.homeWinProb < 0.5 }}>
			<span>{game.awayTeamId}</span>
			<span class="score">{game.awayScore ?? ''}</span>
			<span class="percent">{100 - home}%</span>
		</div>
		<div class={{ team: true, picked: game.homeWinProb >= 0.5 }}>
			<span>@ {game.homeTeamId}</span>
			<span class="score">{game.homeScore ?? ''}</span>
			<span class="percent">{home}%</span>
		</div>

		<!-- The bar's away part is as wide as the away team's win chance.
		     A null color leaves out the style, so the CSS placeholder color shows instead. -->
		<div class="bar" style:background={game.homeColor}>
			<div class="away" style:width="{100 - home}%" style:background={awayBarColor(game)}></div>
		</div>
	</li>
{/snippet}

<style>
	select {
		font-size: 1.5rem;
		color: white;
		background: transparent;
		border: none;
		cursor: pointer;
	}

	/* The opened list uses the option's own background, so white text needs a dark one */
	option {
		background: #111827;
	}

	h2 {
		font-size: 1.2rem;
		margin: 0 0 0.25rem;
	}

	/* margin-left: auto pushes the meter (and the link after it) to the right end of the bar */
	.accuracy {
		margin-left: auto;
		display: flex;
		align-items: center;
		gap: 0.75rem;
		font-size: 0.9rem;
	}

	.meter {
		width: 8rem;
		height: 0.5rem;
		border-radius: 999px;
		background: rgb(255 255 255 / 0.2);
		overflow: hidden;
	}

	.meter-fill {
		height: 100%;
		background: #22c55e;
	}

	/* As many 14rem-wide columns as fit: 4 on a laptop, fewer on a phone */
	ul {
		list-style: none;
		padding: 0;
		margin-top: 2rem;
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr));
		gap: 1.5rem;
	}

	/* See-through card that blurs the photo behind it; the wide shadow softens the edges */
	.card {
		background: rgb(0 0 0 / 0.45);
		backdrop-filter: blur(6px);
		border-radius: 0.75rem;
		padding: 1rem;
		box-shadow: 0 0 1.5rem rgb(0 0 0 / 0.6);
	}

	.kickoff {
		font-size: 0.8rem;
		color: rgb(255 255 255 / 0.6);
		margin-bottom: 0.5rem;
	}

	.team {
		display: grid;
		grid-template-columns: 1fr 3rem 3rem;
		padding: 0.15rem 0;
		color: rgb(255 255 255 / 0.6);
	}

	.team.picked {
		color: white;
		font-weight: 600;
	}

	.score,
	.percent {
		text-align: right;
	}

	/* Placeholder colors, used only when a team has no color saved */
	.bar {
		height: 0.6rem;
		margin-top: 0.6rem;
		border: 1px solid rgb(255 255 255 / 0.5);
		border-radius: 999px;
		background: #1d4ed8;
		overflow: hidden;
	}

	.away {
		height: 100%;
		background: #9ca3af;
	}
</style>
