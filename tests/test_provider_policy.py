from datetime import date, datetime, timezone
import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from situational_awareness import market_report as report
from situational_awareness.providers import alpaca_symbol
from tests.test_market_report import fake_alpaca


class ProviderPolicyTests(unittest.TestCase):
    def setUp(self):
        delivery = patch.object(report, "copy_report_to_tailscale", return_value={"status": "skipped", "message": "Test delivery disabled."})
        self.addCleanup(delivery.stop)
        delivery.start()

    def test_default_routes_stock_universe_to_alpaca_and_disables_earnings(self):
        with tempfile.TemporaryDirectory(dir=report.ROOT / "reports") as folder:
            with patch.object(report, "fetch_alpaca_daily", side_effect=fake_alpaca) as stocks, patch.object(
                    report, "refresh_tradingview_exceptions", return_value=([], [])) as exceptions, patch.object(
                    report, "download_cot_history"), patch("situational_awareness.earnings.download_earnings") as earnings, patch(
                    "situational_awareness.earnings_growth.build_earnings_growth") as analysis:
                self.assertEqual(report.main(["--date", "2026-12-04", "--data-root", folder,
                    "--gdx-breadth", str(Path(folder) / "missing.json"), "--output", folder]), 0)
            self.assertTrue({"SPY", "NVDA", "XLP", "IWM", "RSPD", "RSPS"} <= set(stocks.call_args.args[0]))
            exceptions.assert_called_once()
            earnings.assert_not_called(); analysis.assert_not_called()
            data = json.loads((Path(folder) / "market-report-2026-12-04.json").read_text(encoding="utf-8"))
            self.assertTrue(data["earnings_growth"]["disabled"])
            self.assertTrue(data["spy_revenue_growth"]["disabled"])
            html = (Path(folder) / "market-report-2026-12-04.html").read_text(encoding="utf-8")
            self.assertGreaterEqual(html.count("Currently disabled"), 4)

    def test_legacy_tradingview_option_uses_the_same_alpaca_first_policy(self):
        with tempfile.TemporaryDirectory(dir=report.ROOT / "reports") as folder, patch.object(
                report, "fetch_alpaca_daily", side_effect=fake_alpaca) as stocks, patch.object(
                report, "refresh_tradingview_exceptions", return_value=([], [])), patch.object(report, "download_cot_history"):
            self.assertEqual(report.main(["--provider", "tradingview", "--date", "2026-12-04",
                "--data-root", folder, "--gdx-breadth", str(Path(folder) / "missing.json"), "--output", folder]), 0)
            self.assertIn("SPY", stocks.call_args.args[0])
            self.assertIn("NVDA", stocks.call_args.args[0])

    def test_tradingview_stock_requests_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Use Alpaca"):
            asyncio.run(report.fetch_tradingview("unused", date(2026, 12, 4), date(2023, 1, 1), ("AMEX:SPY",)))

    def test_exceptions_are_cached_for_fetch_day_and_never_request_stocks(self):
        calls = []
        async def fake(endpoint, cutoff, start, symbols):
            calls.extend(symbols)
            return {"provider": "tradingview", "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "series": {s: [{"t": 1796342400, "c": 25}] for s in symbols}}
        with tempfile.TemporaryDirectory() as folder, patch.object(report, "fetch_tradingview", side_effect=fake):
            first, notes = report.refresh_tradingview_exceptions("unused", date(2026, 12, 4), date(2023, 1, 1), Path(folder))
            second, _ = report.refresh_tradingview_exceptions("unused", date(2026, 12, 4), date(2023, 1, 1), Path(folder))
            self.assertEqual(len(first), 5); self.assertFalse(second); self.assertFalse(notes)
            self.assertTrue(all(alpaca_symbol(s) is None for s in calls))

    def test_exception_error_stops_further_calls(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(report, "fetch_tradingview", side_effect=RuntimeError("quota")) as fetch:
            downloaded, notes = report.refresh_tradingview_exceptions("unused", date(2026, 12, 4), date(2023, 1, 1), Path(folder))
            self.assertFalse(downloaded); self.assertEqual(len(notes), 1)
            fetch.assert_called_once()
