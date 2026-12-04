# Check a Swift–Metal buffer layout

Verify both the host layout and what the GPU reads. When Swift and Metal declare the same
record separately, an inserted field, reordered scalar or packed vector can change the contract.
Prefer one shared C declaration where the project supports it. Otherwise keep the two declarations
and their layout checks together. [Apple's structured-data example](https://developer.apple.com/documentation/realitykit/passing-structured-data-to-a-metal-compute-function)

## Run the probe

On a Metal-capable Mac with Xcode selected, run these commands from the installed skill folder.

```bash
xcrun swift scripts/check_buffer_layout.swift
xcrun swift scripts/check_buffer_layout.swift --swap-fields
```

The first command prints `BUFFER_LAYOUT result=match records=2 stride=48`. The second intentionally
swaps the two scalar fields in the shader and exits 1 with the expected and observed values. Both
versions have the same total stride. The mismatch demonstrates why a stride check alone can miss
a field-order bug.

The probe checks Swift field offsets and alignment, then dispatches a compute kernel that reads
two records and writes back each field and the shader-side size. Distinct values in both records
expose member mismatches and errors stepping to the next record. The host reads back after the
command completes. [Swift MemoryLayout](https://developer.apple.com/documentation/swift/memorylayout) · [Metal Shading Language specification](https://developer.apple.com/metal/Metal-Shading-Language-Specification.pdf)

## Use it with the real declarations

- Import the same shared header or generated shader declarations as the draw being checked.
  Exercise the binding path the game uses, including its actual offsets and array element spacing.
- Use fixed-width scalar fields. Match vector packing deliberately, for example Swift
  `SIMD3<Float>` with MSL `float3` in the probe. Derive array spacing from stride and check field
  offsets explicitly. For vertex streams, verify the real exported format and vertex descriptor
  in addition to the shader-side declaration.
- Use distinguishable values around padding, in the last member, and in the second element.
  Report the member or element that disagreed. Run the check on the target device when its
  renderer takes a different path from the standalone Mac probe.
