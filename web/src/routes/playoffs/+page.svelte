<script lang="ts">
	import type { PageProps } from './$types';

	// `data` is whatever load() in +page.server.ts returned
	let { data }: PageProps = $props();

	type Game = (typeof data.games)[number];

	type Column = { conference: string | null; gameType: string; name: string; slots: number };

	// The bracket's columns from left to right: AFC rounds toward the middle, the Super Bowl,
	// then NFC rounds mirrored. gameType is nflverse's name for the round; slots is its game count
	// per conference. The Super Bowl has no conference, because the two conferences meet in it.
	const COLUMNS: Column[] = [
		{ conference: 'AFC', gameType: 'WC', name: 'Wild Card', slots: 3 },
		{ conference: 'AFC', gameType: 'DIV', name: 'Divisional', slots: 2 },
		{ conference: 'AFC', gameType: 'CON', name: 'Championship', slots: 1 },
		{ conference: null, gameType: 'SB', name: 'Super Bowl', slots: 1 },
		{ conference: 'NFC', gameType: 'CON', name: 'Championship', slots: 1 },
		{ conference: 'NFC', gameType: 'DIV', name: 'Divisional', slots: 2 },
		{ conference: 'NFC', gameType: 'WC', name: 'Wild Card', slots: 3 }
	];

	// The column's predicted games (already in kickoff order), then null for each matchup not known yet
	function columnSlots(column: Column): (Game | null)[] {
		const games = data.games.filter(
			(game) =>
				game.gameType === column.gameType &&
				(column.conference === null || game.conference === column.conference)
		);
		return [...games, ...Array(Math.max(0, column.slots - games.length)).fill(null)];
	}
</script>

<header class="top-bar">
	<a href="/">Weekly predictions</a>
</header>

<main class="wide">
	<h1 class="racing">{data.season ?? ''} Playoffs</h1>

	<div class="bracket">
		<!-- Each label spans its conference's three columns; the Super Bowl column between them stays empty -->
		<div class="conference afc racing">AFC</div>
		<div class="conference nfc racing">NFC</div>

		{#each COLUMNS as column (`${column.conference}-${column.gameType}`)}
			<section>
				<h2 class="racing">{column.name}</h2>
				<!-- Keyed by position, because empty slots have no game ID -->
				{#each columnSlots(column) as game, i (i)}
					{#if game}
						{@render matchup(game, Math.round(game.homeWinProb * 100))}
					{:else}
						<div class="slot empty">TBD</div>
					{/if}
				{/each}
			</section>
		{/each}
	</div>
</main>

<!-- Home % is rounded once so the two percentages add up to 100, like on the weekly page -->
{#snippet matchup(game: Game, home: number)}
	<div class="slot">
		{@render teamLine(game.awayTeamId, game.awayScore, 100 - home, game.homeWinProb < 0.5)}
		{@render teamLine(`@ ${game.homeTeamId}`, game.homeScore, home, game.homeWinProb >= 0.5)}
	</div>
{/snippet}

{#snippet teamLine(team: string, score: number | null, percent: number, picked: boolean)}
	<div class={{ team: true, picked }}>
		<span>{team}</span>
		<span class="number">{score ?? ''}</span>
		<span class="number">{percent}%</span>
	</div>
{/snippet}

<style>
	h1 {
		font-size: 1.75rem;
		margin: 0 0 1.5rem;
	}

	h2 {
		font-size: 1.1rem;
		margin: 0 0 0.5rem;
		text-align: center;
	}

	/* Wider than the weekly page, because the bracket has seven columns */
	main.wide {
		max-width: 80rem;
	}

	/* Seven columns; on a narrow screen the bracket scrolls sideways instead of squashing */
	.bracket {
		display: grid;
		grid-template-columns: repeat(7, minmax(9rem, 1fr));
		gap: 1rem;
		overflow-x: auto;
	}

	.conference {
		font-size: 1.4rem;
		text-align: center;
		border-bottom: 1px solid rgb(255 255 255 / 0.4);
	}

	/* Grid lines are numbered from 1, so 1 / 4 covers columns 1–3 and 5 / 8 covers columns 5–7 */
	.afc {
		grid-column: 1 / 4;
	}

	.nfc {
		grid-column: 5 / 8;
	}

	/* space-around spreads a round's slots over the column's height, so later rounds sit
	   between the games that feed them, like a printed bracket */
	section {
		display: flex;
		flex-direction: column;
		justify-content: space-around;
		gap: 0.75rem;
	}

	.slot {
		background: rgb(0 0 0 / 0.45);
		backdrop-filter: blur(6px);
		border-radius: 0.5rem;
		padding: 0.5rem 0.75rem;
		font-size: 0.9rem;
	}

	/* Same height as a filled slot (two team lines), so the bracket doesn't jump when matchups arrive */
	.slot.empty {
		min-height: 2.6rem;
		display: flex;
		align-items: center;
		justify-content: center;
		border: 1px dashed rgb(255 255 255 / 0.4);
		color: rgb(255 255 255 / 0.5);
	}

	.team {
		display: grid;
		grid-template-columns: 1fr 2rem 2.5rem;
		color: rgb(255 255 255 / 0.6);
	}

	.team.picked {
		color: white;
		font-weight: 600;
	}

	.number {
		text-align: right;
	}
</style>
