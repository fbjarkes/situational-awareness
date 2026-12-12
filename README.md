# Daily market situational awareness

Python + uv proof of concept, starting with TradingView `INDEX:MMOH` and
`INDEX:MMOF`. Generates a standalone HTML report with an embedded SVG chart,
a JSON report containing the plotted observations and metadata, and a terminal
summary. No browser assets or external chart service are required.

## Project layout and commands

```text
src/situational_awareness/  Python package and CLI implementations
tests/                     unittest test suite
knowledge/                 OKF knowledge bundle
data/                      Downloaded/derived data and caches (Git-ignored)
reports/                   Generated reports (Git-ignored)
pyproject.toml              Package metadata, dependencies and commands
uv.lock                    Locked dependency versions
```

```powershell
uv sync --locked
uv run market-report --help
uv run market-report --provider auto
uv run --locked python -m unittest discover -s tests -v
```

Other commands: `uv run custom-breadth`, `uv run breadth-study`, `uv run earnings`,
and `uv run cot`. These replace the previous root-level `.py` scripts; CLI
arguments stay the same. Reusable imports now start with `situational_awareness`,
for example `from situational_awareness.earnings import download_earnings`.

uv installs the package in editable mode from `src/`. Default data, reports and
knowledge paths resolve to this checkout, independently of the command's current
working directory. Set `SITUATIONAL_AWARENESS_HOME` to use another workspace
(required when installing a wheel separately from the checkout). Explicit CLI
path arguments retain their normal meaning. Build distributions with `uv build`.

## Reusable research price statistics

`src/situational_awareness/price_stats.py` accepts price sequences ordered oldest to newest, independent
of symbol or provider. Load histories through `bar_store.load_bars` and select
the intended price field and session cutoff before passing arrays.

```python
from situational_awareness.price_stats import kma_compression, new_52w_high, days_since_52w_high

kma_compression(closes)        # SMA periods 5, 10, 20, 50, 100, 150, 200
new_52w_high(highs)            # strict daily-high breakout
days_since_52w_high(closes)    # sessions since a strict closing-high breakout
```

- KMA compression: `100 * (max(key_SMAs) - min(key_SMAs)) / latest_close`.
  All SMAs include the latest close. Lower values mean tighter compression;
  this is a project formula, with no signal threshold implied. Requires 200
  closes by default; custom distinct periods can be supplied.
- New 52-week high: latest price strictly exceeds the preceding 252 observations
  (253 prices required). `period` can override the trading-session approximation;
  ties are not new highs. Use the same price field throughout an analysis.
- Days since 52-week high: zero on a new-high event, otherwise sessions since the
  most recent fully warmed-up event in the supplied history. It does not measure
  the age of the maximum in today's trailing window. Ties do not reset it.

Insufficient warmup returns `None`; days-since also returns `None` when no valid
event exists in the supplied history. These functions count supplied observations,
so callers must handle missing sessions, adjustments, and provisional bars explicitly.
They do not download data or add report signals.

## Market leaders

Market Leaders ranks unique US-listed stocks across core and extended theme
memberships against SPY. The score combines 1W, 1M, 3M, and 6M price-ratio
returns (20% each) with distance below the trailing 252-session closing high
(20%; zero at the high and negative below it), configured in `knowledge/market-leaders.md`.
The table shows the top ten, all four return components, and distance from the high.
A full 252-session price history is required; the composite is expressed in points. Stocks missing any required
history are excluded with reasons in report JSON and the methodology panel.
Stored runs do not fetch missing extended candidates; live Alpaca-first runs
include them in downloads. Fund exposures are excluded; mapped US-listed GDX
holdings are included. The score is descriptive, not a percentile or trading rule.

## Report section template

The Themes section includes a compact **1W, 1M, 3M, 6M, 12M** return table.
It compounds equal-weight daily constituent returns, rebalancing every session,
using each OKF theme's fixed current core universe. Optional extensions and
crypto funds are excluded, and overlapping subtheme rows are deduplicated.
Gold miners uses US-listed holdings resolved by `data/gdx-symbol-map.json`.
Without that map its universe is unavailable. All figures are USD price returns,
excluding dividends; daily rebalancing assumes no transaction costs.

1W means five trading sessions. Months use calendar anniversaries and the last
SPY session on or before the anniversary. Each member must have every required
session; unavailable universes, recent listings, and missing bars produce N/A.
All rows share one observation date and download batch/provider. The report JSON
records member lists, start dates, reasons, raw-file hashes, and knowledge hashes.
The Themes methodology panel explains these assumptions and coverage.

A separate **Theme relative strength** table ranks themes by 10-session RS
versus SPY, with 5D, 10D, 1M, 3M, 6M, and 12M columns. RS is the percentage
change in the theme/SPY price ratio: `100 * ((1 + theme_return) /
(1 + SPY_return) - 1)`, using fractional returns. Positive values outperform
SPY. A common benchmark makes rankings comparable between themes within each
column; all inputs come from the same archived batch.

Snapshot runs read archived data; live report runs also download the
configured core theme symbols, retaining at least 430 calendar days. Alpaca report
runs refresh the stock universe through Alpaca and read that saved batch; missing
theme data is shown as N/A. TradingView stock prices are never substituted.
The calculations are reusable through `theme_returns.basket_returns` and
`theme_returns.build_theme_returns`. They do not enable an RS/trading signal.

The S&P 500 section also includes the Cboe VIX spot index from TradingView.
Its `Day low` metric is the longest trailing span where the latest observation
is strictly lower than all earlier closes in that span, including the latest
observation. It returns 0 on a higher/equal close, and 365 for a strict low
across 365 observations. The report defaults to a 365-session cap; change it
with `--vix-period`. Intraday VIX readings and their metrics are provisional.

```python
from situational_awareness.price_utils import lowest_close

lowest_close("CBOE:VIX", 365, as_of="2026-10-26")
```

This convenience function reads the dated bar store without downloading.
For existing price arrays, use `price_stats.lowest_close_period(closes, period)`.
VIX methodology and metric details are in [the knowledge concept](knowledge/index/vix.md).

The HTML briefing opens on an overview with cards for Market Breadth,
S&P 500, and Themes. Select a card or menu item to open just that section;
All sections returns to the overview. URLs support direct section links,
and browser Back/Forward preserves navigation. GDX lives under Gold miners.
Unimplemented coverage is labeled Planned. On mobile the navigator becomes
a compact top menu and charts use a narrower layout with readable axis labels.

The header shows source-symbol counts, symbols downloaded during this run,
GDX coverage, data-warning counts, and the selected download batch. Stored-data
runs show zero downloads; historical symbol coverage is not counted as a new download.
It also lists open research TODOs from the knowledge bundle as one-sentence
bullets. Completed checkboxes, ordinary TODO sections, and code examples are
excluded; source paths and line numbers are archived in the report JSON.

Each breadth chart uses a fixed 0–100% scale. Observation dates and changes
sit beside the readings; routine availability notes and methodology are
expandable, while data-quality warnings remain visible. The report is a
self-contained HTML file and includes print and reduced-motion styles.

Each datapoint has a heading, one simple chart or table, and a one- or
two-sentence interpretation. Breadth uses one shared MMOH/MMOF line chart;
latest values appear in its legend. Technical provenance stays in JSON.
Material data-quality warnings remain visible in the report.

The S&P 500 section shows an SPY card with distance from the 200- and 50-day
SMAs, consecutive days above or below the 50-day SMA, and consecutive down
days. It reads `AMEX:SPY` from the bar store (or downloads it with a live
provider); without stored SPY history the card says it is unavailable.
Helpers live in `src/situational_awareness/price_stats.py`. Readings are descriptive; the related
studies are Research TODOs in `knowledge/index/spy.md`.

Next planned section: SPDR sector analysis, using a sector table with RS-1,
RS-3, and RS-6 columns for 1-, 3-, and 6-month relative returns. Proposed
calculation: sector ETF return minus SPY return, expressed in percentage
points, with matched observation dates and a consistent adjustment policy.
Positive values indicate outperformance. The sector section is not yet
implemented.

GDX breadth is included from `data/gdx-breadth-us-sma50.json`. It uses only
US-listed holdings, a six-month chart of the percentage above the 50-day SMA,
coverage, and a concise participation summary. Both report editions show its
Weekly badge and last datapoint date. Only `--weekly` recalculates the snapshot;
daily editions reuse it. Override the US-only snapshot with `--gdx-breadth PATH`.

## Knowledge library

The version-controlled [knowledge bundle](knowledge/index.md) follows the
[official OKF v0.2 specification](https://github.com/GoogleCloudPlatform/open-knowledge-format/blob/main/SPEC.md).
It contains indicator references, an explicitly unvalidated breadth hypothesis,
and the proposed sector RS methodology. Concept metadata uses YAML frontmatter;
explanations and evidence live in Markdown. The `market_report` extension is
project-specific. The report reads breadth definitions and crossing thresholds
for interpretation and records the knowledge content and hashes in JSON.

## Run

From this directory:

```powershell
uv run market-report --date 2026-10-23
uv run market-report daily --lookback 3 --format html,json
uv run market-report --help
```

uv creates and maintains `.venv` using `pyproject.toml` and `uv.lock`.
Outputs go to `reports/market-report-YYYY-MM-DD.html` and `.json`.
Use `--output PATH` to change the destination. Rerunning a date replaces that
date's outputs. `--lookback` is an integer number of calendar months (default 6).

Offline `--provider snapshot` reads MMOH/MMOF from the latest complete
batch in the per-symbol bar store. It does not fetch new readings.
Use `--download-date 2026-10-25` to pin the batch, or `--snapshot PATH` for a
legacy combined snapshot. Raw data is ignored by Git and must be fetched or
supplied on a new checkout.

## Downloaded bar storage

All new raw downloads use `data/research/day/<download-date>/<symbol>.json`.
Download dates use Stockholm time, independently of the sessions covered.
For example: `data/research/day/2026-10-25/NYSE%3ANEM.json`. The symbol is
percent-encoded so exchange qualifiers and special characters remain safe
on Windows without filename collisions.

Each file contains one symbol's daily history with provider, fetch timestamp,
timeframe, and retrieval ranges. Same-day downloads merge by timestamp,
retaining longer history and the newer retrieved values. `src/situational_awareness/bar_store.py`
provides `save_bars` and `load_bars` for every utility to reuse.
Default reads select the latest batch containing every requested symbol;
they never silently combine different download dates. An explicit incomplete
`--download-date` fails. `--data-root PATH` selects another store root.
The current implementation supports the `day` timeframe.

Existing combined downloads were copied into the dated store while retaining
their original fetch timestamps. Legacy originals are kept locally for recovery.
Derived breadth snapshots and symbol maps remain outside the raw bar store.

## Live providers: Alpaca first

Each market report run prints progress and call totals to stderr and writes a
separate timestamped `market-report-*.log` under the report output directory
(`reports/` by default). Use `--debug` to also see each attempted operation.
Totals include failed attempts and Alpaca pagination. They distinguish
TradingView MCP tool calls from session initialization and tool discovery,
and list CFTC HTTP requests and Tailscale commands separately. Cache hits
consume no calls. Counts cover report operations, excluding transport-level
traffic such as redirects and requests issued by an MCP server internally.

When fetching bars through connected tools before running the CLI, pass
`--alpaca-mcp-calls N` and/or `--tradingview-mcp-calls N` to include those
attempts in the same run log. Logs are per invocation. Compare runs by fetch
day (Stockholm time) when tracking a daily quota, and include usage from
other clients separately.

The default is `--provider auto`. It downloads the complete stock/ETF universe
through Alpaca, with batched/paginated requests, and uses TradingView only for
MMOH, MMOF, VIX, ES1! and NQ1!. These five exception symbols reuse files fetched
on the current Stockholm date unless `--refresh` is explicitly supplied. Stop
at the first TradingView failure; no retry loop spends quota on cooldowns.

```powershell
uv run market-report
uv run market-report --provider alpaca
uv run market-report --provider snapshot --download-date 2026-12-06
```

Set `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` for the Alpaca HTTP downloader.
`--alpaca-feed iex` is the default; `sip` needs the appropriate data entitlement.
IEX prices and volume can differ from consolidated SIP observations. Bars are
split-adjusted; feed, adjustment and fetch metadata stay with the raw files.

`--provider alpaca` refreshes all report stocks/ETFs but makes no TradingView
calls, reusing saved exception data. `--provider snapshot` makes no downloads;
explicit `--snapshot` or `--download-date` also select offline mode by default.
Stock-derived sections prefer a stored Alpaca batch; legacy TradingView stock
histories remain readable offline and are labelled with their original provider.
Missing stock data is never fetched through TradingView automatically.

`--provider tradingview` remains a compatibility alias for `auto`, rather than
an instruction to download the stock universe there. The sparse TradingView
HTTP path uses `--mcp-url` / `TRADINGVIEW_MCP_URL` and `TRADINGVIEW_MCP_TOKEN` where
required by the endpoint. If direct authentication fails, existing exception
histories remain visible with availability notes; no stock fallback is attempted.
See [provider policy](knowledge/references/data-providers.md) and AGENTS.md.

## Dates and interpretation

- `--date YYYY-MM-DD` means observations at or before that date. Default:
  today's date in Stockholm; the latest available prior observation is shown.
- Today's bar is included when the provider has one, so a run during the last
  hour of trading reports current values. A bar dated on the fetch day and
  fetched before 16:00 ET is labelled `intraday HH:MM ET`; changes then compare
  it with the previous close. Use `--close-only` to report previous closes only.
  No exchange holiday/session calendar is used.
- Indicators may come from different dates, e.g. yesterday's MMOF close next to
  today's intraday reading for another series. That is allowed: every value
  shows its own `as of` label, and the report adds a note saying which reading
  is from when. Missing history and observations more than three calendar days
  old are flagged as warnings.
- Live runs for today always fetch fresh data; the cache only serves past dates.
  Whether TradingView updates a given breadth index during the session is not
  yet verified. If it only updates after the close, today's run shows the
  previous close and labels it as such.
- Daily and five-session changes are absolute index-point differences from
  the preceding available observations, not percentage changes.
- Historical reports filter today's available data by observation date;
  they cannot recreate old provider revisions or past publication timestamps.
- The chart uses a shared, automatically fitted scale. Definitions, units,
  interpretation thresholds, and a neutral 50 line are deliberately pending
  verification; the narrative currently describes direction only.

## Scheduling

Once standalone authentication works, the CLI is suitable for a scheduler.
No scheduled task is installed by this PoC.

Windows Task Scheduler example (daily at 07:00 Stockholm local time):

- Program: full path returned by `Get-Command uv`.
- Arguments: `run --project "C:\projects\situational-awareness" market-report --provider auto`
- Start in: `C:\projects\situational-awareness` (replace with your checkout path).
- Configure authentication in the scheduler account's environment. Do not put
  the token in command arguments. Capture failures with your scheduler's logs.

Equivalent cron example on a machine whose scheduler timezone is Stockholm
(replace the paths; provision the token in the execution environment):

```cron
0 7 * * * cd /path/to/situational-awareness && /path/to/uv run market-report --provider auto >> market-report.log 2>&1
```

## Custom constituent breadth

The reusable `calculate_breadth` function in `src/situational_awareness/breadth.py` accepts a list of
symbols and `{symbol: {"YYYY-MM-DD": close}}` histories. It calculates daily
equal-weight participation above/below/equal to an N-observation simple moving
average (including the current close). Date filters preserve prior warmup data.

```python
from situational_awareness.breadth import calculate_breadth

snapshot = calculate_breadth(
    symbols, prices, window=50,
    start="2020-01-01", end="2026-10-23",
    name="CUSTOM:GDX-SMA50", universe_as_of="2026-10-22",
)
```

CLI using archived daily bar files:

```powershell
uv run custom-breadth --symbols NYSE:NEM NYSE:AEM --ma 50 --download-date 2026-10-25 --output data/custom-breadth.json
```

The two-stock example demonstrates syntax. For the report's complete US-listed
GDX subset, use `uv run market-report --weekly`. This uses the issuer holdings
and local symbol map, filters out foreign listings, and writes the weekly cache.
The map, raw histories, and derived snapshots stay under ignored `data/`.

For new US stock/ETF downloads use `--alpaca`; do not use the TradingView MCP
path for these supported symbols. Raw bars are archived automatically. `--end` limits the last included date; use the latest
completed session to avoid forming bars. `--start` limits output dates, not
downloaded warmup. Without dates, all available supplied/downloaded history is used.

The output has the existing snapshot shape (`provider`, `series`, and bars
with `t`/`c`), with `c` equal to percentage above the SMA. Extra per-day fields
give above/below/equal counts, unavailable count, and coverage. Other OHLCV
fields are null. Missing prices are not forward-filled; the denominator is
eligible securities on each date. `--min-coverage 1` requires full-universe
coverage; the default allows any nonzero coverage. Before enough history
exists, percentages are null. Coverage is important for comparisons across time.

`--input PATH` remains available for a legacy combined snapshot.
This is a fixed-current-universe history, not historical GDX membership.
The report includes the GDX custom snapshot alongside MMOH/MMOF.
See the [methodology](knowledge/references/gdx-breadth.md).

## Breadth event study

`uv run breadth-study` reproduces the threshold study using local TradingView
downloads from the latest complete `data/research/day/<date>/` batch.
Use `--download-date` to pin a batch and `--data PATH` to change the store root.
It writes event-level CSV, summary CSV, methodology,
and snapshot hashes to `reports/breadth-study/`. Inputs and generated outputs are
ignored by Git; a research summary is preserved in the
[knowledge library](knowledge/references/breadth-crossing-study.md).
The script analyzes existing downloads; it does not refresh them.

## Verification

```powershell
uv run --locked python -m unittest discover -s tests -v
```

Tests cover historical cutoffs, current-day exclusion, session changes,
missing/stale observations, month-end arithmetic, and actual CLI artifacts.

The provider functions, report calculation, and HTML renderer are separate
so further market sections and providers can be introduced independently.


## Quarterly earnings cache

**Currently disabled in reports.** No financial-history downloads, cache reads or
earnings calculations run. Existing cache files and the utility/methodology below
are retained for a future explicit reactivation.

```powershell
uv run earnings NASDAQ:MSFT --years 5
uv run earnings NASDAQ:MSFT --years 5 --refresh
```

```python
from situational_awareness.earnings import download_earnings
history = download_earnings("NASDAQ:MSFT", years=5)
for quarter in history["quarters"]:
    print(quarter["period_label"], quarter["revenue"], quarter["eps"])
```

Writes pretty-printed JSON to `data/earnings/NASDAQ%3AMSFT.json` (ignored by Git).
Matching symbol/date-window caches are always reused, regardless of age.
Use `--refresh` to force a download, or `--end YYYY-MM-DD` and `--data-root`
to select the requested window and location. A new request replaces that symbol's snapshot;
windows are not merged, and failures preserve the previous file without returning
stale data as fresh. The Python `fetcher(symbol, start, end)` hook accepts another
synchronous client; `save_earnings_response` archives connected-tool responses
with their actual fetch timestamps.

Standalone downloads use the TradingView MCP endpoint and
`TRADINGVIEW_MCP_TOKEN` when authentication is required; chat connector access is
not automatically inherited by the CLI. `TRADINGVIEW_MCP_URL` / `--mcp-url` can
select an endpoint. Credentials are never written into cache files.

Each snapshot contains provider/request/fetch metadata, readable quarter rows,
revenue and EPS with provider YoY growth, the original response, and its canonical
SHA-256 hash. Quarter labels and ordering are preserved exactly; duplicate labels,
missing values, unspecified currency/scale and unspecified EPS basis are flagged.
A five-year request may return fewer than 20 quarters; no complete coverage or
fiscal-period interpretation is assumed. Historical values may be restated and
are not point-in-time publication histories. Revenue/EPS values are unscaled as
returned, not automatically converted to USD or normalized to GAAP/diluted EPS.


## Quarterly growth report section

**Currently disabled in reports.** No financial-history downloads, cache reads or
earnings calculations run. Existing cache files and the utility/methodology below
are retained for a future explicit reactivation.

Quarterly Earnings shows one row per current top-ten Market Leader, with revenue
and EPS YoY growth in each provider-quarter cell. Actual amounts appear in
parentheses: revenue uses compact K/M/B/T formatting and EPS uses two decimals
per share; unspecified reporting currencies are not assumed to be USD. All cached records are shown,
latest first, in a horizontally scrollable table with a pinned symbol column.
Column positions indicate provider-record recency, not matching fiscal quarters
across companies; every cell includes its own quarter label.

Growth is `100 * (current quarter / same quarter last year - 1)`, for example
Q2 2026 versus Q2 2025. Both labels must be unique and the prior-year value
strictly positive. Intervening quarters are not required. Missing
values, label gaps/duplicates, and zero/negative EPS or revenue bases show N/A.
This avoids interpreting a loss-to-profit EPS transition as a conventional growth
percentage. Quarter comparisons are not seasonally adjusted.

While disabled, neither live nor snapshot reports read `data/earnings/` or fetch
missing leader caches. When explicitly re-enabled in future, the preserved
methodology can reuse those caches without expiry. Earnings and bar downloads are separate, and cached
financials can contain later restatements, so historical report dates do not make
this point-in-time financial data. Report JSON records cache hashes, fetch times,
requests, warnings, and YoY availability reasons. The reusable functions are
`earnings_growth.quarterly_growth` and `earnings_growth.build_earnings_growth`.


## Shared async request limits

`async_limits.AsyncCallLimiter` can wrap async functions as a decorator or an
async context manager. Share the **same instance** between functions to share
both their concurrency limit and rolling-window request budget:

```python
from situational_awareness.async_limits import AsyncCallLimiter

limits = AsyncCallLimiter(max_concurrent=3, max_calls=40, period_seconds=60)

@limits
async def fetch_one(client, symbol):
    return await client.fetch(symbol)

# Alternatively:
# async with limits:
#     result = await client.fetch(symbol)
```

The TradingView calls in `market-report`, `custom-breadth`, and `earnings`
use the shared `tradingview_call_tool` wrapper: **3 concurrent tool calls** and
**40 call starts per rolling 60 seconds**, including each pagination request.
The limiter waits asynchronously and uses monotonic time. Exceptions and
cancellation release concurrency; calls already admitted still consume rate
budget. Sequential `asyncio.run()` invocations in one process retain the budget.
It bounds existing work but does not automatically parallelize sequential loops.

Limits are process-local, not shared across separately launched scripts, other
clients, or TradingView tool calls made directly in chat. Session setup and tool
catalog requests are outside the tool-call budget. No automatic retry is applied;
provider quota/errors are returned to callers. A provider can still impose a
stricter or daily quota. The wrapper also works for other async services by
creating a separate limiter instance with the desired settings.


## S&P 500 revenue-growth screen

**Currently disabled in reports.** No financial-history downloads, cache reads or
earnings calculations run. Existing cache files and the utility/methodology below
are retained for a future explicit reactivation.

S&P 500 Earnings uses the 503 numbered security rows in
`knowledge/index/spy-holdings.md`, not a substituted current index universe.
`data/earnings/spy-symbol-map.json` records exact TradingView ticker resolutions.
Cash/non-standard rows are excluded; multiple listed share classes remain separate.
The preserved screen methodology uses cached financials, but the report does not
read them or calculate this screen while it is disabled.

A security qualifies only when its **latest two** reported quarters are consecutive
and each has revenue growth **strictly above 25% YoY**. Same-quarter prior-year
labels must be unique, available, and have positive revenue bases. Missing or
ambiguous comparisons are unassessable, not failures; earlier passing streaks are
not substituted for the latest pair. EPS growth is shown but does not filter the
universe. Matches are ordered by the weaker of the two qualifying growth rates,
descending. The table reuses the Quarterly Earnings presentation, actual amounts,
cache provenance, and EPS missing-base rules. Report JSON includes coverage,
unassessable securities, and hashes for holdings, symbol map, and financial caches.
This descriptive screen has selection/restatement bias and is not a validated
trading signal or point-in-time financial history.


## COT charts

The COT page shows S&P 500 and Nasdaq-100 daily continuous E-mini candles above
weekly net-position bars for dealers, asset managers, leveraged funds, other
reportables and non-reportable positions. Default view: 12 months. Hover on a
candle/bar for values; the legend shows latest net contracts, and separate dates
identify weekly positioning and daily prices.

```powershell
uv run cot --refresh
```

This downloads official CFTC TFF futures-only ZIP archives for the prior/current
years, archives originals and fetch metadata under `data/cot/<download-date>/`,
and derives `data/cot/sp500-nasdaq-history.json`. Exact consolidated CFTC codes
are 13874+ and 20974+. The parser retains small reconciliation residuals and
rejects conflicting duplicate records. Report JSON records input hashes.

Stored report runs use the snapshot and archived ES/NQ prices. Fresh auto
report runs also fetch ES1!/NQ1! daily bars and refresh CFTC history, reusing that
calendar day's downloaded archives. CFTC failures retain stored history with a
note. The CFTC source is independent of TradingView; use `cot --refresh` to
force a same-day CFTC update. Positioning has a weekly reporting lag and is plotted
at observation dates. Consolidated positions cover more contracts than E-mini
prices; continuous futures can have roll effects. See `knowledge/index/cot.md`.


## Price-ratio studies

The dedicated Ratios section displays RSPD/RSPS (equal-weight discretionary/staples), SPY/XLP
(S&P 500/staples), and SPY/IWM (S&P 500/small caps). Each uses the same chart,
latest paired reading, one-calendar-month ratio change, and concise interpretation.
Rising means the numerator outperforms the denominator; both may rise or fall.
These unrebased price ratios exclude dividends and are descriptive, not validated
trading signals or stock-count breadth measures.

`build_price_ratio(numerator, denominator, as_of, months=None, provider="tradingview",
download_date=None, ...)` accepts any exchange-qualified pair. `ratio_card` renders
all pairs identically. Add report studies to `RATIO_STUDIES`; download symbols are
derived from that configuration, with SPY reused across studies.

Each pair uses one complete provider/download batch. Invalid or missing paired
closes leave gaps; report cutoffs and lookback apply. Fresh Alpaca runs fetch
the configured symbols; stored runs read the latest complete pair, or an explicit
`download_date` supplied to the helper. Alpaca requires archived Alpaca histories.
Raw bars remain in the bar store and report JSON retains input hashes and dates.
See the concepts under `knowledge/breadth/` for definitions and issuer sources.

### Ratio chart window

The Ratios section defaults to three years independently of `--lookback` for other
sections. The report reads `RATIO_LOOKBACK_MONTHS=36` from the project-root `.env`;
copy `.env.example` to create local settings. `.env` remains ignored by Git.
Precedence is `--ratio-lookback MONTHS`, process environment, `.env`, then 36.
Accepted values are 1–120 calendar months. For example:

```powershell
uv run market-report --provider tradingview --ratio-lookback 36
```

Fresh Alpaca runs request the configured ratio history (with a small calendar
buffer) for the ratio ETFs, reusing SPY's longer history. Stored runs never fetch
missing bars; charts explicitly flag incomplete history. Each report JSON records
the resolved window and input provenance. Changing `.env` takes effect next run.

## Daily and weekly editions

Report price downloads use US-listed stocks/ETFs plus the existing US breadth,
VIX and S&P/Nasdaq futures series. Foreign GDX listings are excluded. GDX breadth
uses the fixed **US-listed subset**, so it is not comparable with the older full
international universe.

```powershell
uv run market-report --provider auto
uv run market-report --provider auto --weekly
```

Both editions contain the same sections. GDX breadth is currently the weekly
study: it displays a **Weekly** badge and **Last datapoint** date in both editions.
A daily run only reads its saved snapshot. `--weekly` rebuilds it from daily bars
using the 50-session SMA and writes `market-report-YYYY-MM-DD-weekly.html/json`;
daily filenames remain `market-report-YYYY-MM-DD.html/json`.

US gold-miner stock bars are also needed for daily theme returns and are shared
with the weekly calculation. They are not downloaded twice. The weekly snapshot
is `data/gdx-breadth-us-sma50.json`; legacy international snapshots are not shown.
If no weekly snapshot exists, the report asks for a `--weekly` run. Failed weekly
refreshes keep the previous valid snapshot and show an availability note.

With `--provider snapshot`, neither edition downloads data; `--weekly`
recalculates using a complete stored US batch. For fresh prices choose auto (Alpaca stocks plus sparse TradingView exceptions).
Earnings caches retain their existing reuse policy. Other report sections retain
their existing cadence; additional studies can be classified as weekly later.

## Current operational policy

Alpaca is the source for every supported stock/ETF bar download. TradingView is
reserved for the small unsupported index/futures set; avoid unnecessary calls,
reuse same-day exceptions, and stop on quota errors. Neither earnings report
section currently runs; both display **Currently disabled**, including in their
overview cards. Cached earnings remain untouched. AGENTS.md records these rules.

## Post-generation Tailscale delivery

After saving an HTML report, the CLI attempts to send it to the configured
Tailscale peer with `tailscale file cp`. This is enabled by default when a target
is configured. Put local settings in the Git-ignored project `.env`:

```dotenv
REPORT_TAILSCALE_COPY=true
REPORT_TAILSCALE_TARGET=your-macbook-host
```

The verified local receiver is configured in this checkout's `.env`; generic
examples in `.env.example` keep personal hostnames out of committed sources.
Process environment overrides the file. `--no-copy` skips delivery for one run;
`--tailscale-target HOST` overrides the receiver for one run. Set
`REPORT_TAILSCALE_COPY=false` to disable the default permanently.

Delivery checks the local Tailscale service and the configured peer's online
state. Missing CLI, disconnected service, offline target, denied access, timeouts
and transfer failures leave the local report intact and do not fail generation.
Status checks time out after 8 seconds; copying times out after 45 seconds. No
automatic reconnects or retries are attempted. Only HTML is sent, after the local
HTML/JSON outputs are saved; JSON-only runs do not transfer files. Taildrop
acceptance is reported separately from local generation. Receiver-side handling
and any web publishing remain part of the Mac's existing setup.

The machine/runbook entry is maintained in the private personal-ops catalog.
