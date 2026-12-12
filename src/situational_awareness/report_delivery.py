"""Best-effort Taildrop delivery after an HTML report has been saved locally."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from dotenv import dotenv_values
from situational_awareness.paths import PROJECT_ROOT
from situational_awareness.report_log import record_call


def copy_report_to_tailscale(path, *, target=None, enabled=True, env_file=None):
    """Send only HTML, only to the configured online peer; never fail a report.

    Process environment overrides project .env. CLI target overrides both.
    No login, network reconfiguration, retries, or receiver-side publishing.
    """
    if not enabled:
        return {"status": "skipped", "message": "Tailscale report copy disabled."}
    try:
        local = dotenv_values(env_file or PROJECT_ROOT / ".env")
        setting = os.environ.get("REPORT_TAILSCALE_COPY", local.get("REPORT_TAILSCALE_COPY", "true"))
        if str(setting).lower() in {"false", "0", "no", "off"}:
            return {"status": "skipped", "message": "Tailscale report copy disabled."}
        if str(setting).lower() not in {"true", "1", "yes", "on"}:
            return {"status": "skipped", "message": "Invalid REPORT_TAILSCALE_COPY setting; copy skipped."}
        target = target if target is not None else os.environ.get("REPORT_TAILSCALE_TARGET", local.get("REPORT_TAILSCALE_TARGET"))
        if not target:
            return {"status": "skipped", "message": "Tailscale report target is not configured."}
        target = target.strip().removesuffix(":").rstrip(".")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", target):
            return {"status": "skipped", "message": "Invalid Tailscale hostname; copy skipped."}
        path = Path(path).resolve()
        if path.suffix.lower() != ".html" or not path.is_file():
            return {"status": "skipped", "message": "No saved HTML report to copy."}
        binary = shutil.which("tailscale")
        if not binary and os.name == "nt":
            candidate = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Tailscale/tailscale.exe"
            if candidate.is_file():
                binary = str(candidate)
        if not binary:
            return {"status": "skipped", "message": "Tailscale CLI unavailable; report kept locally."}
        options = dict(capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        record_call("Tailscale status commands")
        status = subprocess.run([binary, "status", "--json"], timeout=8, **options)
        if status.returncode:
            return {"status": "skipped", "message": "Tailscale status unavailable; report kept locally."}
        state = json.loads(status.stdout)
        if state.get("BackendState") != "Running" or state.get("Self", {}).get("Online") is not True:
            return {"status": "skipped", "message": "Tailscale is not connected; report kept locally."}
        peers = state.get("Peer", {}).values()
        peer = next((p for p in peers if target.lower() in {
            p.get("HostName", "").lower(), p.get("DNSName", "").rstrip(".").lower(),
            p.get("DNSName", "").split(".")[0].lower()}), None)
        if not peer or peer.get("Online") is not True:
            return {"status": "skipped", "message": "Tailscale report target is offline or unavailable; report kept locally."}
        record_call("Tailscale copy commands")
        sent = subprocess.run([binary, "file", "cp", str(path), target + ":"], timeout=45, **options)
        if sent.returncode:
            return {"status": "failed", "message": "Tailscale report copy failed; report kept locally."}
        return {"status": "sent", "message": f"Copied {path.name} to {target} with Tailscale."}
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        return {"status": "failed", "message": "Tailscale report copy unavailable or timed out; report kept locally."}
