"""Black-box checks of plugin packaging, demo output and rejection of unsound inputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/gcp"
EX = PLUGIN / "examples"


class GcpChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)

    def call(self, *args, script="gcp.py", fail=False):
        p = subprocess.run([sys.executable, "-I", str(PLUGIN/"scripts"/script), *args], cwd=self.cwd,
                           capture_output=True, text=True, timeout=10)
        self.assertEqual(p.returncode, 2 if fail else 0, p.stderr)
        self.assertNotIn("EXAMPLE_PRIVATE", p.stdout+p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        if fail:
            self.assertFalse(p.stdout)
            return
        return json.loads(p.stdout)

    def data(self, obj):
        f = self.cwd / "input.json"
        f.write_text(json.dumps(obj))
        return f

    def test_catalog(self):
        m = json.loads((ROOT/".claude-plugin/marketplace.json").read_text("utf-8"))
        self.assertEqual(len(m["plugins"]),len({p["name"] for p in m["plugins"]}))
        entry, = [p for p in m["plugins"] if p["name"]=="gcp"]
        self.assertEqual((ROOT/entry["source"]).resolve(), PLUGIN)
        config = json.loads((PLUGIN/".claude-plugin/plugin.json").read_text("utf-8"))
        self.assertEqual(config["name"], "gcp")
        self.assertFalse({"hooks","mcpServers","dependencies"} & config.keys())
        files = list((PLUGIN/"skills").glob("*/SKILL.md"))
        self.assertEqual({p.parent.name for p in files}, set("start setup review flow map drift terraform test".split()))
        for f in files:
            s = f.read_text("utf-8")
            for fragment in ["name: "+f.parent.name, "disable-model-invocation: true", "$ARGUMENTS",
                             "${CLAUDE_PLUGIN_ROOT}/GUIDE.md"]:
                self.assertIn(fragment, s)
            self.assertNotIn("allowed-tools:", s)
            self.assertNotIn("!"+chr(96), s)

    def test_diagrams(self):
        for name in ("flow", "map"):
            f = self.cwd / (name+".drawio")
            self.call("draw", EX/(name+".json"), f)
            doc = ET.parse(f)
            nodes = {v.get("id") for v in doc.findall(".//mxCell[@vertex='1']")}
            edges = doc.findall(".//mxCell[@edge='1']")
            self.assertGreaterEqual(len(edges), 3)
            for edge in edges:
                self.assertTrue({edge.get("source"),edge.get("target")} <= nodes)
            data = f.read_bytes()
            self.call("draw", EX/(name+".json"), f, fail=True)
            self.assertEqual(data,f.read_bytes())

    def test_bad_edges_and_overlap(self):
        spec = json.loads((EX/"map.json").read_text("utf-8"))
        spec["edges"][0][0] = "unknown"
        self.call("draw", self.data(spec), "x.drawio", fail=True)
        spec["edges"] = []
        spec["nodes"][0][2:4] = spec["nodes"][1][2:4]
        self.call("draw", self.data(spec), "x.drawio", fail=True)
        self.assertFalse((self.cwd/"x.drawio").exists())

    def test_plan(self):
        r = self.call("plan", EX/"plan.json")
        self.assertEqual(r["actions"], {"destroy_first":1,"create":1,"unchanged":1})
        self.assertEqual(r["changed_groups"]["iam/create"],1)
        self.assertNotIn("google_",str(r))
        self.assertNotIn("EXAMPLE_PRIVATE",str(r))

    def test_untrusted_plan(self):
        self.call("plan", self.data({"format_version":"1.2","values":{}}),fail=True)
        r = self.call("plan",self.data({"format_version":"1.2","complete":False,"resource_changes":[
            {"type":"EXAMPLE_PRIVATE","change":{"actions":["EXAMPLE_PRIVATE"]}}]}))
        self.assertEqual(r["actions"],{"unknown":1})
        self.assertFalse(r["flags"]["complete"])

    def test_asset_diff(self):
        r = self.call("diff",EX/"target.json",EX/"observed.json")
        self.assertEqual(r["matched_names"],1)
        self.assertEqual(r["only_target"]["count"],1)
        self.assertEqual(r["only_observed"]["count"],1)
        self.assertIn("asia-northeast1",r["only_target"]["sample"][0])
        self.assertNotIn("location",str(r))

    def test_incomplete_or_ambiguous_scope(self):
        for bad in [{"nextPageToken":"EXAMPLE_PRIVATE","assets":[]},[{"name":"x"}],
                    [{"name":"//compute.googleapis.com/same"}]*2]:
            self.call("diff",EX/"target.json",self.data(bad),fail=True)

    def test_xlsx(self):
        file = self.cwd / "sample.xlsx"
        with ZipFile(file,"w") as z:
            z.writestr("xl/workbook.xml", '<workbook xmlns:r="urn:rel"><sheets><sheet name="基本設計" r:id="rId1"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="rId1" Type="urn:r/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr("xl/sharedStrings.xml", "<sst><si><t>東京</t></si></sst>")
            z.writestr("xl/worksheets/sheet1.xml", """<worksheet xmlns="urn:test"><cols><col min="4" max="4" hidden="1"/></cols>
              <sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>dev</t></is></c>
              <c r="C1"><f>EXAMPLE_PRIVATE</f><v>EXAMPLE_PRIVATE</v></c><c r="D1"><v>EXAMPLE_PRIVATE</v></c>
              <c r="E1"><v>EXAMPLE_PRIVATE</v></c></row><row r="2" hidden="1"><c r="A2"><v>EXAMPLE_PRIVATE</v></c></row>
              </sheetData></worksheet>""")
        out = self.call(file,"基本設計","A1:D2",script="sheet.py")
        self.assertEqual(out["cells"],{"A1":"東京","B1":"dev","C1":"[formula omitted]"})
        self.call(file,"基本設計","A1:A501",script="sheet.py",fail=True)
        self.call(file,"missing","A1:A2",script="sheet.py",fail=True)
