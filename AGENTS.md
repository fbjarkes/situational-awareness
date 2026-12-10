# Repository conventions

## Open Knowledge Format (OKF)

- `knowledge/` is an OKF v0.2 bundle. Follow the
  [official specification](https://github.com/GoogleCloudPlatform/open-knowledge-format/blob/main/SPEC.md).
- Store each concept in a Markdown file with parseable YAML frontmatter and a
  nonempty `type`. Use a descriptive title, description, tags, and explicit
  `status` (`draft`, `stable`, or `deprecated`).
- Keep `index.md` for directory listings and `log.md` for newest-first updates
  under `## YYYY-MM-DD` headings. Only the bundle-root index has frontmatter,
  containing `okf_version: "0.2"`.
- Link concepts using bundle-root paths, e.g. `/sectors/gdx.md`; folder indexes
  use relative links. Update the relevant index and `knowledge/log.md` when
  adding concepts or changing their scope.
- Record sources in `sources` with stable IDs and cite claims through matching
  Markdown footnotes. Separate confirmed definitions, user hypotheses,
  exploratory results, and unresolved methodology.
- Update `generated.by` and `generated.at` on meaningful edits. Add `verified`
  only for an independent review that actually occurred; authoring or format
  checks are not evidence of a validated market claim.
- `market_report` is our extension, not an OKF standard. Keep it consistent with
  implemented behavior. Unvalidated trading hypotheses remain exploratory and
  disabled; displaying descriptive data does not validate a trading rule.
- Keep research reproducible: record inputs, download dates, adjustment policy,
  sample sizes, baseline, overlap, drawdowns, and known biases alongside results.

## Chart interpretation labels

- Use market-tone labels for descriptive readings, such as Defensive tilt,
  Risk-on tilt, Neutral, or Broadening rally. A rally label requires evidence
  of rising prices over the same comparison window.
- Use Bullish or Bearish for a stated forward market implication. Append
  “· exploratory” when the evidence is exploratory. Reserve Strongly Bullish
  and Strongly Bearish for independently validated evidence of a strong effect.
  Use Mixed when the applicable evidence points in different directions.
- Keep each label's exact trigger with the corresponding chart methodology
  or interpretation code. Include the displayed label in report JSON.

## TODOs and research plans

- Keep topic-specific tasks in the relevant knowledge concept, under
  `# Research TODOs` for studies or `# TODOs` for other work.
- Use Markdown checkboxes (`- [ ]` / `- [x]`) for actionable tasks. Describe a
  study's thresholds, horizons, comparison baseline, risk measures, and biases
  explicitly so its completion can be assessed.
- Keep one authoritative checklist per task; link to it from related concepts
  rather than duplicating it. Research plans are not findings or enabled rules.
- The report header lists unchecked tasks from `Research TODOs` sections as
  one-sentence bullets. Keep each checkbox's description concise; put study
  parameters in supporting bullets. Checked tasks disappear on the next run.
- Only mark a task complete after the work and its evidence are recorded. Link
  the resulting study or artifact and update the knowledge log.
- Adding or reading a TODO does not by itself authorize starting the work;
  execute the task when the user's request includes it.

## Market bar downloads

- Persist downloaded daily bars through `bar_store.save_bars`, including downloads
  obtained through a connected tool in chat. The raw-data layout is
  `data/research/day/<download-date>/<encoded-symbol>.json`.
- Use the actual fetch timestamp; download dates are derived in Stockholm time.
  The directory date is not the bar's session date or the report date.
- Read raw histories through `bar_store.load_bars`. Select an explicit download
  date for reproducible research, or use the latest complete batch. Do not
  silently combine download dates or providers.
- Do not create new combined raw-price files outside this store. Legacy combined
  snapshots can still be imported. Derived index snapshots and symbol maps may
  live elsewhere under `data/`; report outputs belong under `reports/`.
- Keep `data/`, including `data/research/`, out of Git. Preserve fetch metadata,
  session-date treatment, and input hashes when generating derived results.
- Keep the report format concise: one chart or table and one or two sentences
  of interpretation per section. See README.md and the OKF knowledge bundle.


## Python project layout

- Keep application and reusable Python modules under `src/situational_awareness/`
  and tests under `tests/`; import the installed package rather than loading files
  dynamically by path.
- Maintain uv console commands in `pyproject.toml`. Use `uv sync --locked`,
  `uv run market-report ...`, and `uv run --locked python -m unittest discover -s tests -v`.
- Centralize workspace defaults in `situational_awareness.paths.PROJECT_ROOT`;
  preserve `knowledge/`, `data/`, and `reports/` locations when reorganizing code.

## Provider usage and disabled earnings

- Use Alpaca for all supported US-listed stock and ETF daily bars, including SPY,
  themes, Market Leaders, ratio legs and US-listed GDX constituents. Batch and
  deduplicate requests; persist through the ordinary bar store.
- Use TradingView sparingly, only for report symbols Alpaca does not support:
  MMOH/MMOF, VIX and the existing S&P/Nasdaq continuous futures. Do not retry empty
  Alpaca stock data through TradingView automatically. Label missing data instead.
- The default live provider policy is `auto`: Alpaca stocks/ETFs plus the small
  TradingView exception set. `--provider tradingview` is a compatibility alias
  for this policy, never authorization to download the stock universe there.
  `--provider alpaca` makes no TradingView calls; `--provider snapshot` is offline.
- Reuse the current Stockholm download day's TradingView exception files unless
  explicitly refreshed. Stop exception requests at the first provider/quota error;
  do not loop through cooldowns or spend daily quota testing retries.
- Earnings downloads, cached earnings analysis and both report earnings sections
  are currently disabled. Keep their navigation/overview entries visible with
  “Currently disabled”; preserve existing cache files. Do not reactivate earnings
  or make financial-history calls without an explicit user request.
- Daily runs reuse weekly GDX breadth unchanged. Only `--weekly` recalculates the
  saved US-listed subset; display its Weekly badge and last observation date.

## Post-generation report delivery

- After saving an HTML report, attempt a best-effort Tailscale file copy to the
  peer configured by `REPORT_TAILSCALE_TARGET` in the ignored project `.env`.
  `REPORT_TAILSCALE_COPY` defaults to true; process environment overrides `.env`.
- Verify Tailscale is running/connected and the exact configured peer is online.
  Missing CLI, disconnection, offline peers and transfer failures must not fail
  report generation or remove its local output. Use bounded timeouts, no retries,
  and argument-list subprocess calls (no shell).
- Copy HTML only, after all requested local outputs are saved. JSON-only runs do
  not transfer anything. Support `--no-copy` and a per-run `--tailscale-target`.
- Keep personal hostnames in local configuration, with generic examples in Git.
  Update the personal-ops catalog when delivery operations change; the current
  catalog was checked against the live target when this integration was added.
- Tests must mock report delivery; do not send test fixtures to real peers.
