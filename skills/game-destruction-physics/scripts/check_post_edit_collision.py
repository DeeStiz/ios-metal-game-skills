#!/usr/bin/env python3
"""Exercise collision query parity and bounded work immediately after a grid edit."""

import argparse
from collections import deque
from dataclasses import dataclass
import sys


type Cell = tuple[int, int]


@dataclass(frozen=True)
class World:
    revision: int
    solid: frozenset[Cell]


@dataclass(frozen=True)
class Ray:
    row: int
    start: int
    end: int


@dataclass(frozen=True)
class QueryResult:
    hit: Cell | None
    cell_tests: int
    world_rebuilds: int = 0


def query_cells(world, ray):
    for count, x in enumerate(range(ray.start, ray.end + 1), start=1):
        cell = (x, ray.row)
        if cell in world.solid:
            return QueryResult(cell, count)
    return QueryResult(None, ray.end - ray.start + 1)


def reference_hit(world, ray):
    return min(
        (cell for cell in world.solid if cell[1] == ray.row and ray.start <= cell[0] <= ray.end),
        default=None,
    )


class LazyRebuildQuery:
    """Deliberately bad adapter that pays a full copy on the first query of each revision."""

    def __init__(self):
        self.cached = None

    def __call__(self, world, ray):
        needs_rebuild = self.cached is None or self.cached.revision != world.revision
        rebuild_tests = 0
        if needs_rebuild:
            cells = set()
            for cell in world.solid:
                cells.add(cell)
                rebuild_tests += 1
            self.cached = World(world.revision, frozenset(cells))
        result = query_cells(self.cached, ray)
        return QueryResult(result.hit, result.cell_tests + rebuild_tests, int(needs_rebuild))


def check_query(query, world, ray, phase):
    # Collect work from the candidate before running the independent reference.
    result = query(world, ray)
    expected = reference_hit(world, ray)
    if result.hit != expected:
        raise ValueError(f"{phase} revision={world.revision} ray={ray} hit={result.hit} expected={expected}")
    budget = ray.end - ray.start + 1
    if result.world_rebuilds or result.cell_tests > budget:
        raise ValueError(
            f"{phase} revision={world.revision} ray={ray} hit={result.hit} "
            f"worldRebuilds={result.world_rebuilds} cellTests={result.cell_tests} budget={budget}"
        )
    return result


def check_cleanup(query, world, cells):
    # Each mark is supported by a particular cell. Limit probes per simulation tick.
    pending = deque(cells)
    kept = set()
    tick = 0
    limit = 2
    while pending:
        tick += 1
        count = min(limit, len(pending))
        for _ in range(count):
            x, row = pending.popleft()
            result = check_query(query, world, Ray(row, x, x), f"cleanup tick={tick}")
            if result.hit is not None:
                kept.add(result.hit)
        print(f"COLLISION_CLEANUP tick={tick} probes={count} pending={len(pending)}")
    if kept != set(cells) & world.solid:
        raise ValueError("cleanup disagrees with the committed world")


def run(query):
    distant_cells = {(x, 10) for x in range(64)}
    initial = World(1, frozenset(distant_cells | {(2, 0), (4, 0), (3, 1)}))
    first_ray = Ray(0, 0, 5)

    # Prime the old revision so the first lookup after the edit exposes the cold revision path.
    query(initial, first_ray)
    check_query(query, initial, first_ray, "warm")
    edited = World(2, (initial.solid - {(2, 0)}) | {(1, 1)})
    first = check_query(query, edited, first_ray, "first-after-edit")
    print(
        f"COLLISION_QUERY phase=first-after-edit hit={first.hit} "
        f"cellTests={first.cell_tests} worldRebuilds={first.world_rebuilds}"
    )

    check_query(query, edited, first_ray, "repeat-after-edit")
    check_query(query, edited, Ray(1, 0, 4), "inserted-cell")
    check_query(query, edited, Ray(2, 0, 4), "empty-row")
    check_cleanup(query, edited, [(2, 0), (4, 0), (3, 1), (1, 1), (5, 0)])
    print("COLLISION_QUERY result=pass")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate-lazy-rebuild", action="store_true", help="demonstrate the failing regression")
    args = parser.parse_args()
    try:
        run(LazyRebuildQuery() if args.simulate_lazy_rebuild else query_cells)
    except ValueError as error:
        print(f"COLLISION_QUERY result=fail {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
