# Share the Xcode compilation cache across worktrees

Keep DerivedData in each checkout and point build commands at one compilation cache on the
same Mac. Independent DerivedData directories keep each checkout's products, indexes, and
intermediate build state local. Compilation caching can reuse compiler outputs when a second
checkout has matching inputs. [Xcode compilation caching](https://developer.apple.com/documentation/xcode-release-notes/xcode-26-release-notes)

## Run the helper

Use an Xcode toolchain with compilation caching, such as Xcode 26 or newer. Run this from the
worktree with your Xcode project. Substitute your project and scheme, or pass `-workspace`
for a workspace build.

```bash
bash /path/to/skill/scripts/build_with_shared_xcode_cache.sh \
  -project MyGame.xcodeproj -scheme MyGame -configuration Debug \
  -destination 'generic/platform=iOS Simulator' build
```

The helper puts `DerivedData/` under that Git checkout. Add it to the game repo's ignore rules.
The cache defaults to `~/Library/Developer/Xcode/DerivedData/CompilationCache.noindex`.
Use `XCODE_SHARED_CACHE_DIR` to point both checkouts at the same absolute path. The helper sets a
`20G` cache limit and enables Clang and Swift prefix mapping. It passes your arguments through
to `xcodebuild` and preserves its exit status. Use `XCODE_CACHE_MODE=off` for a comparison build
with compilation caching disabled. [Xcode build settings](https://developer.apple.com/documentation/xcode/build-settings-reference)

## Check reuse across fresh worktrees

1. Start with three clean worktrees at the same commit and a fresh temporary cache directory.
   Keep the Xcode toolchain, SDK, architecture, scheme, destination, and build configuration
   fixed. The generic Simulator destination builds without booting a simulator.
2. Build the first checkout with caching off. Build the second with caching on to populate the
   temporary cache. Build the third with the same cache path. Give each run its own log and
   enable `XCODE_CACHE_DIAGNOSTICS=1`. For example, from the second and third checkouts, run the
   same build command with these environment variables set.

   ```bash
   export XCODE_SHARED_CACHE_DIR="/absolute/path/to/temporary-cache"
   export XCODE_CACHE_DIAGNOSTICS=1
   ```

3. Check each build's exit status, then inspect hit and miss diagnostics in its log. The reuse
   run should show hits with fresh checkout-local DerivedData. Compiler and driver messages
   can refer to the same task, so count one diagnostic form consistently if comparing counts.
   Compare repeated timings if claiming a speedup. The compiler cache covers compilation work.
   Linking, scripts, asset cooking, and packaging still need their own measurements.
4. In the reuse checkout, edit one representative source file and measure that first edit and
   the next warm incremental edit. A cache-served build can leave less local incremental state,
   so the first edit can cost more than later edits. Include that cost when choosing a default
   for busy worktrees.

## Diagnose misses

- Check that both builds used the same settings and cache directory. Cache keys can differ
  across SDKs, flags, or configuration. Switching cache settings in an existing DerivedData
  directory can itself rebuild targets.
- Compare compiler invocations for checkout-specific inputs such as absolute generated header
  paths, module maps, or a Swift package name derived from the checkout name. Use canonical
  worktree paths when checking prefix maps. Fix the path-sensitive input where it is generated.
  If a Swift target needs a stable package identity, set it on the target that owns it and verify
  package-access semantics in the archive configuration.
- Keep a stable Xcode build mode for the comparison. Evaluate whole-module optimization and
  Release archives independently on the project's toolchain.
