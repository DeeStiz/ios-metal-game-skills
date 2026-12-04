"""Exercise the bundle gate with synthetic header bytes, independent of a GPU or encoder."""

import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "skills/procedural-art-and-lod/scripts/check_cooked_textures.py"


class CookedTextureTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="cooked-texture-test-")
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.bundle = self.root / "Sample Game.app"
        self.catalog_dir = self.bundle / "CookedTextures"
        self.path = self.catalog_dir / "Revisions/r1/tile.ktx2"
        self.path.parent.mkdir(parents=True)
        # Only the header is needed for this test. Khronos validates container conformance
        # in the cook, before the asset is hashed for the bundle gate.
        self.header = struct.pack(
            "<12s13I2Q", b"\xabKTX 20\xbb\r\n\x1a\n", 165, 1, 64, 64, 0, 0, 1, 7, 0, 0, 0, 0, 0, 0, 0,
        )
        self.path.write_bytes(self.header)
        self.entry = {
            "path": "tile.ktx2",
            "semantic": "normal-rgb",
            "width": 64,
            "height": 64,
            "levels": 7,
            "vk_format": 165,
            "sha256": hashlib.sha256(self.header).hexdigest(),
        }
        self.catalog = {"schema_version": 1, "revision": "r1", "textures": [self.entry]}

    def run_checker(self, *arguments):
        (self.catalog_dir / "catalog.json").write_text(json.dumps(self.catalog), encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(CHECKER), str(self.bundle), *arguments],
            capture_output=True, text=True, timeout=10,
        )

    def assert_rejected(self, diagnostic):
        result = self.run_checker()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(diagnostic, result.stderr)

    def test_matching_revision_and_texture_pass(self):
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("result=pass revision=r1 textures=1", result.stdout)

    def test_stale_revision_and_replaced_payload_fail(self):
        self.catalog["revision"] = "r2"
        self.assert_rejected("revision r2, asset tile.ktx2")
        self.catalog["revision"] = "r1"
        self.path.write_bytes(self.header + b"changed")
        self.assert_rejected("SHA-256 differs")

    def test_consistent_bundle_fails_if_the_cook_selected_a_newer_revision(self):
        result = self.run_checker("--expected-revision", "r2")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("bundled revision r1 differs from expected revision r2", result.stderr)

    def test_wrong_mip_count_and_normal_format_fail(self):
        self.entry["levels"] = 6
        self.assert_rejected("KTX2 header differs: 64x64, levels=7")
        self.entry["levels"] = 7
        self.entry["vk_format"] = 166
        self.assert_rejected("normal-rgb is incompatible with vk_format 166")

    def test_traversal_and_external_symlink_fail(self):
        self.entry["path"] = "../tile.ktx2"
        self.assert_rejected("path escapes its bundle directory")
        self.entry["path"] = "tile.ktx2"
        self.path.unlink()
        outside = self.root / "tile.ktx2"
        outside.write_bytes(self.header)
        self.path.symlink_to(outside)
        self.assert_rejected("path escapes its bundle directory")
