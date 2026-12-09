---
name: mozaic-chart
description: Build or change a chart in this project's charts/ folder (mozaic). Use when asked to add a chart, change how a chart looks, or chart new data.
---

# Build a mozaic chart

1. **Data.** Find or create the tidy CSV in `charts/data/`. If it does not exist, add a step to
   the project's `etl/` scripts or `docs/` notebook that writes it, and run it.
2. **Form.** Pick the chart from what the data must show: magnitude → bars; change over time →
   lines; parts of a whole → stacked bars (`StackedBarChart`) or a waffle; parts of a whole across groups of different sizes → mosaic (`MosaicChart`); distribution → beeswarm or histogram; where a reader's own value sits in published percentiles ("how do you compare?") → `PercentileChart`; many items on one value (countries by price) → strip (`StripChart`); flows (who went where, from one stage to the next) → Sankey (`SankeyChart`);
   geography → choropleth; the areas several events reached (each quake's strong shaking, each flood), overlaid by date → `FootprintMap`,
   with the areas drawn from point measurements by `contourPoints` (`@samizdata/mozaic/transforms`); two values per item → dumbbell or slope; one item at two dates → arrow plot (`ArrowChart`), or bars
   with a dot for the earlier date (`BarDotChart`) when the latest value matters most; several measures for the same
   items (a price and what a wage buys at it) → bar panels side by side, one per measure (`BarPanelsChart`). One number → no chart.
3. **Files.** Work in `charts/`. Copy `src/charts/example/` to `src/charts/<slug>/`. Edit `data.ts` (import the CSV
   with `?raw`, parse with `csvParse(raw, autoType)`, type the rows), `messages.ts` (title,
   subtitle, alt, notes, source per language) and `Chart.svelte`.
4. **Compose.** If a recipe in `@samizdata/mozaic/recipes` fits (`BarChart`, `ColumnChart`, `LineChart`,
   `ScatterChart`, `ArrowChart`, `BarDotChart`, `BarPanelsChart`, `StackedBarChart`, `MosaicChart`, `PercentileChart`, `StripChart`: a beeswarm of dots or flags, `FootprintMap`, `SankeyChart`: paths through columns, coloured by where they end up), wrap it: pass the data, accessors and strings. A new
   form that other charts could reuse goes into mozaic as a recipe, not into this project.
   Otherwise use `Chart` / `Header` / `Plot` / `Svg` / marks / guides / `Footer` from mozaic.
   Prefer existing marks (`Bars`, `Line`, `Area`, `Points`, `Rects`, `Text`, `GeoPath`, `Treemap`,
   `Waffle`, `Dumbbell`, `Slope`, `Beeswarm`) and annotations (`Callout`, `RefLine`, `RefBand`,
   `Label`). Write raw SVG with `usePlot()` scales only when no mark fits.
5. **Words and labels.** The title states the finding (check every number in it against the data);
   the subtitle gives what is measured, the unit, place and period. Money gets two decimals and
   whole amounts none (`createLocale(locale).money`); nothing shows `.0` or `.00`. The last tick
   label of every value axis carries the unit ("50 lei/m³": `AxisY`/`AxisX` `unit`, or the recipe's
   `unit`, `xUnit`/`yUnit`), and so does every tooltip value. Countries get circular flags (`flag`).
   On strips, beeswarms and scatters, say what the axes mean (`directions`: "Richer countries →")
   or label the quadrants (`ScatterChart` `quadrants`). Label series directly
   (`LineEndLabels colorText`, labels on bars) rather than with a legend, and annotate the values
   and events the headline depends on (`Callout`, `Label`, `RefLine`), in the series colour
   (`color`) where it helps. Bars start at zero.
6. **Register** the chart in `src/charts/index.ts` (slug, title, component, print widths).
7. **Check.** Run `pnpm check`. Open the preview with `pnpm dev` and look at the chart at 320 px
   and 1000 px, in every language and in print; fix overlaps, clipped labels and empty states.
8. **Build.** `pnpm build` must succeed (it writes `../output/charts/build/`); `pnpm export` produces print
   files in `../output/charts/exports/` when needed.

## Embedding

Charts are embedded as iframes (`embed/<slug>/<locale>/` plus `embed.js`); that is the default and works on
any site. Only if the user asks for it, and the publisher's CMS allows scripts in articles, add the optional
web component (`<mozaic-chart project chart locale>`, drawn in a Shadow DOM in the host page): an entry
`src/element.ts` that calls `defineChartElements({ project: config.project, theme, locales: config.locales, charts })`
from `@samizdata/mozaic/embed`, a `vite.element.config.ts` that exports
`defineConfig(elementConfig({ outDir: '../output/charts/build' }))` from `@samizdata/mozaic/vite`, and
`"build": "vite build && vite build -c vite.element.config.ts"`. That writes `element.js` next to `embed.js`;
`elementCode()` writes the snippet; with `image` (the chart's `web.png` from `pnpm export`, uploaded where readers can load it) and `alt`, its fallback shows a picture of the chart where the script doesn't run. It runs the project's code in the publisher's page and needs JavaScript,
so say so, and keep the iframe codes too. Details: the embedding guide in the mozaic docs.
