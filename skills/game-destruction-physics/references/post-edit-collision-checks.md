# Check collision queries immediately after a world edit

A collision query can return the correct hit and still cause a hitch. Test the first query after
a collision revision changes, when a lazy cache can rebuild. Repeated queries on the same revision
can hide the cost.

## Run the grid fixture

From the installed skill folder, run these commands with Python 3.14 or 3.15. The fixture uses the
standard library and keeps its scene data in the script.

```bash
python3.15 scripts/check_post_edit_collision.py
python3.15 scripts/check_post_edit_collision.py --simulate-lazy-rebuild
```

The fixture removes the first hit on one ray, inserts a closer hit on another, and leaves a third
ray clear. It compares a query that visits cells along the ray with an independent scan of the same
committed world. The ordinary run prints a hit at `(4, 0)` with five cell tests and no world rebuild,
then drains five cleanup probes across three ticks. The second command returns the same hit but
fails on the first post-edit query because it rebuilt the whole cache. Exit 0 means the checks
passed. Exit 1 identifies the mismatch or work-budget violation.

## Adapt the check to a live collision path

1. **Prime, edit, and query.** Start with a known collider and run the query once on the old
   revision. Commit a representative edit such as removing a support and inserting a replacement.
   Run the measured query immediately on the first committed collision state after the edit, before
   calling anything that might prime its cache. Repeat it on the same revision to separate first-use
   from steady-state cost. If render and collision revisions can differ, exercise the documented
   behavior while the edit is pending in a separate case.
2. **Verify the answer.** Compare hit or miss, body/shape identity, and distance within a tolerance
   against a reference query over the same revision. Match the collision mask, ray length and
   treatment of starts inside shapes. Cover removed and inserted shapes, an unaffected hit, and a
   miss. Use an independent query or separate reference world so it cannot warm the measured path.
   If broad-phase filtering generates candidates, preserve the project's exact narrow-phase hit
   rules. [Jolt narrow-phase queries](https://jrouwe.github.io/JoltPhysics/class_narrow_phase_query.html)
3. **Count the work.** Attribute full rebuilds, candidates tested, and geometry commits to their
   callers. Keep edit/commit work and query work in separate counters so moving a rebuild between
   them stays visible. Use count-based limits in routine tests and confirm frame cost with a
   repeatable Release route on device.
4. **Bound maintenance.** Probe a bounded number of marks or objects per tick and retain the
   backlog. Cap or measure per-probe work as well. Store the collision revision with results
   that outlive the tick, and discard or recheck work invalidated by a newer edit before publishing
   removals. Log backlog size, age, and work done so delayed cleanup stays observable.
