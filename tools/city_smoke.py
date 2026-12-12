"""Verify the running Compose stack with fresh synthetic IDs."""
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools/city.py"), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=32,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-800:] or result.stdout[-800:])
    return json.loads(result.stdout)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    prefix = "ci-" + uuid4().hex[:14]
    event_id = prefix + "-light"
    command_id = prefix + "-on"
    url = os.environ.get("STACK_FRONTEND_URL", "http://127.0.0.1:18080").rstrip("/")

    with urlopen(url + "/scripts/city/index.html", timeout=8) as response:
        require(b"Smart City" in response.read(), "Missing city page")

    cli("inject", "S03-X20", "--id", event_id)
    cli("wait", event_id, "processed")
    with urlopen(url + "/api/v1/city/events/" + event_id, timeout=8) as response:
        row = json.load(response)

    require(row["raw"]["event_id"] == event_id, "Raw event ID mismatch")
    require(
        row["processed"]["value"] == 40 and row["processed"]["unit"] == "lux",
        "Expected a processed reading of 40 lux",
    )

    cli("command", "turn lights on", "--id", command_id)
    report = cli("wait-command", command_id)
    require(report["reported_state"] == "on", "Expected an on device report")
    location = cli("state")["locations"]["LOC-01"]
    require(location["street_lights"] == "on", "LOC-01 lights did not turn on")

    print("Observed city page, 40 lux, and matching light state:", event_id, command_id)


if __name__ == "__main__":
    main()
