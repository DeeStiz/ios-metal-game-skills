import Foundation
import Metal

struct Uniforms {
    let first: UInt32
    let direction: SIMD3<Float>
    let last: UInt32

    var expectedWords: [UInt32] {
        [first, direction.x.bitPattern, direction.y.bitPattern, direction.z.bitPattern, last, 48]
    }
}

struct ProbeError: Error, CustomStringConvertible {
    let description: String
    init(_ description: String) { self.description = description }
}

let shader = """
#include <metal_stdlib>
using namespace metal;

struct Uniforms {
#if SWAP_FIELDS
    uint last;
    float3 direction;
    uint first;
#else
    uint first;
    float3 direction;
    uint last;
#endif
};

kernel void readUniforms(const device Uniforms *input [[buffer(0)]],
                         device uint *output [[buffer(1)]],
                         uint index [[thread_position_in_grid]]) {
    const device Uniforms &value = input[index];
    uint base = index * 6;
    output[base] = value.first;
    output[base + 1] = as_type<uint>(value.direction.x);
    output[base + 2] = as_type<uint>(value.direction.y);
    output[base + 3] = as_type<uint>(value.direction.z);
    output[base + 4] = value.last;
    output[base + 5] = uint(sizeof(Uniforms));
}
"""

func runProbe(swapFields: Bool) throws {
    let layout = MemoryLayout<Uniforms>.self
    guard layout.offset(of: \.first) == 0, layout.offset(of: \.direction) == 16,
          layout.offset(of: \.last) == 32, layout.alignment == 16, layout.stride == 48 else {
        throw ProbeError("unexpected Swift layout: size=\(layout.size) stride=\(layout.stride) alignment=\(layout.alignment)")
    }
    guard let device = MTLCreateSystemDefaultDevice(), let queue = device.makeCommandQueue() else {
        throw ProbeError("a Metal-capable Mac is required")
    }
    let options = MTLCompileOptions()
    options.preprocessorMacros = ["SWAP_FIELDS": NSNumber(value: swapFields ? 1 : 0)]
    let library = try device.makeLibrary(source: shader, options: options)
    guard let function = library.makeFunction(name: "readUniforms") else {
        throw ProbeError("missing probe kernel")
    }
    let pipeline = try device.makeComputePipelineState(function: function)
    let records = [
        Uniforms(first: 101, direction: SIMD3(1.25, -2.5, 4), last: 107),
        Uniforms(first: 211, direction: SIMD3(5.5, 7, -8), last: 223),
    ]
    let expected = records.flatMap(\.expectedWords)
    let input = records.withUnsafeBufferPointer { buffer -> MTLBuffer? in
        guard let baseAddress = buffer.baseAddress else { return nil }
        return device.makeBuffer(bytes: baseAddress, length: buffer.count * layout.stride, options: .storageModeShared)
    }
    guard let input,
          let output = device.makeBuffer(length: expected.count * MemoryLayout<UInt32>.stride, options: .storageModeShared),
          let command = queue.makeCommandBuffer(),
          let encoder = command.makeComputeCommandEncoder() else {
        throw ProbeError("could not allocate probe resources")
    }
    encoder.setComputePipelineState(pipeline)
    encoder.setBuffer(input, offset: 0, index: 0)
    encoder.setBuffer(output, offset: 0, index: 1)
    encoder.dispatchThreads(MTLSize(width: records.count, height: 1, depth: 1),
                            threadsPerThreadgroup: MTLSize(width: records.count, height: 1, depth: 1))
    encoder.endEncoding()
    command.commit()
    command.waitUntilCompleted()
    guard command.status == .completed else {
        throw command.error ?? ProbeError("probe command failed: \(command.status.rawValue)")
    }

    let words = output.contents().bindMemory(to: UInt32.self, capacity: expected.count)
    let actual = Array(UnsafeBufferPointer(start: words, count: expected.count))
    guard actual == expected else {
        throw ProbeError("GPU values differ\n  expected \(expected)\n  actual   \(actual)")
    }
    print("BUFFER_LAYOUT result=match records=\(records.count) stride=\(layout.stride)")
}

let arguments = Array(CommandLine.arguments.dropFirst())
guard arguments.isEmpty || arguments == ["--swap-fields"] else {
    fputs("usage: check_buffer_layout.swift [--swap-fields]\n", stderr)
    exit(2)
}
do {
    try runProbe(swapFields: arguments == ["--swap-fields"])
} catch {
    fputs("BUFFER_LAYOUT result=fail \(error)\n", stderr)
    exit(1)
}
