---
type: Metric
title: Consumer discretionary versus staples price ratio
description: RSPD divided by RSPS as a descriptive equal-weight sector-leadership study in Ratios.
tags: [breadth, relative-strength, RSPD, RSPS, sectors]
status: draft
generated:
  by: codex
  at: "2026-12-10T11:37:20Z"
sources:
  - id: rspd-issuer
    resource: https://www.invesco.com/us-rest/contentdetail?contentId=1e0c7c23dbd92610VgnVCM1000006e36b50aRCRD&dnsName=us
    title: Invesco RSPD fund factsheet
  - id: rsps-issuer
    resource: https://www.invesco.com/content/dam/invesco/us/en/product-documents/etf/fact-sheet/rsps-invesco-s-p-500-equal-weight-consumer-staples-etf-us.pdf
    title: Invesco RSPS fund factsheet
  - id: sector-leadership-commentary
    resource: https://www.allstarcharts.com/2025-04-16/defense-holds-strong
    title: All Star Charts commentary on RSPD versus RSPS
market_report:
  section: ratios
  implementation_status: metrics_available
  evidence_status: descriptive
  enabled: false
---
# Definition

RSPD is the Invesco S&P 500 Equal Weight Consumer Discretionary ETF.[^rspd-issuer]
RSPS is the Invesco S&P 500 Equal Weight Consumer Staples ETF.[^rsps-issuer]
The ratio is `RSPD close / RSPS close` for matching US trading sessions.
Use TradingView `AMEX:RSPD` and `AMEX:RSPS` (US funds, not a same-ticker overseas
product). Read a complete pair from one download date and provider; do not
forward-fill missing dates or divide by zero. Preserve gaps in the chart.

# Interpretation

Month-over-month staples leadership suggests a more defensive tilt among
consumer stocks. Discretionary leadership suggests stronger appetite for
economically sensitive consumer stocks.[^sector-leadership-commentary]

A rising ratio means discretionary has outperformed staples on a price basis;
a falling ratio means the opposite. Both funds can rise or fall together.
This describes relative cyclical-versus-defensive leadership, not a count of
participating stocks, and the raw ratio's level 1 is not a signal threshold.
The chart is displayed in the separate Ratios section; MMOH/MMOF remain in
Market Breadth because they measure stock participation. No predictive or contrarian trading rule is validated.

# Report and provenance

Display one chart and one or two interpretation sentences. The chart uses the
ratio-specific lookback (default 36 calendar months), with latest paired close and one-calendar-month ratio change
when available (last paired session on/before the anniversary). Exclude future
observations relative to the report date; label intraday observations.
Prices are provider-adjusted price closes and exclude dividend total returns;
different distributions can affect comparisons. Preserve raw OHLCV through
`situational_awareness.bar_store.save_bars` and retain input hashes, provider,
fetch time, download date, and latest common observation date in report JSON.
Stored runs use the latest complete paired batch. New stock/ETF downloads use Alpaca, including both ratio legs. TradingView
stock histories remain readable as legacy offline inputs only. Missing Alpaca
legs remain unavailable; do not download them through TradingView.

[^rspd-issuer]: Invesco RSPD factsheet, consulted 2026-11-04; equal-weight S&P 500 consumer discretionary sector exposure and quarterly rebalancing.
[^rsps-issuer]: Invesco RSPS factsheet, consulted 2026-11-04; equal-weight S&P 500 consumer staples sector exposure and quarterly rebalancing.
[^sector-leadership-commentary]: Practitioner interpretation of the equal-weight ratio, consulted 2026-12-10.

# Chart window configuration

`RATIO_LOOKBACK_MONTHS=36` in the project `.env` sets a three-year chart window.
Process environment overrides the file; `--ratio-lookback MONTHS` overrides both.
The setting is independent of the other report charts. Fresh Alpaca runs
request enough history; stored runs flag incomplete histories without downloading.

# Research TODOs

- [ ] Study whether large 20-session moves in RSPD / RSPS precede broader market moves or continued relative leadership.
  - Test the first close when the 20-session ratio change reaches +5% or higher, or -5% or lower, from inside that range. Require aligned sessions and full lookback coverage.
  - Measure SPY price returns and the RSPD / RSPS ratio change over the next 5, 10, 20, and 50 trading sessions. Compare each direction with unconditional outcomes from the same eligible dates and horizons.
  - Report event counts, mean and median returns, positive frequency, worst interim SPY drawdown, and the worst interim ratio move against the signal direction. Report all events and a non-overlapping sample by horizon.
  - Record the Alpaca download date and input hashes for RSPD, RSPS, and SPY, using one batch and split-adjusted prices without dividends. Document missing sessions, incomplete horizons, signal-close execution assumptions, regime clustering, multiple testing, and sector concentration and changes in equal-weight index composition.
