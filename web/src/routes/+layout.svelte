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
