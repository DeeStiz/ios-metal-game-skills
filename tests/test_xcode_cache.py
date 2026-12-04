"""Exercise the build wrapper with real Git worktrees and a stubbed xcrun."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


WRAPPER = (
    Path(__file__).resolve().parents[1]
    / "skills/agentic-ios-game-workflow/scripts/build_with_shared_xcode_cache.sh"
)


class XcodeCacheTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="xcode-cache-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.checkout = self.root / "checkout A"
        self.checkout.mkdir()
        self.git("init", "-q")
        (self.checkout / "source").write_text("fixture", encoding="utf-8")
        self.git("add", "source")
        self.git(
            "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgSign=false", "commit", "-qm", "Add fixture",
        )
        self.other = self.root / "checkout B"
        self.git("worktree", "add", "--detach", "-q", str(self.other), "HEAD")
        tools = self.root / "bin"
        tools.mkdir()
        xcrun = tools / "xcrun"
        xcrun.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\nexit "${FAKE_XCODE_STATUS:-0}"\n', encoding="utf-8")
        xcrun.chmod(0o755)
        self.cache = self.root / "shared cache"
        self.env = {
            **os.environ,
            "PATH": str(tools) + os.pathsep + os.environ["PATH"],
            "XCODE_SHARED_CACHE_DIR": str(self.cache),
            "XCODE_CACHE_MODE": "on",
            "XCODE_CACHE_DIAGNOSTICS": "1",
        }

    def git(self, *args):
        subprocess.run(
            ["git", *args], cwd=self.checkout, capture_output=True, check=True, timeout=10,
        )

    def run_wrapper(self, checkout, *args, **env):
        return subprocess.run(
            ["bash", str(WRAPPER), *args], cwd=checkout, env={**self.env, **env},
            capture_output=True, text=True, timeout=10,
        )

    def test_worktree_builds_share_only_the_compilation_cache(self):
        for checkout in [self.checkout, self.other]:
            with self.subTest(checkout=checkout.name):
                result = self.run_wrapper(checkout, "-scheme", "Example Game", "build")
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = result.stdout.splitlines()
                self.assertEqual(lines[:6], [
                    "xcodebuild", "-derivedDataPath", str(checkout / "DerivedData"),
                    "-scheme", "Example Game", "build",
                ])
                self.assertIn(f"COMPILATION_CACHE_CAS_PATH={self.cache}", lines)
                self.assertIn("COMPILATION_CACHE_ENABLE_DIAGNOSTIC_REMARKS=YES", lines)

    def test_comparison_mode_and_underlying_exit_status(self):
        result = self.run_wrapper(self.checkout, "build", XCODE_CACHE_MODE="off", FAKE_XCODE_STATUS="65")
        self.assertEqual(result.returncode, 65, result.stderr)
        self.assertIn("COMPILATION_CACHE_ENABLE_CACHING=NO", result.stdout)
        self.assertNotIn("COMPILATION_CACHE_CAS_PATH", result.stdout)
        self.assertIn("SWIFT_ENABLE_PROJECT_PREFIX_MAPPING=YES", result.stdout)

    def test_external_derived_data_override_is_rejected(self):
        result = self.run_wrapper(self.checkout, "-derivedDataPath", str(self.cache), "build")
        self.assertEqual(result.returncode, 2)
        self.assertIn("wrapper sets DerivedData", result.stderr)
        self.assertEqual(result.stdout, "")
