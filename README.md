# iOS Metal Game Skills

[![Validation on main](https://github.com/DeeStiz/ios-metal-game-skills/actions/workflows/validate.yml/badge.svg?branch=main&event=push)](https://github.com/DeeStiz/ios-metal-game-skills/actions/workflows/validate.yml?query=branch%3Amain+event%3Apush)

**This repository is genre-agnostic for native Swift and Metal games on iOS, iPadOS, and macOS.**
The examples focus on 3D games. An open-world game can use the same rendering and profiling
skills as a racer or platformer. Choose the skills that fit your game's features and architecture.

These Agent Skills work with Claude Code, OpenAI Codex, GitHub Copilot, Gemini CLI, Cursor and
any other agent that reads the open [Agent Skills](https://agentskills.io) format
(`SKILL.md` + optional `references/` and `scripts/`).

Practical engineering patterns include hosting Metal in SwiftUI, building a testable simulation,
and integrating native physics. These skills help an agent make implementation
and validation decisions; they do not provide a game engine or guarantee a particular visual
quality level. Art direction, assets, animation, accessibility and sustained device playtesting
remain part of shipping a polished game.

Case studies explain failure modes. Numerical thresholds, geometry budgets and quality ladders
are examples to calibrate for your content and devices, not portable performance promises.
Preserve your project's architecture and product decisions unless the requested change requires
revisiting them. Commands and app hooks labeled as examples need integration into your game.

For a native Mac game, start with the [macOS Metal host](skills/metal-game-architecture/references/native-macos-host.md)
and [local profiling commands](skills/metal-gpu-performance/references/profiling-commands.md).
The iOS Simulator automation and mobile deployment examples apply to iOS and iPadOS.

## Skills

| Skill | Use it when |
|---|---|
| [metal-game-architecture](skills/metal-game-architecture/SKILL.md) | structuring a Metal game: fixed-step authority, immutable snapshots, SwiftUI shell, in-process level switching |
| [metal-frame-pacing](skills/metal-frame-pacing/SKILL.md) | `CAMetalDisplayLink`, 30/60/120 Hz ranges, frozen 3D view, liveness watchdog |
| [metal-adaptive-quality](skills/metal-adaptive-quality/SKILL.md) | dynamic resolution, MetalFX temporal/spatial, device tiers, thermal state, blurry frames |
| [metal-gpu-performance](skills/metal-gpu-performance/SKILL.md) | frame time over budget: measurement, geometry, shadows, LOD, binds, hitches |
| [metal-render-debugging](skills/metal-render-debugging/SKILL.md) | rendering bugs, including Swift–Metal buffer layout, slot clobbering, fallback textures and z-fighting |
| [ios-game-launch-time](skills/ios-game-launch-time/SKILL.md) | tap-to-playable time, first-frame MetalFX prewarm, cooked-product disk cache and pipelines |
| [ios-game-simulator-automation](skills/ios-game-simulator-automation/SKILL.md) | letting agents build, launch, capture and play the game unattended |
| [metal-visual-regression](skills/metal-visual-regression/SKILL.md) | deterministic captures and image diffs that catch render regressions |
| [ios-game-device-telemetry](skills/ios-game-device-telemetry/SKILL.md) | diagnosing device-only problems from an on-device perf log |
| [game-level-data](skills/game-level-data/SKILL.md) | JSON levels with `extends`, a validation CLI, procedural generation, daily challenges |
| [game-destruction-physics](skills/game-destruction-physics/SKILL.md) | Jolt via a C bridge, tunnelable terrain, structural collapse, explosion hitches |
| [ios-game-feel](skills/ios-game-feel/SKILL.md) | recoil, haptics, audio, slow motion and readable enemies without breaking determinism |
| [game-center-integration](skills/game-center-integration/SKILL.md) | leaderboards, achievements, offline outbox, App Store Connect setup |
| [procedural-art-and-lod](skills/procedural-art-and-lod/SKILL.md) | code-built geometry, vegetation, LODs, impostors, colour targets and cooked texture validation |
| [agentic-ios-game-workflow](skills/agentic-ios-game-workflow/SKILL.md) | running a game repo with AI agents: AGENTS.md, tests, worktrees, evidence |

Bundled scripts:

- `skills/ios-game-simulator-automation/scripts/sim_smoke.sh`: build, install, launch, wait for
  a log line, then screenshot or record video in the Simulator.
- `skills/metal-visual-regression/scripts/vrt_compare.py`: compares frames tile by tile and
  flags possible fallback textures, sky holes, blowouts, flicker and z-fighting. Rejects incomplete
  capture sets and writes an HTML report. Baselines are never changed automatically.
- `skills/agentic-ios-game-workflow/scripts/run_tests.py`: a macOS XCTest-only SwiftPM runner for
  expensive shared fixtures. Rejects unsupported discovery; use standard `swift test` for Swift
  Testing or mixed-framework packages.

### First-frame checks

Run these commands from the repository root. The Swift checks use macOS and Xcode.
The buffer probe uses a Metal-capable GPU. For the cache check, add `--device` on a Mac
that supports temporal MetalFX to create a scaler and verify its reuse. The texture checker
requires Python 3.14 or newer.

```bash
xcrun swift skills/metal-render-debugging/scripts/check_buffer_layout.swift
xcrun swift skills/ios-game-launch-time/scripts/check_metalfx_cache.swift
python3 skills/procedural-art-and-lod/scripts/check_cooked_textures.py /path/to/Game.app
```

- The [buffer layout probe](skills/metal-render-debugging/references/swift-metal-buffer-layout.md)
  reads two Swift records on the GPU. Add `--swap-fields` to see a field-order mismatch.
- The [MetalFX cache check](skills/ios-game-launch-time/references/first-frame-metalfx-cache.md)
  exercises prewarm and lookup keys, and shows how to verify a cache hit on the first playable frame.
- The [cooked texture check](skills/procedural-art-and-lod/references/cooked-texture-validation.md)
  uses Python's standard library to check bundled ASTC KTX2 files against your cook catalog.
  The guide includes the catalog schema and an on-device normal-map check.

### Gameplay checks

Run these standard-library fixtures from the repository root with Python 3.14 or newer.

```bash
python3 skills/game-destruction-physics/scripts/check_post_edit_collision.py
python3 skills/game-level-data/scripts/sweep_level_grounding.py
```

- The [post-edit collision check](skills/game-destruction-physics/references/post-edit-collision-checks.md)
  compares hit results and work counts on the first query after an edit. Add
  `--simulate-lazy-rebuild` to see a correct hit fail the work budget.
- The [all-level grounding sweep](skills/game-level-data/references/all-level-grounding-sweep.md)
  checks a bundled catalog for missing levels and floating props, including placement on a slope.

### HUD and worktree checks

- The [HUD budget fixture](skills/metal-game-architecture/references/hud-layout-and-update-budgets.md)
  checks safe-area layout and observes which panels react to snapshot changes.
- The [Xcode cache helper](skills/agentic-ios-game-workflow/references/shared-xcode-compilation-cache.md)
  passes through your build arguments, keeps DerivedData local to each worktree, and shares a
  compilation cache for matching inputs.

## Install

Pick a tag from [GitHub Releases](https://github.com/DeeStiz/ios-metal-game-skills/releases) if you
need a pinned source version. Each release lists the changes included in that tag.

### Claude Code

```text
/plugin marketplace add DeeStiz/ios-metal-game-skills
/plugin install ios-metal-game-skills@ios-metal-game-skills
```

You can also copy the skills into `~/.claude/skills/` for your user, or `.claude/skills/` for one
project.

### Any agent (Claude, Codex, Copilot, Gemini)

```bash
git clone https://github.com/DeeStiz/ios-metal-game-skills.git
cd ios-metal-game-skills
scripts/install.sh                       # every supported agent, user level
scripts/install.sh --agent codex --link  # one agent, symlinked so `git pull` updates it
scripts/install.sh --project ~/Developer/MyGame --agent copilot  # into a repo's .github/skills
scripts/install.sh --agent codex --skill metal-frame-pacing --replace # back up, then replace
```

| Agent | User folder | Project folder |
|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| OpenAI Codex | `~/.agents/skills` (older builds: `~/.codex/skills`) | `.agents/skills` |
| GitHub Copilot | `~/.copilot/skills` | `.github/skills` |
| Gemini CLI | `~/.gemini/skills` | `.gemini/skills` |
| Others | check your tool's docs; many read `.agents/skills` | |

Existing skills are preserved by default, including local edits and symlinks. `--replace`
moves the old entry to a unique `.skill-backup.*` directory beside the skills directory, then
installs the replacement. The script prints the backup path. Review/remove backups yourself.
All requested skill names and agent names are validated before installation starts. Run only one
installer at a time per destination. `--project` requires an existing directory.

Each skill includes its own required scripts/references. Mentions of sibling skills are optional
further reading, so `--skill` can install a single topic. Script paths in a skill are relative to
its installed folder; invoke the full path when your working directory is the game repository.

Tools change their folders now and then. If yours isn't listed, copy `skills/<name>/` to wherever
it looks. The format is the same everywhere.

For agents without skill support, point them at [AGENTS.md](AGENTS.md). It lists every skill and
when to read it.

## How a skill loads

At startup the agent reads only each skill's `name` and `description`. When a task matches, it
loads the full `SKILL.md`, then opens `references/` or runs `scripts/` only when it needs them.
That keeps the context cost small even with all 15 installed.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to report an issue, add a skill example, and
verify a pull request. See the [changelog](CHANGELOG.md) for changes by release.

## Development and validation

Use Python 3.14 or newer. In these examples, `python3` should resolve to a supported interpreter.
The validation matrix covers Python 3.14 and 3.15.
The validator requires PyYAML. Image comparison and its tests require NumPy and Pillow.
Shell helpers require Bash. App and device workflows require macOS and Xcode.
VRT can run on other platforms against existing captures.

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
python3 scripts/validate_skills.py
bash -n scripts/install.sh skills/ios-game-simulator-automation/scripts/sim_smoke.sh
python3 -m unittest discover -s tests -v
# macOS/Xcode only: real temporary XCTest and Swift Testing packages
python3 tests/swift_integration.py
```

The unit suite uses temporary folders, generated image fixtures and mocked simulator commands;
it does not modify a live simulator or user-level skill installation. The macOS integration test
builds temporary Swift packages. The validation workflow includes structural and behavioral checks
on Linux and macOS, plus Swift integration on macOS. Syntax and metadata checks alone do not validate skill advice.

For an installed VRT skill alone, create a virtual environment with Python 3.14 or newer and install
`numpy` and `Pillow`. The XCTest runner uses only Python's standard library.

## License

MIT. See [LICENSE](LICENSE).
