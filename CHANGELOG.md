# Changelog

## 1.1.0

First tagged GitHub release. Includes all 15 skills and their runnable examples.

### Skills and runnable examples

- Trace a missed frame from device telemetry into Instruments, compare native rendering with
  MetalFX on a repeatable route, and replay a synthetic field report by simulation tick.
- Check Swift–Metal buffer layouts by GPU readback, verify first-frame MetalFX cache keys, and
  validate bundled ASTC KTX2 textures against a cooked catalog.
- Test collision queries immediately after an edit, including the cost of a hidden cache rebuild,
  and sweep every catalogued level for floating props.
- Check HUD safe-area layout and per-panel observation, and share Xcode's compilation cache
  across worktrees with checkout-local DerivedData.

### Documentation and compatibility

- Clarify that the collection is genre-agnostic for native Swift and Metal games on iOS,
  iPadOS, and macOS. Add native Mac windowing and profiling guidance.
- Use Python 3.14 or newer for the Python tools and repository checks.
- Add contributor guidance, a changelog, and an issue form for skill and tool reports.
- Update the MIT copyright notice to LDM Co LLC and contributors.
