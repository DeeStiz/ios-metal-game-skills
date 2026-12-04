# Replay a field report

Capture the inputs that reached the fixed-step simulation after touch and controller mapping.
Record one input entry per executed tick, including neutral input and any commands that change the
world. Replay from the same start state through the same simulation entry point. Display timing,
raw touch events and device motion are poor substitutes for the resolved input stream.

## Run the synthetic example

From the installed skill folder, run the dependency-free verifier with Python 3.14 or 3.15.

```bash
python3.15 scripts/replay_fixture.py
```

It loads [the fixture](../fixtures/grid-walk.json) relative to the script and exits 0 after
printing `REPLAY result=match tick=6 x=3 y=2` followed by the state hash. The six inputs move a
player around a wall on a small integer grid. The verifier hashes the final tick and coordinates
with SHA-256 over compact UTF-8 JSON with sorted keys.

To try a divergence, copy the JSON to a temporary file, change tick 6 from `"dy": 1` to `"dy": 0`,
and pass its path to the same script. A valid replay whose result differs exits 1 and prints the
expected and actual result. Invalid or incompatible input exits 2. This example runs on the host
and needs only the Python standard library.

## Adapt the contract to a game

- Include a report schema version, compatible simulation build, level revision or content hash,
  seed and start state. The fixture uses a fixed level and tick-zero start. A replay from a
  checkpoint needs the serialized state at that boundary, including anything that affects later
  ticks, such as RNG, physics state or pending commands.
- Record the final tick and an expected hash over canonical gameplay state. Include an
  intermediate hash at intervals if finding the first divergent tick matters. Verify the journal
  is complete. Unknown format versions, mismatched content, missing ticks and missing start
  state should produce explicit errors.
- Feed the report into a debug build, on the Simulator or a host engine target. Replay input
  through the same step used by live play and emit a terminal line only after checking the
  final tick and hash. Bound the run by a timeout when wiring it into automation.
- Keep report collection deliberate and limited to what the player chooses to share. If a report
  includes optional log tails or performance payloads, document them and keep them separate from
  the simulation data.

A matching hash confirms the recorded state for that compatible build and start state. Use a
physical-device capture for any associated timing or rendering claim.
