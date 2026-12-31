<script lang="ts">
	import favicon from '#lib/assets/favicon.svg';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
	<!-- display=swap shows a fallback font until Racing Sans One has loaded, so text never stays blank -->
	<link
		rel="stylesheet"
		href="https://fonts.googleapis.com/css2?family=Racing+Sans+One&display=swap"
	/>
</svelte:head>

{@render children()}

<!-- :global because these styles are shared by every page, not just this file's markup -->
<style>
	/* The dark gradient sits on top of the photo so white text stays readable */
	:global(body) {
		margin: 0;
		min-height: 100vh;
		background:
			linear-gradient(rgb(0 0 0 / 0.55), rgb(0 0 0 / 0.55)),
			url('/raiders.png') center / cover fixed;
		color: white;
		font-family: system-ui, sans-serif;
	}

	/* Full-width bar that stays at the top while the page scrolls */
	:global(.top-bar) {
		position: sticky;
		top: 0;
		z-index: 1;
		display: flex;
		align-items: center;
		gap: 1.5rem;
		padding: 0.5rem 1.5rem;
		background: rgb(0 0 0 / 0.7);
		backdrop-filter: blur(6px);
	}

	:global(.top-bar a) {
		color: white;
	}

	/* Racing Sans One comes from Google Fonts (linked above); Impact is the fallback */
	:global(.racing) {
		font-family: 'Racing Sans One', Impact, sans-serif;
		font-weight: normal;
		letter-spacing: 0.02em;
	}

	:global(main) {
		max-width: 64rem;
		margin: 0 auto;
		padding: 1.5rem 1rem;
	}
</style>
