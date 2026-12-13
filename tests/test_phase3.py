"""Phase 3 regression tests: canonical schemas, presets, project tree, validation, revisions, and legacy migration."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import project_store


class TestProjectStoreAndSchemas(unittest.TestCase):
    def test_create_project_tree_and_presets(self):
        with tempfile.TemporaryDirectory() as td:
            proj_dir = project_store.create_project_tree(
                "Haunted Banyan Tree",
                base_dir=Path(td),
                style_preset="vector-suspense",
                mode="director",
            )
            for sub in project_store.PROJECT_SUBDIRS:
                self.assertTrue((proj_dir / sub).is_dir(), f"Missing subdir {sub}")
            proj = json.loads((proj_dir / "project.json").read_text(encoding="utf-8"))
            ok, errs = project_store.validate_project_data(proj)
            self.assertTrue(ok, f"Unexpected validation errors: {errs}")
            self.assertEqual(proj["stylePreset"], "vector-suspense")

        for pid in project_store.VALID_PRESETS:
            preset = project_store.load_preset(pid)
            self.assertEqual(preset["id"], pid)

    def test_migrate_all_examples_and_legacy_demos(self):
        sources = list((REPO_ROOT / "examples").glob("*.json")) + [
            REPO_ROOT / "assets" / "demo" / "project.json",
            REPO_ROOT / "assets" / "demo" / "first-light.json",
        ]
        for src in sources:
            raw = json.loads(src.read_text(encoding="utf-8-sig"))
            migrated = project_store.migrate_project_data(raw, default_id=src.stem)
            ok, errs = project_store.validate_project_data(migrated)
            self.assertTrue(ok, f"Migration failed for {src.name}: {errs}")

        fl = json.loads((REPO_ROOT / "assets" / "demo" / "first-light.json").read_text(encoding="utf-8-sig"))
        fl_v3 = project_store.migrate_project_data(fl, default_id="first-light")
        self.assertEqual(len(fl_v3["scenes"]), 1)
        self.assertEqual(len(fl_v3["scenes"][0]["shots"]), 4)
        self.assertEqual(len(fl_v3["scenes"][0]["lines"]), 3)

    def test_validation_rejects_broken_project_rig_and_screenplay(self):
        ok, _ = project_store.validate_project_data({"schemaVersion": "2.0"})
        self.assertFalse(ok)

        bad_rig = {
            "schemaVersion": "1.0",
            "characterId": "hero",
            "viewId": "front",
            "jointStyle": "ink_seam",
            "bones": [{"id": "forearm", "parentBone": "missing_upper_arm", "partId": "forearm", "pivotX": 0, "pivotY": 0, "layerIndex": 1}],
        }
        ok_rig, rig_errs = project_store.validate_rig_data(bad_rig)
        self.assertFalse(ok_rig)
        self.assertTrue(any("missing_upper_arm" in e for e in rig_errs))

        good_rig = {
            "schemaVersion": "1.0",
            "characterId": "hero",
            "viewId": "front",
            "jointStyle": "tholu_rivet",
            "bones": [
                {"id": "torso", "parentBone": None, "partId": "torso", "pivotX": 0, "pivotY": 0, "layerIndex": 1},
                {"id": "head", "parentBone": "torso", "partId": "head", "pivotX": 0, "pivotY": -50, "layerIndex": 2},
            ],
        }
        ok_good_rig, good_errs = project_store.validate_rig_data(good_rig)
        self.assertTrue(ok_good_rig, good_errs)

        ok_sp, _ = project_store.validate_screenplay_data({
            "schemaVersion": "1.0",
            "title": "Test",
            "language": "hi-IN",
            "characters": [],
            "locations": [],
            "scenes": [{"sceneId": "s1", "locationId": "loc1", "shots": [{}]}],
        })
        self.assertTrue(ok_sp)

    def test_atomic_save_and_revision_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = Path(td) / "project.json"
            v1 = project_store.migrate_project_data({"title": "V1", "characters": {}, "scenes": [{"id": "s1", "title": "One"}]})
            v2 = project_store.migrate_project_data({"title": "V2", "characters": {}, "scenes": [{"id": "s1", "title": "Two"}]})
            project_store.atomic_save_project(pfile, v1)
            project_store.atomic_save_project(pfile, v2)

            revs = project_store.list_revisions(pfile)
            self.assertEqual(len(revs), 1)
            rolled = project_store.rollback_revision(pfile, revs[0])
            self.assertEqual(rolled["title"], "V1")
            self.assertEqual(json.loads(pfile.read_text(encoding="utf-8"))["title"], "V1")


if __name__ == "__main__":
    unittest.main()
