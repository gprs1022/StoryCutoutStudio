"""Phase 2 regression tests: Adobe Animate FLA/XFL importer & security checks."""
import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import fla_importer

DOM_XML = """<?xml version="1.0" encoding="utf-8"?>
<DOMDocument xmlns="http://ns.adobe.com/xfl/2008/" width="1920" height="1080" frameRate="24" backgroundColor="#1B1A33">
  <timelines>
    <DOMTimeline name="Scene 1">
      <layers>
        <DOMLayer name="Arjun_Rig" layerType="normal" visible="true">
          <frames>
            <DOMFrame index="0" duration="24" name="idle">
              <elements>
                <DOMSymbolInstance libraryItemName="char_body" symbolType="graphic">
                  <matrix><Matrix tx="960" ty="540"/></matrix>
                  <transformationPoint><Point x="0" y="120"/></transformationPoint>
                </DOMSymbolInstance>
              </elements>
            </DOMFrame>
          </frames>
        </DOMLayer>
      </layers>
    </DOMTimeline>
  </timelines>
</DOMDocument>
"""

BODY_XML = """<?xml version="1.0" encoding="utf-8"?>
<DOMSymbolItem xmlns="http://ns.adobe.com/xfl/2008/" name="char_body" symbolType="graphic">
  <timeline>
    <DOMTimeline name="char_body">
      <layers>
        <DOMLayer name="HeadLayer">
          <frames>
            <DOMFrame index="0" duration="1">
              <elements>
                <DOMSymbolInstance libraryItemName="head_front" symbolType="graphic">
                  <matrix><Matrix tx="0" ty="-140"/></matrix>
                  <transformationPoint><Point x="50" y="95"/></transformationPoint>
                </DOMSymbolInstance>
              </elements>
            </DOMFrame>
          </frames>
        </DOMLayer>
        <DOMLayer name="RightArmLayer">
          <frames>
            <DOMFrame index="0" duration="1">
              <elements>
                <DOMSymbolInstance libraryItemName="right_upper_arm" symbolType="graphic">
                  <matrix><Matrix a="0.98" b="0.1" c="-0.1" d="0.98" tx="42" ty="-80"/></matrix>
                  <transformationPoint><Point x="12" y="14"/></transformationPoint>
                </DOMSymbolInstance>
              </elements>
            </DOMFrame>
          </frames>
        </DOMLayer>
      </layers>
    </DOMTimeline>
  </timeline>
</DOMSymbolItem>
"""

HEAD_XML = """<?xml version="1.0" encoding="utf-8"?>
<DOMSymbolItem xmlns="http://ns.adobe.com/xfl/2008/" name="head_front" symbolType="graphic">
  <timeline>
    <DOMTimeline name="head_front">
      <layers>
        <DOMLayer name="FaceShape">
          <frames>
            <DOMFrame index="0" duration="1">
              <elements><DOMShape/></elements>
            </DOMFrame>
          </frames>
        </DOMLayer>
      </layers>
    </DOMTimeline>
  </timeline>
</DOMSymbolItem>
"""


class TestFlaImporter(unittest.TestCase):
    def test_imports_valid_fla_zip_without_mutating_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fla_path = root / "sample_ref.fla"
            with zipfile.ZipFile(fla_path, "w") as zf:
                zf.writestr("DOMDocument.xml", DOM_XML)
                zf.writestr("LIBRARY/char_body.xml", BODY_XML)
                zf.writestr("LIBRARY/head_front.xml", HEAD_XML)

            before_sha = hashlib.sha256(fla_path.read_bytes()).hexdigest()
            ref_out = root / "ref_profile"
            profile_path = fla_importer.import_fla_reference(fla_path, ref_out)
            after_sha = hashlib.sha256(fla_path.read_bytes()).hexdigest()

            self.assertEqual(before_sha, after_sha)
            self.assertTrue(profile_path.is_file())

            profile = json.loads(profile_path.read_text(encoding="utf-8"))
            self.assertTrue(profile["observedOnly"])
            self.assertEqual(profile["document"]["width"], 1920)
            self.assertEqual(profile["document"]["frameRate"], 24.0)
            self.assertEqual(profile["symbolCount"], 2)
            self.assertEqual(profile["source"]["sha256"], before_sha)
            self.assertIn("head", profile["bodyPartOrganization"])
            self.assertIn("char_body", [s["name"] for s in profile["symbols"]])

            body_sym = next(s for s in profile["symbols"] if s["name"] == "char_body")
            self.assertEqual(body_sym["nestedSymbols"], ["head_front", "right_upper_arm"])
            self.assertEqual(len(body_sym["registrationPoints"]), 2)
            self.assertEqual(body_sym["registrationPoints"][0]["point"], {"x": 50.0, "y": 95.0})

    def test_rejects_fake_fla_svg_or_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fake_svg = root / "fake.fla"
            fake_svg.write_text("<svg></svg>", encoding="utf-8")
            with self.assertRaises(ValueError):
                fla_importer.import_fla_reference(fake_svg, root / "out1")

            bad_zip = root / "no_dom.fla"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("not_xfl.txt", "hello")
            with self.assertRaises(ValueError):
                fla_importer.import_fla_reference(bad_zip, root / "out2")

    def test_blocks_zip_slip_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            evil_fla = root / "evil.fla"
            with zipfile.ZipFile(evil_fla, "w") as zf:
                zf.writestr("../escape.txt", "boom")
                zf.writestr("DOMDocument.xml", DOM_XML)
            with self.assertRaises(ValueError):
                fla_importer.import_fla_reference(evil_fla, root / "out")

    def test_missing_data_never_invented(self):
        with tempfile.TemporaryDirectory() as td:
            xfl = Path(td) / "minimal_xfl"
            xfl.mkdir()
            (xfl / "DOMDocument.xml").write_text(
                '<DOMDocument width="1280" height="720" frameRate="30"/>',
                encoding="utf-8",
            )
            profile = fla_importer.analyze_xfl_dir(xfl)
            self.assertEqual(profile["symbolCount"], 0)
            self.assertIn("library_symbols", profile["missingObservedData"])
            self.assertIn("symbol_registration_points", profile["missingObservedData"])
            self.assertIn("main_timelines", profile["missingObservedData"])


if __name__ == "__main__":
    unittest.main()
