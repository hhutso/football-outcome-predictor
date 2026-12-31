import { defineEnvVars } from '@sveltejs/kit/env';

// SvelteKit 3 only exposes environment variables that are declared here
export const variables = defineEnvVars({
	API_URL: {
		description: 'Base URL of the Java API',
		schema: (value) => value || 'http://localhost:8080'
	}
});
