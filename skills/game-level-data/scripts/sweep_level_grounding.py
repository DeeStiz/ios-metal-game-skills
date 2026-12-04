#!/usr/bin/env python3
"""Check support under compiled prop bounds in every level in a sample catalog."""

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys


DEFAULT_CATALOG = Path(__file__).resolve().parent.parent / "fixtures/grounding/catalog.json"
FOOTPRINT_SAMPLES = (0.0, 0.25, 0.5, 0.75, 1.0)


def finite_vector(values, count, label):
    if not isinstance(values, list) or len(values) != count:
        raise ValueError(f"{label} must contain {count} numbers")
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in values):
        raise ValueError(f"{label} must contain finite numbers")
    return values


@dataclass(frozen=True)
class Terrain:
    extent: list
    plane: list

    def height_at(self, x, z):
        min_x, min_z, max_x, max_z = self.extent
        if min_x <= x <= max_x and min_z <= z <= max_z:
            origin_y, slope_x, slope_z = self.plane
            height = origin_y + slope_x * x + slope_z * z
            if not math.isfinite(height):
                raise ValueError("terrain height overflow")
            return height
        return None


def read_object(path):
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        raise ValueError("expected a JSON object")
    return record


def prop_support_height(terrain, lower, upper):
    low_x, _, low_z = lower
    high_x, _, high_z = upper
    heights = (
        terrain.height_at((1 - u) * low_x + u * high_x, (1 - v) * low_z + v * high_z)
        for u in FOOTPRINT_SAMPLES for v in FOOTPRINT_SAMPLES
    )
    return max((height for height in heights if height is not None), default=None)


def check_level(path, expected_id, tolerance):
    # This loader is the sample's stand-in for a game's live scene compiler.
    level = read_object(path)
    if level.get("id") != expected_id:
        raise ValueError(f"loaded id={level.get('id')!r}, expected id={expected_id!r}")
    source = level.get("terrain")
    props = level.get("props")
    if not isinstance(source, dict) or not isinstance(props, list):
        raise ValueError("level needs a terrain object and a props array")
    extent = finite_vector(source.get("extent"), 4, "terrain extent")
    if extent[0] >= extent[2] or extent[1] >= extent[3]:
        raise ValueError("terrain extent must have positive width and depth")
    terrain = Terrain(extent, finite_vector(source.get("plane"), 3, "terrain plane"))

    issues = []
    seen_props = set()
    for prop in props:
        if not isinstance(prop, dict):
            raise ValueError("prop must be a JSON object")
        name = prop.get("id")
        if not isinstance(name, str) or not name or name in seen_props:
            raise ValueError("expected a unique nonempty prop id")
        seen_props.add(name)
        lower = finite_vector(prop.get("min"), 3, f"prop {name} min")
        upper = finite_vector(prop.get("max"), 3, f"prop {name} max")
        if any(lo >= hi for lo, hi in zip(lower, upper)):
            raise ValueError(f"prop {name} must have positive bounds")
        height = prop_support_height(terrain, lower, upper)
        if height is None:
            issues.append(f"prop={name} no terrain under sampled footprint")
            continue
        gap = lower[1] - height
        if gap > tolerance:
            issues.append(f"prop={name} floats gap={gap:.3f}m tolerance={tolerance:.3f}m")
    return len(props), issues


def sweep(catalog_path, tolerance):
    catalog = read_object(catalog_path)
    version = catalog.get("schema_version")
    levels = catalog.get("levels")
    if type(version) is not int or version != 1 or not isinstance(levels, list) or not levels:
        raise ValueError("expected schema_version 1 and a nonempty levels array")
    root = catalog_path.resolve().parent
    seen_ids = set()
    seen_paths = set()
    loaded = checked = failures = 0
    for index, entry in enumerate(levels):
        name = f"catalog[{index}]"
        try:
            if not isinstance(entry, dict):
                raise ValueError("expected a catalog entry with id and path")
            level_id = entry.get("id")
            relative = entry.get("path")
            if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
                raise ValueError("expected a relative level path")
            name = relative
            if not isinstance(level_id, str) or not level_id or level_id in seen_ids:
                raise ValueError("expected a unique nonempty level id")
            path = (root / name).resolve()
            if not path.is_relative_to(root) or path in seen_paths:
                raise ValueError("duplicate level path or path outside the catalog directory")
            seen_ids.add(level_id)
            seen_paths.add(path)
            count, issues = check_level(path, level_id, tolerance)
        except (OSError, ValueError, OverflowError) as error:
            print(f"GROUNDING level={name} error={error}", file=sys.stderr)
            failures += 1
            continue
        loaded += 1
        checked += count
        for issue in issues:
            print(f"GROUNDING level={name} {issue}", file=sys.stderr)
        failures += len(issues)

    if checked == 0:
        print("GROUNDING error=no props checked", file=sys.stderr)
        failures += 1
    result = "fail" if failures else "pass"
    print(f"GROUNDING result={result} loaded={loaded}/{len(levels)} checkedProps={checked} failures={failures}")
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, nargs="?", default=DEFAULT_CATALOG)
    parser.add_argument("--tolerance", type=float, default=0.05, help="maximum support gap in meters")
    args = parser.parse_args()
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        parser.error("--tolerance must be a finite, nonnegative number")
    try:
        return sweep(args.catalog, args.tolerance)
    except (OSError, ValueError) as error:
        print(f"GROUNDING result=fail catalog={args.catalog} error={error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
