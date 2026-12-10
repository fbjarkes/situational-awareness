---
type: Metric
title: S&P 500 versus small caps price ratio
description: SPY divided by IWM as a descriptive relative-leadership study.
tags: [breadth, relative-strength, SPY, IWM]
status: draft
generated:
  by: codex
  at: "2026-12-10T11:39:55Z"
sources:
  - id: iwm-issuer
    resource: https://www.ishares.com/us/products/239710/ishares-russell-2000-etf
    title: Official IWM fund overview
  - id: small-cap-leadership-commentary
    resource: https://www.nasdaq.com/articles/june-second-quarter-2026-review-and-outlook
    title: Nasdaq market review discussing small caps and broadening participation
market_report:
  section: ratios
  implementation_status: metrics_available
  evidence_status: descriptive
  enabled: false
---
# Definition

IWM provides exposure to US small-cap stocks through the Russell 2000 Index.[^iwm-issuer]
[SPY](/index/spy.md) represents the S&P 500. Calculate `SPY close / IWM close`
for matching US sessions, using TradingView `AMEX:SPY` and `AMEX:IWM`.

# Interpretation

Monthly small-cap leadership alongside gains in both indexes is consistent
with a rally broadening beyond large caps. Small-cap lag during an S&P 500
rally points to leadership tilted toward larger companies.[^small-cap-leadership-commentary]

A rising ratio means the S&P 500 outperforms Russell 2000 small caps on a price basis;
a falling ratio means the reverse. Both funds may still rise or fall together.
Rising SPY/IWM indicates large-cap leadership, not expanding small-cap participation. This is descriptive context, not a validated trading signal.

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

[^iwm-issuer]: Official issuer fund overview, consulted 2026-11-04.
[^small-cap-leadership-commentary]: Nasdaq market review, consulted 2026-12-10.

# Chart window configuration

`RATIO_LOOKBACK_MONTHS=36` in the project `.env` sets a three-year chart window.
Process environment overrides the file; `--ratio-lookback MONTHS` overrides both.
The setting is independent of the other report charts. Fresh Alpaca runs
request enough history; stored runs flag incomplete histories without downloading.

# Research TODOs

- [ ] Study whether large 20-session moves in SPY / IWM precede broader market moves or continued relative leadership.
  - Test the first close when the 20-session ratio change reaches +5% or higher, or -5% or lower, from inside that range. Require aligned sessions and full lookback coverage.
  - Measure SPY price returns and the SPY / IWM ratio change over the next 5, 10, 20, and 50 trading sessions. Compare each direction with unconditional outcomes from the same eligible dates and horizons.
  - Report event counts, mean and median returns, positive frequency, worst interim SPY drawdown, and the worst interim ratio move against the signal direction. Report all events and a non-overlapping sample by horizon.
  - Record the Alpaca download date and input hashes for SPY and IWM, using one batch and split-adjusted prices without dividends. Document missing sessions, incomplete horizons, signal-close execution assumptions, regime clustering, multiple testing, and differences in index composition and changes around small-cap index reconstitution.
