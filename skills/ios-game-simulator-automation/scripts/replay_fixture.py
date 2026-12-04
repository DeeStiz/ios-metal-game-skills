#!/usr/bin/env python3
"""Replay a synthetic fixed-step field report using only the standard library."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


DEFAULT_REPORT = Path(__file__).resolve().parent.parent / "fixtures" / "grid-walk.json"
START = (0, 0)
WALL = (2, 0)
DIRECTIONS = {(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)}


def step(position, direction):
    """Advance one tick on a 4-by-3 grid with one blocked cell."""
    x, y = position
    dx, dy = direction
    destination = (x + dx, y + dy)
    if 0 <= destination[0] < 4 and 0 <= destination[1] < 3 and destination != WALL:
        return destination
    return position


def verify(report):
    if not isinstance(report, dict):
        raise ValueError("report must be a JSON object")
    if type(report.get("format_version")) is not int or report["format_version"] != 1:
        raise ValueError("unsupported format_version (expected 1)")
    if report.get("simulation_version") != "grid-v1" or report.get("level") != "grid-walk":
        raise ValueError("unsupported simulation_version or level")
    if type(report.get("start_tick")) is not int or report["start_tick"] != 0:
        raise ValueError("the fixture requires start_tick 0")

    expected_tick = report.get("expected_tick")
    expected_hash = report.get("expected_state_hash")
    inputs = report.get("inputs")
    if type(expected_tick) is not int or expected_tick < 0:
        raise ValueError("expected_tick must be a non-negative integer")
    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
        raise ValueError("expected_state_hash must be a lowercase SHA-256 hex digest")
    if not isinstance(inputs, list):
        raise ValueError("inputs must be an array")

    position = START
    for tick, entry in enumerate(inputs, start=1):
        if not isinstance(entry, dict) or type(entry.get("tick")) is not int or entry["tick"] != tick:
            raise ValueError(f"expected input for tick {tick}")
        dx, dy = entry.get("dx"), entry.get("dy")
        if type(dx) is not int or type(dy) is not int or (dx, dy) not in DIRECTIONS:
            raise ValueError(f"invalid direction at tick {tick}")
        position = step(position, (dx, dy))

    actual_tick = len(inputs)
    x, y = position
    state = {"tick": actual_tick, "x": x, "y": y}
    encoded_state = json.dumps(state, sort_keys=True, separators=(",", ":")).encode("utf-8")
    actual_hash = hashlib.sha256(encoded_state).hexdigest()
    if actual_tick != expected_tick or actual_hash != expected_hash:
        print(f"REPLAY result=mismatch tick={actual_tick} x={x} y={y} hash={actual_hash}")
        print(f"REPLAY expected tick={expected_tick} hash={expected_hash}")
        return 1
    print(f"REPLAY result=match tick={actual_tick} x={x} y={y} hash={actual_hash}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs="?", default=DEFAULT_REPORT)
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        return verify(report)
    except (OSError, ValueError) as error:
        print(f"REPLAY result=invalid error={error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
