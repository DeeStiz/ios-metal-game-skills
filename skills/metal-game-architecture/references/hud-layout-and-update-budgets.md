# Budget HUD space and observable updates

Treat HUD geometry and SwiftUI observation as two checks. A HUD can fit at every window size
and still use too much main-thread time. It can also update cheaply while blocking a control or
the player's view of the world.

## Run the fixture

On macOS 15 or newer with a Swift 6 Xcode toolchain, run these commands from the installed
skill folder.

```bash
xcrun swift scripts/check_hud_budgets.swift
xcrun swift scripts/check_hud_budgets.swift --simulate-overlap
xcrun swift scripts/check_hud_budgets.swift --simulate-shared-observation
```

The default checks four synthetic viewports at three HUD scales, including a partitioned window.
It also observes three HUD slices during 120 camera-only updates and several targeted value
changes. The two flags deliberately introduce overlapping controls or a shared snapshot
dependency and exit 1. The fixture runs on the Mac.

## Lay out regions from live geometry

1. Use the current window's viewport and safe area, plus any app-reserved rectangles such as an
   open controls tray. Keep a gameplay area clear where the game needs an unobstructed view.
   Compute the region rectangles from these inputs so the same function can run in tests.
2. Give essential panels measured minimum sizes. Prefer relocating or omitting optional
   callouts at narrow widths. In tests, check containment, overlap, reserved areas, and the
   presence of essential panels. Include short landscape, portrait, wide windows, and changes
   while the HUD is visible. Add geometry for every foldable posture the app supports.
3. Exercise HUD scale, Dynamic Type, longer localized strings, left-handed layouts, and open
   overlays. Feed measured text and control sizes into the budget. Verify rendered text, focus
   order, and touch targets in Simulator or on a device. The synthetic fixture uses rectangles
   and example scale factors. [Dynamic Type](https://developer.apple.com/documentation/swiftui/dynamictypesize)

## Route updates by the data each panel reads

- Project immutable simulation snapshots to small display values on the main actor. With
  `@Observable`, keep the objective, vitals, and minimap inputs in separately observed properties.
  Attach each panel to the values it renders. A nested field read on one large stored snapshot
  still depends on that whole property. [Apple's SwiftUI model data guide](https://developer.apple.com/documentation/swiftui/managing-model-data-in-your-app)
- Publish a slice when its displayed value changes. Keep continuous camera or world-marker
  animation scoped to the view or renderer that needs it. Measure that work separately from
  stable text and controls.
- Assert zero notifications on stable HUD slices during camera-only updates, and verify that a
  changed objective or vital value reaches the intended panel. The fixture uses one-shot
  `withObservationTracking` per panel for each scenario, so it detects whether a panel was
  notified at least once.
- Profile an actual scene in Instruments. Use SwiftUI View Body Updates and the update causes
  to find a hot parent or broad property dependency. Compare a repeatable camera move and a
  gameplay update on a Release device build. Set a main-thread budget from the cadence and
  workload your game targets. [Apple's SwiftUI performance guide](https://developer.apple.com/documentation/xcode/understanding-and-improving-swiftui-performance)
