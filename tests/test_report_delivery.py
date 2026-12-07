from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from situational_awareness import market_report
from situational_awareness.report_delivery import copy_report_to_tailscale


class ReportDeliveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.html = self.folder / "report with spaces.html"
        self.html.write_text("<html>Report</html>", encoding="utf-8")
        self.env = self.folder / ".env"
        self.env.write_text("REPORT_TAILSCALE_COPY=true\nREPORT_TAILSCALE_TARGET=test-mac\n", encoding="utf-8")
        self.enterContext(patch.dict("os.environ", {}, clear=True))
        self.enterContext(patch("situational_awareness.report_delivery.shutil.which", return_value="tailscale"))

    def state(self, **overrides):
        state = {"BackendState": "Running", "Self": {"Online": True},
                 "Peer": {"peer": {"HostName": "Display name", "DNSName": "test-mac.example.ts.net.", "Online": True}}}
        state.update(overrides)
        return state

    def reply(self, state=None, code=0):
        return SimpleNamespace(returncode=code, stdout=json.dumps(state if state is not None else self.state()))

    def test_connected_peer_receives_only_html_with_argument_list(self):
        with patch("situational_awareness.report_delivery.subprocess.run", side_effect=[self.reply(), self.reply()]) as run:
            result = copy_report_to_tailscale(self.html, env_file=self.env)
        self.assertEqual(result["status"], "sent")
        self.assertEqual(run.call_args.args[0], ["tailscale", "file", "cp", str(self.html.resolve()), "test-mac:"])
        self.assertNotIn("shell", run.call_args.kwargs)

    def test_disconnected_or_offline_never_attempts_copy(self):
        states = [self.state(BackendState="Stopped"), self.state(Self={"Online": False}), self.state(Peer={}),
                  self.state(Peer={"peer": {"DNSName": "test-mac.example.", "Online": False}})]
        for state in states:
            with self.subTest(state=state), patch("situational_awareness.report_delivery.subprocess.run", return_value=self.reply(state)) as run:
                self.assertEqual(copy_report_to_tailscale(self.html, env_file=self.env)["status"], "skipped")
                run.assert_called_once()

    def test_timeout_and_copy_failure_preserve_local_report(self):
        for replies in ([subprocess.TimeoutExpired("tailscale", 8)], [self.reply(), self.reply(code=1)]):
            with self.subTest(replies=replies), patch("situational_awareness.report_delivery.subprocess.run", side_effect=replies):
                self.assertEqual(copy_report_to_tailscale(self.html, env_file=self.env)["status"], "failed")
                self.assertTrue(self.html.is_file())

    def test_malformed_or_inaccessible_status_is_nonfatal(self):
        for reply in (SimpleNamespace(returncode=0, stdout="not JSON"), self.reply(code=1)):
            with self.subTest(reply=reply), patch("situational_awareness.report_delivery.subprocess.run", return_value=reply) as run:
                self.assertIn(copy_report_to_tailscale(self.html, env_file=self.env)["status"], {"skipped", "failed"})
                run.assert_called_once()

    def test_disabled_unconfigured_and_non_html_never_call_cli(self):
        with patch("situational_awareness.report_delivery.subprocess.run") as run:
            self.assertEqual(copy_report_to_tailscale(self.html, enabled=False)["status"], "skipped")
            self.assertEqual(copy_report_to_tailscale(self.html, env_file=self.folder / "absent.env")["status"], "skipped")
            self.assertEqual(copy_report_to_tailscale(self.html.with_suffix(".json"), env_file=self.env)["status"], "skipped")
            self.assertEqual(copy_report_to_tailscale(self.html, target="--invalid", env_file=self.env)["status"], "skipped")
            with patch.dict("os.environ", {"REPORT_TAILSCALE_COPY": "false"}):
                self.assertEqual(copy_report_to_tailscale(self.html, env_file=self.env)["status"], "skipped")
            run.assert_not_called()

    def test_environment_target_overrides_file_and_cli_overrides_environment(self):
        with patch.dict("os.environ", {"REPORT_TAILSCALE_TARGET": "other-mac"}), patch(
                "situational_awareness.report_delivery.subprocess.run", side_effect=[self.reply(), self.reply()]) as run:
            self.assertEqual(copy_report_to_tailscale(self.html, target="test-mac:", env_file=self.env)["status"], "sent")
            self.assertEqual(run.call_args.args[0][-1], "test-mac:")
        with patch.dict("os.environ", {"REPORT_TAILSCALE_TARGET": "other-mac"}), patch(
                "situational_awareness.report_delivery.subprocess.run", return_value=self.reply()) as run:
            self.assertEqual(copy_report_to_tailscale(self.html, env_file=self.env)["status"], "skipped")
            run.assert_called_once()

    def test_generation_delivers_after_files_exist_and_respects_opt_out(self):
        timestamp = int(datetime(2026, 12, 4, 14, tzinfo=timezone.utc).timestamp())
        snapshot = self.folder / "snapshot.json"
        snapshot.write_text(json.dumps({"provider": "tradingview", "fetched_at": "2026-12-04T22:00:00Z",
            "series": {s: [{"t": timestamp, "c": 30}] for s in market_report.SYMBOLS}}), encoding="utf-8")
        def verify(path, **kwargs):
            self.assertTrue(path.is_file())
            self.assertTrue(path.with_suffix(".json").is_file())
            return {"status": "skipped", "message": "Test delivery skipped."}
        for extra in ([], ["--no-copy"]):
            with self.subTest(extra=extra), patch.object(market_report, "copy_report_to_tailscale", side_effect=verify) as delivery:
                self.assertEqual(market_report.main(["--date", "2026-12-04", "--snapshot", str(snapshot),
                    "--output", str(self.folder), "--gdx-breadth", str(self.folder / "none.json"), *extra]), 0)
                self.assertEqual(delivery.call_args.kwargs["enabled"], not extra)
        with patch.object(market_report, "copy_report_to_tailscale") as delivery:
            self.assertEqual(market_report.main(["--date", "2026-12-04", "--snapshot", str(snapshot),
                "--output", str(self.folder), "--format", "json", "--gdx-breadth", str(self.folder / "none.json")]), 0)
            delivery.assert_not_called()
