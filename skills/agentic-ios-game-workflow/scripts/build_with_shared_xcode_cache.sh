#!/bin/bash
# Run from a Git checkout. Pass standard xcodebuild arguments.
set -euo pipefail

if [[ $# -eq 0 || "$1" == "--help" ]]; then
  cat <<'USAGE'
Usage: bash build_with_shared_xcode_cache.sh <xcodebuild arguments>
Uses checkout-local DerivedData and a shared Xcode compilation cache.
XCODE_SHARED_CACHE_DIR selects an absolute cache directory.
XCODE_CACHE_MODE=off disables caching for a comparison build.
XCODE_CACHE_DIAGNOSTICS=1 enables compiler cache diagnostics.
USAGE
  if [[ $# -eq 0 ]]; then exit 2; fi
  exit 0
fi

fail() { echo "build_with_shared_xcode_cache: $*" >&2; exit 2; }

for arg in "$@"; do
  case "$arg" in
    -derivedDataPath|-derivedDataPath=*|COMPILATION_CACHE_*=*)
      fail "the wrapper sets DerivedData and compilation cache options: $arg"
      ;;
  esac
done

root=$(git rev-parse --show-toplevel) || fail "run from a Git checkout"
root=$(cd "$root" && pwd -P)
derived="$root/DerivedData"
[[ ! -L "$derived" ]] || fail "DerivedData must be local to this checkout"

settings=(
  CLANG_ENABLE_PREFIX_MAPPING=YES
  CLANG_ENABLE_PROJECT_PREFIX_MAPPING=YES
  SWIFT_ENABLE_PREFIX_MAPPING=YES
  SWIFT_ENABLE_PROJECT_PREFIX_MAPPING=YES
)
case "${XCODE_CACHE_MODE:-on}" in
  on)
    cache="${XCODE_SHARED_CACHE_DIR:-$HOME/Library/Developer/Xcode/DerivedData/CompilationCache.noindex}"
    [[ "$cache" == /* ]] || fail "XCODE_SHARED_CACHE_DIR must be an absolute path"
    settings+=(
      COMPILATION_CACHE_ENABLE_CACHING=YES
      "COMPILATION_CACHE_CAS_PATH=$cache"
      COMPILATION_CACHE_LIMIT_SIZE=20G
    )
    ;;
  off) settings+=(COMPILATION_CACHE_ENABLE_CACHING=NO) ;;
  *) fail "XCODE_CACHE_MODE must be on or off" ;;
esac

case "${XCODE_CACHE_DIAGNOSTICS:-0}" in
  0) ;;
  1) settings+=(COMPILATION_CACHE_ENABLE_DIAGNOSTIC_REMARKS=YES) ;;
  *) fail "XCODE_CACHE_DIAGNOSTICS must be 0 or 1" ;;
esac

exec xcrun xcodebuild -derivedDataPath "$derived" "$@" "${settings[@]}"
