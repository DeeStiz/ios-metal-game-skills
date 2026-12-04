# Host a Metal game in a native macOS window

Keep the simulation, scene snapshots, renderer, and HUD projection portable. Let each macOS
window own its view and presentation resources. Decide explicitly whether a second window
shares a game session or creates a new one, and keep simulation ownership in that session.

## Choose the host

- Use an `MTKView` and its delegate for a MetalKit host. In SwiftUI on macOS, wrap the view
  with `NSViewRepresentable`. Feed the renderer the drawable size reported by the host.
  [Apple's MTKView documentation](https://developer.apple.com/documentation/metalkit/mtkview)
- For a custom host, use an AppKit `NSView` with a `CAMetalLayer` backing layer. On macOS 14
  and later, `CAMetalDisplayLink` can deliver drawables for that layer. Keep a single source
  of drawable acquisition for each presentation path.
  [Apple's CAMetalLayer documentation](https://developer.apple.com/documentation/quartzcore/cametallayer) · [CAMetalDisplayLink](https://developer.apple.com/documentation/quartzcore/cametaldisplaylink)

## Track the window and its display

- For a custom layer, derive `drawableSize` from `view.convertToBacking(view.bounds).size`.
  Recompute when the view resizes or its backing properties change. A move between displays
  can change the pixel dimensions even when the window's point size stays the same. Rebuild
  size-dependent render targets while keeping the current simulation state.
- Check live resize, moving to a display with a different backing scale, fullscreen, and
  returning from a minimized or occluded window. Tie input focus and presentation to the
  owning window. Handle unavailable drawables and empty sizes by skipping presentation for
  that frame.
- Check formats and features on the selected Mac GPU. Log that GPU, the drawable dimensions,
  and display configuration when comparing frames. Use windowed and fullscreen runs where
  both modes matter to the game.
  [Apple's Metal window guide](https://developer.apple.com/documentation/metal/managing-your-game-window-for-metal-in-macos)

Build and profile the native macOS target on the Mac configuration you intend to support.
The `metal-gpu-performance` skill includes a local Instruments capture recipe.
