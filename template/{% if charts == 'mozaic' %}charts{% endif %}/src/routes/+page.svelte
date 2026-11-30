<!-- Preview page: every chart in every language, with embed codes and downloads. Not meant for readers. -->
<script lang="ts">
	import { onMount } from 'svelte';
	import { replaceState } from '$app/navigation';
	import { embedCode } from '@samizdata/mozaic/embed';
	import { downloadPng, downloadSvg } from '@samizdata/mozaic/export';
	import { mm } from '@samizdata/mozaic/core';
	import type { LocaleCode } from '@samizdata/mozaic/locale';
	import { charts } from '../charts';
	import { config } from '../../mozaic.config';
	import { theme } from '../lib/theme';

	let locale = $state<LocaleCode>(config.locales[0]);
	let width = $state(640);
	let medium = $state<'web' | 'print'>('web');

	// The widths to test at: a small phone, the article column (and `web.png`), a wide page.
	const presets = [
		{ label: 'Phone', width: 320 },
		{ label: 'Column', width: 640 },
		{ label: 'Wide', width: 1000 }
	];
	// Every preset at once, side by side where they fit.
	let all = $state(false);
	const widths = $derived(medium === 'web' && all ? presets.map((p) => p.width) : [width]);
	// The frame the downloads use: the column width when all are shown.
	const exported = $derived(widths.length > 1 ? 640 : width);

	// The width is kept in the URL (#320, #all), so a reload or a shared link shows the same view.
	let restored = $state(false);
	onMount(() => {
		const hash = location.hash.slice(1);
		if (hash === 'all') all = true;
		else if (Number(hash) >= 300 && Number(hash) <= 1000) width = Number(hash);
		restored = true;
	});
	$effect(() => {
		const hash = all ? '#all' : `#${width}`;
		if (restored && medium === 'web' && location.hash !== hash) replaceState(hash, {});
	});

	const figure = (slug: string) =>
		document.querySelector(`[data-chart="${slug}"][data-width="${exported}"] .mz-chart`) as HTMLElement;
	const url = (slug: string) => `${config.baseUrl || '/'}embed/${slug}/${locale}/`;
</script>

<svelte:head><title>{config.title} · preview</title></svelte:head>

<main>
	<h1>{config.title}</h1>
	<p class="meta">Style: <strong>{theme.label}</strong> · Project: <code>{config.project}</code></p>
	<div class="controls">
		<label
			>Language <select bind:value={locale}
				>{#each config.locales as l (l)}<option value={l}>{l}</option>{/each}</select
			></label
		>
		<label
			>Medium <select bind:value={medium}><option value="web">web</option><option value="print">print</option></select
			></label
		>
		{#if medium === 'web'}
			<div class="presets" role="group" aria-label="Width">
				<span>Width</span>
				<div>
					{#each presets as preset (preset.width)}
						<button
							aria-pressed={!all && width === preset.width}
							onclick={() => ((all = false), (width = preset.width))}>{preset.label} {preset.width}</button
						>
					{/each}
					<button aria-pressed={all} onclick={() => (all = true)}>All</button>
				</div>
			</div>
			<label class:disabled={all}
				>Width {width}px <input
					type="range"
					min="300"
					max="1000"
					step="10"
					bind:value={width}
					oninput={() => (all = false)}
				/></label
			>
		{:else}
			<label
				>Print width <select bind:value={width}
					>{#each Object.entries(theme.print.widths) as [name, w] (name)}<option value={Math.round(mm(w))}
							>{name} ({w} mm)</option
						>{/each}</select
				></label
			>
		{/if}
	</div>

	{#each charts as chart (chart.slug)}
		<section>
			<h2>{chart.title(locale)} <a href="embed/{chart.slug}/{locale}/">embed page</a></h2>
			<div class="frames">
				{#each widths as w (w)}
					<div class="frame" style:width="{w}px" data-chart={chart.slug} data-width={w}>
						{#if widths.length > 1}<p class="width">{w}px</p>{/if}
						<chart.component style={theme} {locale} {medium} width={medium === 'print' ? w : undefined} />
					</div>
				{/each}
			</div>
			<div class="actions">
				<button onclick={() => downloadSvg(figure(chart.slug), `${chart.slug}-${locale}.svg`)}>Download SVG</button>
				<button onclick={() => downloadPng(figure(chart.slug), `${chart.slug}-${locale}.png`)}>Download PNG</button>
			</div>
			<textarea readonly rows="3"
				>{embedCode({
					src: url(chart.slug),
					title: chart.title(locale),
					scriptSrc: `${config.baseUrl || '/'}embed.js`
				})}</textarea
			>
		</section>
	{/each}
</main>

<style>
	main {
		/* Room for the widest preset (1000px) plus the frame's padding and border. */
		max-width: 1066px;
		margin: 0 auto;
		padding: 1.5rem 16px 4rem;
		font-family: system-ui, sans-serif;
	}
	.meta {
		color: #555;
	}
	.controls {
		display: flex;
		flex-wrap: wrap;
		gap: 1rem 1.5rem;
		padding: 0.75rem 1rem;
		border: 1px solid #ddd;
		border-radius: 6px;
	}
	label,
	.presets {
		display: flex;
		flex-direction: column;
		font-size: 0.8125rem;
		font-weight: 600;
	}
	.presets > div {
		display: flex;
		margin-top: 2px;
	}
	.presets button {
		padding: 2px 8px;
		border: 1px solid #bbb;
		border-radius: 0;
		background: #fff;
		font: inherit;
		font-weight: 400;
		cursor: pointer;
	}
	.presets button + button {
		border-left: 0;
	}
	.presets button:first-child {
		border-radius: 4px 0 0 4px;
	}
	.presets button:last-child {
		border-radius: 0 4px 4px 0;
	}
	.presets button[aria-pressed='true'] {
		background: #222;
		border-color: #222;
		color: #fff;
	}
	.disabled {
		opacity: 0.5;
	}
	section {
		margin-top: 2.5rem;
	}
	h2 {
		font-size: 1rem;
	}
	h2 a {
		font-size: 0.8125rem;
		font-weight: 400;
	}
	.frames {
		display: flex;
		flex-wrap: wrap;
		align-items: flex-start;
		gap: 16px;
	}
	/* The chart gets exactly the chosen width: padding and border are outside it. */
	.frame {
		max-width: calc(100% - 34px);
		padding: 16px;
		border: 1px solid #ddd;
		border-radius: 6px;
		box-sizing: content-box;
	}
	.width {
		margin: -8px 0 8px;
		font-size: 0.75rem;
		color: #777;
	}
	.actions {
		display: flex;
		gap: 0.5rem;
		margin: 0.5rem 0;
	}
	textarea {
		width: 100%;
		font-family: ui-monospace, monospace;
		font-size: 0.75rem;
	}
</style>
