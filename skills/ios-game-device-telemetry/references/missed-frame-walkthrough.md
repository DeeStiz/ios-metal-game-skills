# Trace a missed frame from the device log

Use a Release build on a physical device and reproduce the hitch on a short, repeatable route.
Preserve the original log so you can compare it with an instrumented run. Record the build,
session, route and target cadence together. Enable diagnostic signposts for the trace and use
the regular telemetry for the final pacing comparison.

## Put the log and trace on the same timeline

- Record actual presentation times via the drawable's presented handler. Keep target deadlines,
  callback arrival, CPU encode and completed GPU timing as separate signals.
  [MTLDrawable](https://developer.apple.com/documentation/metal/mtldrawable)
- At each sample boundary, read one monotonic timestamp (for example, `CACurrentMediaTime()`),
  and include it in both the log row and a `FrameWindow` signpost emitted there. Give both
  a sample sequence number. Use actual sample start and end times so a delayed sample still
  maps to its full window. Write the log off the render path using the captured values.
- Label the display callback, render encode, and candidate app work such as HUD updates
  with signpost intervals. Keep event emission near the point being measured and account for
  any delay between the clock read and the signpost.

In Instruments, start with Time Profiler, Run Loops and Points of Interest (signposts).
Add the SwiftUI instrument when investigating view updates. Use Thread State Trace or a
short System Trace capture for a suspected wait, and Metal System Trace for GPU scheduling.
Available instruments depend on the Xcode version and target. Use the same route and find the
same symptom if a second capture is needed. [Apple Instruments hang analysis](https://developer.apple.com/tutorials/instruments/getting-started-with-hang-analysis) · [SwiftUI performance analysis](https://developer.apple.com/documentation/swiftui/performance-analysis) · [Metal developer workflows](https://developer.apple.com/documentation/xcode/metal-developer-workflows)

To inspect the trace's exportable tables, run `xcrun xctrace export --input run.trace --toc`.
Use the schema in that recording if you export the signpost table with `--xpath`.

## Work through one synthetic 60 Hz example

```text
PerfSample sample=42 startMonoMs=427000 endMonoMs=428000 presents=59 lateCallbacks=1 gpuP90Ms=7.3
FrameWindow sample=42 endMonoMs=428000
```

1. **Find the window.** In the trace, `FrameWindow` for sample 42 lands at 12.840 s. The log's
   sample duration is 1.000 s, so inspect trace time 11.840–12.840 s. For other rows in the
   same trace, subtract the measured origin offset (415.160 s here) from their monotonic
   timestamps. Check the mapping against another marker before relying on it.
2. **Find the missed opportunity.** The callback near the 12.450 s deadline starts at
   12.473 s, about 23 ms late. The main run loop shows an interval from 12.442 to 12.471 s,
   mostly outside the renderer callback. The per-second GPU p90 is a clue. Inspect individual
   completions and queue activity before deciding whether this frame waited on the GPU.
3. **Follow the thread state.** In this example, the GPU timeline has headroom around the
   miss and Time Profiler has only a few main-thread samples in that interval. Thread State
   Trace shows the main thread blocked on a synchronous asset read until 12.470 s. The
   main-thread backtrace identifies the HUD's first-use asset load. With a busy main thread,
   follow the sampled stacks and signposted work instead. With a late GPU completion, follow
   the affected command buffers on the GPU timeline. Keep the miss unattributed if the evidence
   is ambiguous.
4. **Verify the fix against the same event.** Preload the asset and rerun the route. Check that
   the blocked interval is gone, the callback meets the deadline and actual presentation
   cadence recovers. Repeat without the trace to see whether the normal telemetry agrees.
