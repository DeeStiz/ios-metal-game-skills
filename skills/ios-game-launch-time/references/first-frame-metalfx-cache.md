# Verify the MetalFX prewarm on the first gameplay frame

Prewarm the configuration that the first gameplay frame will actually use. Build one value from
the selected render configuration and use it to create the descriptor and look up the ready
scaler. Source the color input format from the scene texture and the output format from the
scaler's destination. When a later pass presents to the drawable, that drawable's format can
differ from both. [MTLFXTemporalScalerBase](https://developer.apple.com/documentation/metalfx/mtlfxtemporalscalerbase)

## Run the cache-key check

Run this command from the installed skill folder on a Mac with Xcode selected.

```bash
xcrun swift scripts/check_metalfx_cache.swift
```

The fixture builds a real `MTLFXTemporalScalerDescriptor` from its key and models the ready
cache as a set. It checks the ready hit, pending creation, mismatched drawable format, and a resized
output. On a Mac that supports temporal MetalFX, add `--device` to create a real scaler and
verify that the lookup returns that instance. Verify the first-frame encode and presentation
in the game on a physical target device.

## Verify the live path

1. Include the physical input and output extents and bound pixel formats in the key. Include any
   variable descriptor options you enable, such as reactive-mask or input-content configuration.
   Scope the cache to the device and keep different scaler types separate. If the live view
   resizes or changes mode during loading, compare against the new descriptor configuration.
2. Mark an entry ready only after scaler creation succeeds. Report a pending entry, a missing key,
   a failed creation, and an unsupported or disabled mode distinctly. Keep a bounded loading wait
   and a supported fallback for cases where temporal is unavailable. Distinguish object reuse
   from temporal history. A first frame may legitimately reset history even with a cache hit.
3. On a supported physical device with temporal enabled, capture a fresh-process startup on the
   normal level entry path. Log the requested prewarm key, completion key, and lookup at the first
   gameplay frame. Correlate the lookup with the first frame that actually presents with input
   enabled, including its effective scaler mode. Use matching frame IDs if encoding and
   presentation are logged asynchronously. Repeat with a resize or format change before entry
   where the app supports one.

```text
MetalFXPrewarm state=ready key=temporal-512x288-to-640x360-rgba16f-rgba16f-depth32f-rg16f
GameplayFrame id=42 scalerKey=temporal-512x288-to-640x360-rgba16f-rgba16f-depth32f-rg16f lookup=readyHit actual=temporal history=reset
GameplayPresented id=42 controlsEnabled=1
```

A ready hit followed by an actual temporal present verifies the handoff. To measure whether the
change improved startup, compare fresh-process Release runs using the launch skill's
tap-to-playable milestone. Report fallback use and any added loading wait.
