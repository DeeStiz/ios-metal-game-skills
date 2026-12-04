# Benchmark native rendering and MetalFX

Compare end-to-end presentation and image quality on a physical device before choosing a default.
A lower internal resolution saves some rendering work and adds reconstruction work. The balance
depends on the scene, output size, device, and the resources the scaler needs.

## Set up a paired Release test

1. Use the same build, device, output dimensions, display settings and target cadence throughout.
   Define A as native at the drawable's render size and B as temporal MetalFX at a supported
   fixed input scale (for example, 80% in each dimension). Add spatial at the same input scale
   when choosing a fallback. Keep content and quality settings identical where possible.
   Retain the inputs each mode actually needs, including motion, depth and history for temporal.
2. Pin the mode and scale through a debug or benchmark setting. Log the requested and actual
   values, including any fallbacks or history resets. Preserve the platform's thermal protections.
   Exclude fallback windows from mode-specific cost comparisons and count them in the route outcome.
3. Script a repeatable route with a settled view, a camera pan and one demanding section.
   Match the route by time or simulation tick. Give each run the same warm-up and scoring
   windows, and include a long enough segment to observe sustained behavior. Track first-use
   compilation and reset hitches separately from settled frames.
4. Alternate run order (A/B, then B/A) and start from comparable thermal conditions. Keep
   brightness, power source, Low Power Mode, refresh settings and Game Mode consistent where
   applicable. Record thermal transitions and time to reduced cadence. If conditions diverge,
   report the full runs and compare matching route windows under comparable conditions.

## Measure what reaches the display

- Use actual drawable presentation timestamps for cadence, time at target and gaps between presents.
  Define a scoring window and near-target threshold before the runs, such as at least 58 presents
  in a full second at a 60 Hz target. Report long gaps separately. Count missed target opportunities
  under the requested cadence and record changes in effective cadence. A callback or completed
  command buffer can occur without an on-time present.
  [MTLDrawable](https://developer.apple.com/documentation/metal/mtldrawable)
- Record per-frame GPU p50/p90 and CPU encode time, plus thermal state, mode, scale and any
  fallback. Define the GPU timing boundary. A whole command buffer duration describes that command
  buffer, and GPU work in several command buffers can overlap.
- Use a separate short GPU trace to explain the result. Label encoders and command buffers and
  inspect execution in the GPU timeline. A timestamp span around a scaler can include gaps and
  other work, so only report active scaler cost when the capture isolates it. Measure ordinary
  cadence with profiling captures and extra timing blits disabled.
  [Apple Metal developer workflows](https://developer.apple.com/documentation/xcode/metal-developer-workflows)
- Review matching captures at output size, plus a camera pan or disocclusion in motion. Look
  for unstable foliage or thin edges, ghosting, aliasing and sharpness changes. Use the same
  route segment after the temporal history has settled, and review resets separately.

## Record the decision

Use one row per run, including repeats. Record build, device/OS, route, target cadence and power
settings with the table. Compare time at target and image quality together when selecting a default,
then repeat across the device and scene classes the default will cover.

| Run | Mode, render → output size | Scored frames / seconds | Time at target / missed opportunities | GPU p50/p90 and CPU encode | Thermal start → end / first cadence drop | Fallbacks / visible artifacts |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | Native | | | | | |
| B1 | Temporal | | | | | |
| B2 | Temporal | | | | | |
| A2 | Native | | | | | |
