"""Black-box checks for the exact CLI shipped with WorkKit. No third-party packages."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "workkit"
SCRIPT = PLUGIN / "scripts" / "workkit.py"


class WorkKitTests(unittest.TestCase):
    def call(self, *args, data="", status=0):
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], input=data,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("EXAMPLE_PRIVATE", result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if status:
            self.assertEqual(result.stdout, "")
            return
        return json.loads(result.stdout)

    def feed(self, kind, obj, status=0):
        return self.call(kind, "-", data=json.dumps(obj), status=status)

    def test_catalog(self):
        store = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text("utf-8"))
        entry, = [p for p in store["plugins"] if p["name"] == "workkit"]
        self.assertEqual((ROOT / entry["source"]).resolve(), PLUGIN)
        manifest = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text("utf-8"))
        self.assertEqual(entry["name"], manifest["name"])
        skills = list((PLUGIN / "skills").glob("*/SKILL.md"))
        self.assertEqual({s.parent.name for s in skills}, {"review", "cases", "tests", "pg", "plan", "oncall"})
        for path in skills:
            contents = path.read_text("utf-8")
            self.assertIn("disable-model-invocation: true", contents)
            self.assertNotIn("\nallowed-tools:", contents)
            self.assertNotIn("!" + chr(96), contents)
            self.assertIn("$ARGUMENTS", contents)

    def test_plan_demo(self):
        out = self.call("plan", "--demo")
        self.assertTrue(out["demo"])
        self.assertEqual(out["counts"], {"create": 1, "replace_destroy_first": 1, "unchanged": 1})
        self.assertEqual(out["changed_by_hint"]["iam/create"], 1)
        self.assertNotIn("google_", str(out))

    def test_plan_variants(self):
        actions = [["create", "delete"], ["delete"], ["forget"], ["EXAMPLE_PRIVATE"]]
        doc = {"format_version": "1.9", "complete": False, "resource_changes": [
            {"type": "EXAMPLE_PRIVATE", "change": {"actions": a}} for a in actions]}
        doc["resource_changes"][0]["previous_address"] = "EXAMPLE_PRIVATE"
        doc["resource_changes"][1]["change"]["importing"] = {"id": "EXAMPLE_PRIVATE"}
        out = self.feed("plan", doc)
        self.assertFalse(out["flags"]["complete"])
        self.assertEqual(out["resource_entries"], 4)
        self.assertEqual(out["counts"], {"replace_create_first": 1, "delete": 1, "forget": 1,
                                        "move_markers": 1, "import_markers": 1, "unknown_action": 1})

    def test_reject_state_and_future_format(self):
        for obj in [{"format_version": "1.0", "values": {}},
                    {"format_version": "2.0", "resource_changes": []},
                    {"format_version": "1.1", "resource_changes": [{"change": {"actions": []}}]}]:
            self.feed("plan", obj, status=2)

    def test_pg_demo(self):
        out = self.call("pg", "--demo")
        child = next(n for n in out["top_nodes"] if n["node"] == "1.2")
        self.assertEqual(child["inclusive_ms_approx"], 190)
        self.assertEqual(child["output_rows_approx"], 40000)
        self.assertEqual(child["filtered_rows_approx"], 120000)
        self.assertEqual(child["actual_over_estimate"], 40)

    def test_pg_estimate_and_unexecuted(self):
        for extra in ({}, {"Actual Loops": 0, "Actual Rows": 0}):
            node = {"Node Type": "EXAMPLE_PRIVATE", "Plan Rows": 0, **extra}
            item = self.feed("pg", [{"Plan": node}])["top_nodes"][0]
            self.assertNotIn("inclusive_ms_approx", item)
            self.assertNotIn("actual_over_estimate", item)
            self.assertEqual(item["kind"], "Other")

    def test_pg_truncation(self):
        root = {"Node Type": "Append", "Plans": [{"Node Type": "Sort"}] * 22}
        self.assertEqual(self.feed("pg", [{"Plan": root}])["omitted"], 3)

    def test_junit_demo(self):
        out = self.call("tests", "--demo")
        self.assertEqual(out["testcases"], 4)
        self.assertEqual(out["failure_groups"], {"assertion": 1, "timeout": 1})
        for key in ("passed", "skipped", "error", "failure"):
            self.assertEqual(out[key], 1)

    def test_junit_directory_and_namespaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            self.call("tests", tmp, status=2)
            (p / "TEST-a.xml").write_text('<testsuites xmlns="urn:junit"><testsuite>'
                                          '<testcase name="EXAMPLE_PRIVATE"><flakyFailure/>'
                                          '</testcase></testsuite></testsuites>', "utf-8")
            (p / "TEST-b.xml").write_text('<testsuite><testcase><error type="EXAMPLE_PRIVATE"/>'
                                          '</testcase></testsuite>', "utf-8-sig")
            (p / "other.xml").write_text("EXAMPLE_PRIVATE", "utf-8")
            out = self.call("tests", tmp)
            self.assertEqual((out["files"], out["testcases"], out["retry_markers"]), (2, 2, 1))

    def test_no_cases_is_visible(self):
        result = self.call("tests", "-", data='<testsuite tests="10" failures="1"/>')
        self.assertEqual(result["empty_files"], 1)
        self.assertEqual(result["testcases"], 0)

    def test_bad_inputs(self):
        for mode in ("pg", "plan", "tests"):
            self.call(mode, "-", data="EXAMPLE_PRIVATE", status=2)
        self.call("tests", "-", data='<!DOCTYPE x [<!ENTITY a "EXAMPLE_PRIVATE">]><testsuite/>', status=2)
        self.call("tests", "-", data="<report/>", status=2)
        self.call("pg", "--demo", "EXTRA", status=2)


if __name__ == "__main__":
    unittest.main()
