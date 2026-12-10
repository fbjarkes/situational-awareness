---
type: Metric
title: S&P 500 versus consumer staples price ratio
description: SPY divided by XLP as a descriptive relative-leadership study.
tags: [breadth, relative-strength, SPY, XLP]
status: draft
generated:
  by: codex
  at: "2026-12-10T11:39:55Z"
sources:
  - id: xlp-issuer
    resource: https://www.ssga.com/us/en/intermediary/etfs/state-street-consumer-staples-select-sector-spdr-etf-xlp
    title: Official XLP fund overview
  - id: defensive-sector-commentary
    resource: https://articles.stockcharts.com/article/utilities-staples-health-care-are-defensive-sectors-signaling-market-trouble/
    title: StockCharts analysis of defensive sector relative strength
market_report:
  section: ratios
  implementation_status: metrics_available
  evidence_status: descriptive
  enabled: false
---
# Definition

XLP tracks the Consumer Staples Select Sector Index.[^xlp-issuer]
[SPY](/index/spy.md) represents the S&P 500. Calculate `SPY close / XLP close`
for matching US sessions, using TradingView `AMEX:SPY` and `AMEX:XLP`.

# Interpretation

Monthly staples leadership suggests a more defensive tilt among large caps.
Staples lagging the S&P 500 suggests that tilt is easing. Relative strength in
other defensive sectors can corroborate a broader shift.[^defensive-sector-commentary]

A rising ratio means the S&P 500 outperforms consumer staples on a price basis;
a falling ratio means the reverse. Both funds may still rise or fall together.
Sector composition and weighting differ between the two funds. This is descriptive context, not a validated trading signal.

# Report and provenance

Use the shared `build_price_ratio` function and `ratio_card` renderer, exactly as
for [RSPD/RSPS](/breadth/rspd-rsps.md). Display one chart and one or two sentences,
with the latest paired reading and one-calendar-month change. Use one complete
provider/download batch, preserve missing-session gaps, exclude future observations,
and label provisional intraday values. The ratio is unrebased, excludes dividends,
and level 1 has no special signal meaning. Provider price adjustments can affect
comparisons; this is not dividend-adjusted total-return relative strength.

Archive raw prices through `bar_store.save_bars`; retain download date, fetch time,
provider, observation dates and input hashes in report JSON. Fresh auto/Alpaca runs
fetch both legs through Alpaca, sharing the SPY download across studies. Stored runs load the
latest complete pair; Alpaca requires an archived Alpaca pair or shows unavailable.

[^xlp-issuer]: Official issuer fund overview, consulted 2026-11-04.
[^defensive-sector-commentary]: Practitioner analysis of defensive sectors versus SPY, consulted 2026-12-10.

# Chart window configuration

`RATIO_LOOKBACK_MONTHS=36` in the project `.env` sets a three-year chart window.
Process environment overrides the file; `--ratio-lookback MONTHS` overrides both.
The setting is independent of the other report charts. Fresh Alpaca runs
request enough history; stored runs flag incomplete histories without downloading.

# Research TODOs

- [ ] Study whether large 20-session moves in SPY / XLP precede broader market moves or continued relative leadership.
  - Test the first close when the 20-session ratio change reaches +5% or higher, or -5% or lower, from inside that range. Require aligned sessions and full lookback coverage.
  - Measure SPY price returns and the SPY / XLP ratio change over the next 5, 10, 20, and 50 trading sessions. Compare each direction with unconditional outcomes from the same eligible dates and horizons.
  - Report event counts, mean and median returns, positive frequency, worst interim SPY drawdown, and the worst interim ratio move against the signal direction. Report all events and a non-overlapping sample by horizon.
  - Record the Alpaca download date and input hashes for SPY and XLP, using one batch and split-adjusted prices without dividends. Document missing sessions, incomplete horizons, signal-close execution assumptions, regime clustering, multiple testing, and staples overlap with SPY and changes in sector weights.
