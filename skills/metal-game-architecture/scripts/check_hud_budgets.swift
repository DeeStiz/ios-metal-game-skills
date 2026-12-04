import CoreGraphics
import Foundation
import Observation
import Synchronization

struct Viewport {
    let name: String
    let safeArea: CGRect
    var obstructions: [CGRect] = []
}

struct Region {
    let name: String
    let rect: CGRect
}

struct BudgetError: Error, CustomStringConvertible {
    let description: String
    init(_ description: String) { self.description = description }
}

func gameplayArea(in safe: CGRect) -> CGRect {
    let width = min(safe.width * 0.3, 140)
    let height = min(safe.height * 0.25, 100)
    return CGRect(x: safe.midX - width / 2, y: safe.midY - height / 2,
                  width: width, height: height)
}

func layout(in viewport: Viewport, scale: CGFloat, overlap: Bool) -> [Region] {
    let safe = viewport.safeArea
    let gap: CGFloat = 8
    let objective = CGRect(x: safe.minX, y: safe.minY, width: 96 * scale, height: 36 * scale)
    var objectiveY = objective.minY
    for obstruction in viewport.obstructions where obstruction.intersects(objective) {
        objectiveY = max(objectiveY, obstruction.maxY + gap)
    }
    let minimapSize = 60 * scale
    let minimap = CGRect(x: safe.maxX - minimapSize, y: safe.minY,
                         width: minimapSize, height: minimapSize)
    let controlSize = 54 * scale
    let move = CGRect(x: safe.minX, y: safe.maxY - controlSize, width: controlSize, height: controlSize)
    let action = CGRect(x: safe.maxX - controlSize, y: move.minY, width: controlSize, height: controlSize)
    var vitals = CGRect(x: safe.midX - 42 * scale, y: safe.maxY - 32 * scale,
                        width: 84 * scale, height: 32 * scale)
    if let obstruction = viewport.obstructions.first(where: { $0.intersects(vitals) }) {
        let left = vitals.offsetBy(dx: obstruction.minX - gap - vitals.maxX, dy: 0)
        let right = vitals.offsetBy(dx: obstruction.maxX + gap - vitals.minX, dy: 0)
        if let candidate = [left, right].first(where: { rect in
            safe.contains(rect) && !move.intersects(rect) && !action.intersects(rect)
                && !viewport.obstructions.contains(where: { $0.intersects(rect) })
        }) {
            vitals = candidate
        }
    }
    var regions = [
        Region(name: "objective", rect: objective.offsetBy(dx: 0, dy: objectiveY - objective.minY)),
        Region(name: "minimap", rect: minimap),
        Region(name: "move", rect: move),
        Region(name: "action", rect: action),
        Region(name: "vitals", rect: overlap ? move : vitals),
    ]
    let notice = CGRect(x: safe.midX - 55 * scale, y: safe.minY,
                        width: 110 * scale, height: 24 * scale)
    if notice.minX >= objective.maxX + gap, notice.maxX <= minimap.minX - gap,
       !viewport.obstructions.contains(where: { $0.intersects(notice) }) {
        regions.append(Region(name: "notice", rect: notice))
    }
    return regions
}

func checkLayout(overlap: Bool) throws {
    let viewports = [
        Viewport(name: "compact portrait", safeArea: CGRect(x: 16, y: 24, width: 288, height: 544)),
        Viewport(name: "compact landscape", safeArea: CGRect(x: 16, y: 12, width: 568, height: 300),
                 obstructions: [CGRect(x: 16, y: 12, width: 95, height: 40)]),
        Viewport(name: "wide window", safeArea: CGRect(x: 20, y: 20, width: 860, height: 660)),
        Viewport(name: "partitioned window", safeArea: CGRect(x: 20, y: 20, width: 860, height: 580),
                 obstructions: [CGRect(x: 434, y: 20, width: 32, height: 580)]),
    ]
    let scales: [CGFloat] = [0.85, 1, 1.4]
    for viewport in viewports {
        let playArea = gameplayArea(in: viewport.safeArea)
        for scale in scales {
            let regions = layout(in: viewport, scale: scale, overlap: overlap)
            let context = "\(viewport.name), HUD scale \(scale)"
            for (index, region) in regions.enumerated() {
                guard viewport.safeArea.contains(region.rect),
                      !playArea.intersects(region.rect),
                      !viewport.obstructions.contains(where: { $0.intersects(region.rect) }) else {
                    throw BudgetError("\(context): \(region.name) violates a reserved area")
                }
                for other in regions.dropFirst(index + 1) where region.rect.intersects(other.rect) {
                    throw BudgetError("\(context): \(region.name) overlaps \(other.name)")
                }
            }
            let names = Set(regions.map(\.name))
            let essentials: Set<String> = ["objective", "minimap", "move", "action", "vitals"]
            guard essentials.isSubset(of: names) else {
                throw BudgetError("\(context): essential HUD region missing")
            }
            if viewport.name == "wide window", !names.contains("notice") {
                throw BudgetError("\(context): optional notice is missing despite available space")
            }
            if viewport.name == "compact portrait", scale == 1.4, names.contains("notice") {
                throw BudgetError("\(context): optional notice has no room")
            }
        }
    }
    print("HUD_LAYOUT result=pass viewports=\(viewports.count) scales=\(scales.count)")
}

struct Snapshot {
    var cameraTick = 0
    var vitals = 100
    var objective = "Reach the waypoint"
    var markerCount = 2
}

@MainActor
@Observable
final class HUD {
    private(set) var vitals = 100
    private(set) var objective = "Reach the waypoint"
    private(set) var markerCount = 2
    // Used only for the broad-observation regression in this fixture.
    private(set) var wholeSnapshot = Snapshot()

    func apply(_ snapshot: Snapshot, sharedObservation: Bool) {
        if sharedObservation { wholeSnapshot = snapshot }
        if vitals != snapshot.vitals { vitals = snapshot.vitals }
        if objective != snapshot.objective { objective = snapshot.objective }
        if markerCount != snapshot.markerCount { markerCount = snapshot.markerCount }
    }
}

@MainActor
func notifiedPanels(updates: [Snapshot], sharedObservation: Bool) -> Set<String> {
    let hud = HUD()
    let notifications = Mutex<Set<String>>([])
    let readers: [(String, () -> Void)] = [
        ("vitals", { _ = sharedObservation ? hud.wholeSnapshot.vitals : hud.vitals }),
        ("objective", { _ = sharedObservation ? hud.wholeSnapshot.objective : hud.objective }),
        ("minimap", { _ = sharedObservation ? hud.wholeSnapshot.markerCount : hud.markerCount }),
    ]
    for (panel, read) in readers {
        withObservationTracking(read) {
            _ = notifications.withLock { $0.insert(panel) }
        }
    }
    for update in updates {
        hud.apply(update, sharedObservation: sharedObservation)
    }
    return notifications.withLock { $0 }
}

@MainActor
func checkUpdates(sharedObservation: Bool) throws {
    let cameraFrames = (1...120).map { Snapshot(cameraTick: $0) }
    let cases: [(String, [Snapshot], Set<String>)] = [
        ("camera only", cameraFrames, []),
        ("identical", [Snapshot()], []),
        ("changed vitals", [Snapshot(vitals: 90)], ["vitals"]),
        ("changed objective", [Snapshot(objective: "Return to the start")], ["objective"]),
        ("changed marker count", [Snapshot(markerCount: 3)], ["minimap"]),
    ]
    for (name, updates, expected) in cases {
        let actual = notifiedPanels(updates: updates, sharedObservation: sharedObservation)
        guard actual == expected else {
            throw BudgetError("\(name): notified \(actual.sorted()), expected \(expected.sorted())")
        }
    }
    print("HUD_UPDATES result=pass cameraSnapshots=120 cameraNotifications=0 isolatedChanges=3")
}

let arguments = Array(CommandLine.arguments.dropFirst())
guard arguments.isEmpty || arguments == ["--simulate-overlap"] || arguments == ["--simulate-shared-observation"] else {
    fputs("usage: check_hud_budgets.swift [--simulate-overlap | --simulate-shared-observation]\n", stderr)
    exit(2)
}
do {
    try checkLayout(overlap: arguments == ["--simulate-overlap"])
    try MainActor.assumeIsolated {
        try checkUpdates(sharedObservation: arguments == ["--simulate-shared-observation"])
    }
} catch {
    fputs("HUD_BUDGETS result=fail \(error)\n", stderr)
    exit(1)
}
