"""Progress and attempted provider operations for one market-report invocation."""

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import logging
import sys
from uuid import uuid4


OPERATIONS = (
    "Alpaca API-key HTTP requests",
    "Alpaca MCP tool calls",
    "TradingView MCP initializations",
    "TradingView MCP tool listings",
    "TradingView MCP tool calls",
    "CFTC public HTTP requests",
    "Tailscale status commands",
    "Tailscale copy commands",
)
_active_run = ContextVar("market_report_log", default=None)


def record_call(operation):
    run = _active_run.get()
    if run is not None:
        logger, counts = run
        counts[operation] += 1
        logger.debug("Attempting %s (%d)", operation, counts[operation])


@contextmanager
def report_log(output, requested, weekly, debug, *, alpaca_mcp_calls=0, tradingview_mcp_calls=0):
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    edition = "-weekly" if weekly else ""
    path = output / f"market-report-{requested}{edition}-{timestamp}-{uuid4().hex[:8]}.log"
    logger = logging.Logger("market-report", logging.DEBUG if debug else logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)
    file_handler = None
    try:
        output.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(path, encoding="utf-8")
    except OSError:
        logger.warning("Run log file unavailable. Progress and counts will be printed to stderr.")
    if file_handler is not None:
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.info("Run log written to %s", path.resolve())
    counts = dict.fromkeys(OPERATIONS, 0)
    if alpaca_mcp_calls or tradingview_mcp_calls:
        counts["Alpaca MCP tool calls"] = alpaca_mcp_calls
        counts["TradingView MCP tool calls"] = tradingview_mcp_calls
        logger.info("MCP calls supplied from outside this process: Alpaca %d, TradingView %d",
                    alpaca_mcp_calls, tradingview_mcp_calls)
    token = _active_run.set((logger, counts))
    try:
        yield logger
    finally:
        sys.stdout.flush()
        logger.info("Call totals for this report, including failed attempts")
        for operation, count in counts.items():
            logger.info("  %s: %d", operation, count)
        _active_run.reset(token)
        for handler in logger.handlers:
            handler.close()
