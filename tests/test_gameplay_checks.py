"""Run the standalone gameplay fixtures against good and deliberately broken cases."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
COLLISION = SKILLS / "game-destruction-physics/scripts/check_post_edit_collision.py"
LEVELS = SKILLS / "game-level-data"
GROUNDING = LEVELS / "scripts/sweep_level_grounding.py"


class GameplayCheckTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="gameplay-check-test-")
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)
        self.fixture = self.directory / "grounding"
        shutil.copytree(LEVELS / "fixtures/grounding", self.fixture)

    def run_check(self, script, *args):
        return subprocess.run(
            [sys.executable, str(script), *map(str, args)],
            cwd=self.directory, capture_output=True, text=True, timeout=10,
        )

    def test_post_edit_hit_and_bounded_cleanup(self):
        result = self.run_check(COLLISION)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("phase=first-after-edit hit=(4, 0) cellTests=5 worldRebuilds=0", result.stdout)
        self.assertIn("tick=1 probes=2 pending=3", result.stdout)
        self.assertIn("tick=3 probes=1 pending=0", result.stdout)

    def test_first_query_rebuild_fails_even_with_correct_hit(self):
        result = self.run_check(COLLISION, "--simulate-lazy-rebuild")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("first-after-edit revision=2", result.stderr)
        self.assertIn("hit=(4, 0) worldRebuilds=1", result.stderr)

    def test_default_grounding_catalog_from_another_directory(self):
        result = self.run_check(GROUNDING)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("loaded=2/2 checkedProps=3 failures=0", result.stdout)

    def test_grounding_reports_missing_level_and_floating_prop(self):
        (self.fixture / "base.json").unlink()
        level_path = self.fixture / "campaign/hillside.json"
        level = json.loads(level_path.read_text(encoding="utf-8"))
        level["props"][0]["min"][1] = 1.25
        level_path.write_text(json.dumps(level), encoding="utf-8")

        result = self.run_check(GROUNDING, self.fixture / "catalog.json")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("level=base.json error=", result.stderr)
        self.assertIn("level=campaign/hillside.json prop=platform floats gap=0.250m", result.stderr)
        self.assertIn("loaded=1/2 checkedProps=1 failures=2", result.stdout)

    def test_grounding_rejects_a_fallback_scene(self):
        shutil.copyfile(self.fixture / "base.json", self.fixture / "campaign/hillside.json")
        result = self.run_check(GROUNDING, self.fixture / "catalog.json")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("loaded id='base', expected id='hillside'", result.stderr)
        self.assertIn("loaded=1/2 checkedProps=2", result.stdout)

    def test_grounding_reports_no_support(self):
        level_path = self.fixture / "base.json"
        level = json.loads(level_path.read_text(encoding="utf-8"))
        level["props"][0]["min"][0] = 10
        level["props"][0]["max"][0] = 11
        level_path.write_text(json.dumps(level), encoding="utf-8")

        result = self.run_check(GROUNDING, self.fixture / "catalog.json")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("prop=crate no terrain under sampled footprint", result.stderr)
        self.assertIn("loaded=2/2", result.stdout)
