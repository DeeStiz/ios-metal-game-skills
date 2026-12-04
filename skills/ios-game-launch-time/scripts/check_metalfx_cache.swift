import Foundation
import Metal
import MetalFX

struct Surface: Hashable {
    let width: Int
    let height: Int
    let format: MTLPixelFormat
}

// This fixture uses a fixed temporal-scaler configuration.
struct TemporalScalerKey: Hashable {
    let color: Surface
    let output: Surface
    let depthFormat: MTLPixelFormat
    let motionFormat: MTLPixelFormat

    func makeDescriptor() -> MTLFXTemporalScalerDescriptor {
        let descriptor = MTLFXTemporalScalerDescriptor()
        descriptor.inputWidth = color.width
        descriptor.inputHeight = color.height
        descriptor.outputWidth = output.width
        descriptor.outputHeight = output.height
        descriptor.colorTextureFormat = color.format
        descriptor.outputTextureFormat = output.format
        descriptor.depthTextureFormat = depthFormat
        descriptor.motionTextureFormat = motionFormat
        return descriptor
    }
}

func temporalKey(sceneColor: Surface, scalerOutput: Surface) -> TemporalScalerKey {
    TemporalScalerKey(color: sceneColor, output: scalerOutput,
                      depthFormat: .depth32Float, motionFormat: .rg16Float)
}

func expect(_ condition: Bool, _ message: String) {
    guard condition else {
        fputs("METALFX_CACHE result=fail \(message)\n", stderr)
        exit(1)
    }
}

let arguments = Array(CommandLine.arguments.dropFirst())
guard arguments.isEmpty || arguments == ["--device"] else {
    fputs("usage: check_metalfx_cache.swift [--device]\n", stderr)
    exit(2)
}

let sceneColor = Surface(width: 512, height: 288, format: .rgba16Float)
let scalerOutput = Surface(width: 640, height: 360, format: .rgba16Float)
let drawable = Surface(width: 640, height: 360, format: .bgra8Unorm)
let warmed = temporalKey(sceneColor: sceneColor, scalerOutput: scalerOutput)
let live = temporalKey(sceneColor: sceneColor, scalerOutput: scalerOutput)
let descriptor = warmed.makeDescriptor()

expect(descriptor.colorTextureFormat == sceneColor.format, "descriptor uses the wrong scene format")
expect(descriptor.outputTextureFormat == scalerOutput.format, "descriptor uses the wrong scaler output format")
expect(descriptor.depthTextureFormat == .depth32Float && descriptor.motionTextureFormat == .rg16Float,
       "descriptor depth or motion format differs")
expect(descriptor.inputWidth == 512 && descriptor.inputHeight == 288, "descriptor input extent differs")
expect(descriptor.outputWidth == 640 && descriptor.outputHeight == 360, "descriptor output extent differs")

// Model a completed prewarm. A real cache inserts only after scaler creation succeeds.
var ready: Set<TemporalScalerKey> = []
expect(!ready.contains(live), "pending prewarm counted as ready")
ready.insert(warmed)
expect(ready.contains(live), "first frame missed a compatible prewarm")

let wrongInput = Surface(width: sceneColor.width, height: sceneColor.height, format: drawable.format)
let wrongPrewarm = temporalKey(sceneColor: wrongInput, scalerOutput: scalerOutput)
expect(!Set([wrongPrewarm]).contains(live), "accepted prewarm keyed by the drawable format")

let resizedOutput = Surface(width: 800, height: 450, format: scalerOutput.format)
let resized = temporalKey(sceneColor: sceneColor, scalerOutput: resizedOutput)
expect(!ready.contains(resized), "reused a scaler with an incompatible output extent")
print("METALFX_CACHE result=pass pending=miss sameConfig=hit drawableFormat=miss resized=miss")

if arguments == ["--device"] {
    guard let device = MTLCreateSystemDefaultDevice(),
          MTLFXTemporalScalerDescriptor.supportsDevice(device) else {
        fputs("METALFX_CACHE result=unavailable temporal MetalFX is unavailable on this device\n", stderr)
        exit(2)
    }
    guard let scaler = descriptor.makeTemporalScaler(device: device) else {
        fputs("METALFX_CACHE result=fail scaler creation failed\n", stderr)
        exit(1)
    }
    let deviceCache = [warmed: scaler]
    expect(deviceCache[live] === scaler, "device cache did not return the prewarmed scaler")
    print("METALFX_CACHE result=pass deviceLookup=readyHit")
}
