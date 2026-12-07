---
type: Reference
title: Market data providers and symbol availability
description: Which report series TradingView and Alpaca can supply, how unavailable series are handled, and provider-specific data treatment.
tags: [data, providers, alpaca, tradingview, methodology]
status: draft
generated:
  by: codex/market-report-poc
  at: "2026-12-07T10:04:52Z"
market_report:
  providers: [tradingview, alpaca]
  default_provider: auto
  substitution_policy: label_and_keep_original_provider
  implementation_status: report_and_custom_breadth
sources:
  - id: alpaca-asset-lookup
    resource: Alpaca MCP get_asset and get_stock_bars, consulted 2026-10-26
    title: Alpaca asset lookups for MMOH, MMOF, and NEM; SPY daily bars
  - id: alpaca-bars-api
    resource: https://docs.alpaca.markets/reference/stockbars
    title: Alpaca Market Data historical stock bars endpoint
  - id: gdx-holdings
    resource: /sectors/gdx.md
    title: GDX holdings snapshot dated 2026-10-22
---
# Providers

| Provider | Symbols | Coverage | Credentials |
|---|---|---|---|
| TradingView | Exchange-qualified, e.g. `NYSE:NEM`, `INDEX:MMOH` | Global listings and TradingView-calculated indices | `TRADINGVIEW_MCP_TOKEN` |
| Alpaca | Plain US tickers, e.g. `NEM` | US-listed stocks and ETFs | `APCA_API_KEY_ID`, `APCA_API_SECRET_KEY` |

Because the symbol formats differ, both providers' files can share a
download-date folder without colliding. Reads choose a provider explicitly;
a batch never combines providers, feeds, or adjustment settings.

# Confirmed availability

- `INDEX:MMOH` and `INDEX:MMOF` are TradingView-only. Alpaca asset lookups for
  `MMOH` and `MMOF` returned "asset not found" on 2026-10-26.[^alpaca-asset-lookup]
- `NEM` resolved to the NYSE-listed Newmont asset, and SPY daily bars were
  returned, timestamped at 04:00 UTC (New York midnight).[^alpaca-asset-lookup]

# Current provider policy

Alpaca supplies supported US-listed stock and ETF bars: SPY, theme members,
Market Leaders, all ratio legs and the US-listed GDX subset. Fetch these in
batches and persist through the bar store. No automatic TradingView fallback
is allowed for missing Alpaca stock data. Foreign stock listings are not report
inputs. The fixed US subset and global GDX portfolio are different universes.[^gdx-holdings]

TradingView calls are reserved for MMOH/MMOF, VIX and the existing US S&P/Nasdaq
continuous futures, which have no Alpaca stock-bar equivalent. Normal auto runs
request at most these five symbols, reusing current Stockholm-day files. A
provider failure stops further exception calls; do not loop through cooldowns.
Stored series retain their provider, download date and stale-data notices.

# Report behavior

- Default `--provider auto` downloads stock/ETF bars with Alpaca and refreshes the
  small TradingView exception set. `--provider tradingview` is a compatibility
  alias for this mixed routing; it never downloads stocks there.
- `--provider alpaca` downloads US stocks/ETFs and reads stored TradingView
  exceptions without making TradingView calls.
- `--provider snapshot` is offline. For stock-derived sections, it prefers
  stored Alpaca SPY and its matching batch; legacy TradingView stock histories
  remain readable when no Alpaca SPY batch exists. Providers are never spliced
  within a ratio or basket. Explicit `--snapshot`/`--download-date` imply an
  offline run unless another provider is selected.
- Alpaca downloads use the existing paginated/batched bar utility; missing stocks
  are recorded, not silently replaced with a different provider. Credentials are
  `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` in the process environment.
- Earnings downloads and cached earnings analysis are currently disabled. Both
  earnings report entries remain visible with **Currently disabled**. Existing
  cache files are preserved. Re-enabling requires an explicit user request.
- Daily reports reuse saved weekly GDX breadth. Only `--weekly` recalculates its
  US-listed subset; see [GDX breadth](/references/gdx-breadth.md).

# Data treatment

Alpaca bars are requested with `adjustment=split` by default so SMAs are
not distorted by splits. The repository has not recorded TradingView's
adjustment policy for MCP downloads, so Alpaca and TradingView closes are
not assumed to be equivalent.
The free `iex` feed reports IEX trades only, so its close and volume can
differ from the consolidated close. Use `--alpaca-feed sip` for research
that compares with TradingView or official closes.[^alpaca-bars-api]
Feed and adjustment are stored with every file and in derived snapshots.

# TODOs

- [ ] Verify each plain-label GDX constituent on Alpaca before relying on Alpaca GDX breadth.
  - Record any plain label that Alpaca does not resolve, or resolves to a different issuer.
- [ ] Compare Alpaca `sip` and `iex` closes with TradingView for a sample of shared symbols.
  - Report the date range, symbols, and largest close differences.

[^alpaca-asset-lookup]: Lookups through the connected Alpaca MCP tool in chat, 2026-10-26.
[^alpaca-bars-api]: Alpaca's documented `feed` and `adjustment` parameters for historical stock bars.
[^gdx-holdings]: Issuer ticker labels in the GDX holdings snapshot dated 2026-10-22; classification by label suffix.
