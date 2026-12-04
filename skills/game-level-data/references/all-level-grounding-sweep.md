# Sweep all shipped levels for floating props

Drive the sweep from the same level inventory the game ships. Include the base scene and every
campaign, featured, or other bundled level, whichever categories the game exposes. Fail when a
level is missing, throws during compilation, or silently resolves to a fallback. Report levels
loaded versus levels expected and the total number of checked props.

## Run the sample

From the installed skill folder, run the standard-library fixture with Python 3.14 or 3.15.

```bash
python3.15 scripts/sweep_level_grounding.py
```

The script loads [the catalog](../fixtures/grounding/catalog.json), which names a flat base scene
and a sloped campaign scene by ID and path. The expected summary is
`GROUNDING result=pass loaded=2/2 checkedProps=3 failures=0`. Its fixture loader reads world-space
prop bounds and a terrain plane `[originY, slopeX, slopeZ]`, with height
`originY + slopeX*x + slopeZ*z` inside the terrain extent `[minX, minZ, maxX, maxZ]`.

To see a failure, copy `fixtures/grounding` into a temporary directory and set the platform's
minimum Y from `1` to `1.25` in the copy of `campaign/hillside.json`. Pass the copied
`catalog.json` as the positional argument. The sweep still loads both scenes, but exits 1 with
`level=campaign/hillside.json prop=platform floats gap=0.250m`. Removing a catalogued file also
exits 1 and reports incomplete coverage. The sample tolerance is 0.05 m and can be supplied with
`--tolerance`.

## Check the compiled scene

1. Enumerate the packaged inventory or consume the same generated manifest the game loads. Run
   the normal compiler for each entry and verify the loaded identity. Preserve level context
   boundaries so one level's terrain or cached props cannot satisfy another level's test.
2. Use the final world-space bounds and the authoritative terrain query used for placement or
   movement. For a ground-supported box, sample the footprint and compare its bottom Y to the
   highest sampled support. This tests whether the box floats above *all* sampled ground. Handle
   missing support explicitly. A bounding box can include empty space, especially after rotation,
   so use the actual footprint or authored support anchors where that matters.
3. Give other placement classes their own contracts. Wheels and posts may require contact at
   several points. Elevated, wall-mounted, and intentionally suspended props should be identified
   by authored rules. Test penetration separately with a tolerance that matches the content.
4. Include level ID, prop ID, world position or bounds, and the measured gap in failures. Keep
   coverage counts separate from finding counts. Compile the products this test needs, such as
   final bounds and collision terrain, without building unrelated minimaps or rendering frames.

A sampled sweep catches placement regressions at the tested points. Include targeted fixtures for
narrow ledges, terrain holes, rotated footprints, and other features a regular grid might miss.
