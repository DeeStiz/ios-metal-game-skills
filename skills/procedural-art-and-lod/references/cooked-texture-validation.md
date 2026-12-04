# Validate cooked textures from the app bundle

Check the cook output, the exact artifact bundled by the build, and the texture sampled by the
shipping renderer. Packaging can introduce its own mismatches, so run the bundle check on the
app that will ship.

## Check the cook and the bundle

1. Give each texture a semantic, expected format, dimensions and mip count in the cook plan. Use
   sRGB for color authored in sRGB and linear sampling for data such as normal and roughness maps.
   Explicitly record the channel convention for normals. This example uses tangent-space normals
   stored in RGB.
2. Run `ktx validate path/to/texture.ktx2` after encoding. Inspect the Vulkan format and metadata
   with `ktx info path/to/texture.ktx2`, compare against the plan, then compute the SHA-256 of the
   validated file. Publish the catalog with its immutable revision directory.
   [Khronos KTX validation tool](https://github.khronos.org/KTX-Software/ktxtools/ktx_validate.html) · [KTX2 specification](https://registry.khronos.org/KTX/specs/2.0/ktxspec.v2.html)
3. Make the app and the bundle check read the same catalog. The sample checker validates dimensions,
   mip count, ASTC LDR format, semantic compatibility and checksum in the app bundle. Its example
   contract covers ordinary 2D ASTC KTX2 files without supercompression. Use Khronos validation for
   container conformance, including the data format descriptor and mip payloads.

For example, put `tile-normal.ktx2` in
`Game.app/CookedTextures/Revisions/r1/tile-normal.ktx2` and place this catalog at
`Game.app/CookedTextures/catalog.json`. Set the metadata to match your intended cook and replace
the checksum placeholder with the SHA-256 of the verified cook output, before bundling.

```json
{
  "schema_version": 1,
  "revision": "r1",
  "textures": [
    {
      "path": "tile-normal.ktx2",
      "semantic": "normal-rgb",
      "width": 64,
      "height": 64,
      "levels": 7,
      "vk_format": 165,
      "sha256": "<64 lowercase hexadecimal digits>"
    }
  ]
}
```

Here `165` is `VK_FORMAT_ASTC_6x6_UNORM_BLOCK`. The other sample semantics are
`color-srgb` and `linear-data`. From the installed skill folder, point the checker at a built
bundle or resources directory using Python 3.14 or 3.15.

```bash
python3.15 scripts/check_cooked_textures.py /path/to/Game.app --expected-revision r1
```

Supply the chosen revision from the cook or release job to catch a stale bundle whose old catalog
and old textures still agree. Pass `--catalog` with a path relative to the bundle for a different
layout. A passing check prints the revision and texture count. To test for a missing file or stale catalog, change a
copy of the bundle and verify the diagnostic identifies the affected asset.

## Check the normal that the shipping shader reads

The catalog declares RGB packing. File format and checksums alone cannot establish that the
exporter and shader agree about channel meaning. For a small material test, use two solid patches
with different tangent-space normals, for example `(0.6, 0, 0.8)` and `(0, 0.6, 0.8)` before
mapping components from `[-1, 1]` to `[0, 1]`. Keep patches several compression blocks wide.

Load the test material through the same catalog and loader as the shipped content on a supported
device. Log the resolved revision, loader path, and actual Metal texture format. Sample the center
of each patch at mip 0 and compare the shader's decoded normals in a float readback or normal
debug view. Set the numeric tolerance from the expected compression error for the selected
format. The two directions help detect swapped axes, accidental sRGB conversion and mismatched
swizzles. Also compare a material under a known light to verify the tangent basis used in
the real draw. A Simulator fallback can still exercise placement and resource lookup.
