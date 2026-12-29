# PixFlow Analytics (Evidence.dev edition)

Data Analyst portfolio project: product and financial dashboards for two fictional companies of a payments/crypto fintech group, **PixFlow** and **NovaPay Finance**. The pages and content match the [Streamlit edition](https://github.com/lucasboliv-coder/pix-analytics-portfolio); this one is a static site built with Evidence.dev.

## Pages

| Page | What it shows |
|---|---|
| Home | Author, dataset overview, links to the dashboards |
| Users & Ticket | Active-user growth, sign-up → KYC funnel, average ticket by direction |
| PIX Traded | Fiat volume, rail mix and take rates, weekday pattern, status and value × fee |
| Blockchain | On-chain and bridge activity by symbol, year over year, status and fees |
| Financial Projections | Revenue, costs and clients for both companies through 2029, 3 scenarios |

Each product page opens with a block of **real data** (monthly aggregates only; counts and amounts masked, growth rates, shares and conversion rates kept real), followed by a **synthetic** transaction-level history (fixed seed) that reacts to the filters. Financial Projections uses real models with fictional names and per-company masked figures.

## Stack

- **Evidence.dev** (SvelteKit, static build), **DuckDB-WASM** in the browser, **ECharts** via a themed wrapper (`components/PfChart.svelte`)
- **Python** to export the data (`scripts/export_data.py`) and to generate the pages from templates (`scripts/build_pages.py`, `scripts/build_fin.py`), so every static text matches the Streamlit edition word for word
- The SQL behind each page is listed at the end of the page ("Behind this page")

## Run locally

```bash
npm install
npm run sources
npm run dev
```

Production build: `npm run sources && npm run build` (output in `build/`).
