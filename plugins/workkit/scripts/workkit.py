"""Local, read-only summaries. Only counts, allowlisted labels and metrics leave the parser."""
import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

LIMIT = 64 * 1024 * 1024
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
SAMPLES = {"plan": "plan.json", "pg": "pg.json", "tests": "TEST-sample.xml"}


def require(ok):
    if not ok:
        raise ValueError()


def read_text(path):
    if path == "-":
        data = sys.stdin.buffer.read(LIMIT + 1)
    else:
        p = Path(path)
        require(not p.is_symlink() and p.is_file())
        with p.open("rb") as f:
            data = f.read(LIMIT + 1)
    require(len(data) <= LIMIT and b"\0" not in data)
    return data.decode("utf-8-sig")


ACTIONS = {("no-op",): "unchanged", ("create",): "create", ("delete",): "delete",
           ("update",): "update", ("read",): "read", ("forget",): "forget",
           ("delete", "create"): "replace_destroy_first",
           ("create", "delete"): "replace_create_first",
           ("create", "forget"): "create_then_forget"}


def plan(data):
    require(isinstance(data, dict) and re.fullmatch(r"1\.\d+", data["format_version"]))
    # State output can also have a format_version. Never treat it as an empty plan.
    require("values" not in data and any(k in data for k in
            ("resource_changes", "planned_values", "output_changes")))
    counts, groups = Counter(), Counter()
    changes = data.get("resource_changes", [])
    require(isinstance(changes, list))
    for item in changes:
        change = item["change"]
        acts = change["actions"]
        require(isinstance(acts, list) and acts and all(isinstance(a, str) for a in acts))
        kind = ACTIONS.get(tuple(acts), "unknown_action")
        counts[kind] += 1
        if change.get("importing") is not None:
            counts["import_markers"] += 1
        if item.get("previous_address") is not None:
            counts["move_markers"] += 1
        if kind == "unchanged":
            continue
        resource = item.get("type", "")
        require(isinstance(resource, str))
        group = "other"
        for token, label in (("_iam_", "iam"), ("_firewall", "network"),
                             ("_network", "network"), ("_sql_", "database"),
                             ("_storage_bucket", "storage"), ("_kms_", "keys")):
            if token in resource:
                group = label
                break
        groups[group + "/" + kind] += 1
    flags = {f: data.get(f) for f in ("errored", "complete", "applyable")}
    require(all(v is None or type(v) is bool for v in flags.values()))
    other = {}
    for field, cls in (("resource_drift", list), ("deferred_changes", list),
                       ("output_changes", dict), ("action_invocations", list)):
        require(isinstance(data.get(field, cls()), cls))
        other[field] = len(data.get(field, cls()))
    return {"resource_entries": len(changes), "counts": dict(counts),
            "changed_by_hint": dict(groups), "flags": flags, "other_entries": other}


NODES = set("Seq Scan|Index Scan|Index Only Scan|Bitmap Heap Scan|Bitmap Index Scan|CTE Scan|"
            "Subquery Scan|Function Scan|Foreign Scan|Values Scan|WorkTable Scan|Nested Loop|"
            "Hash|Hash Join|Merge Join|Aggregate|Group|Sort|Incremental Sort|Limit|Append|"
            "Merge Append|Materialize|Memoize|Gather|Gather Merge|WindowAgg|Unique|Result|"
            "Recursive Union|SetOp|ModifyTable|LockRows|BitmapAnd|BitmapOr".split("|"))


def metric(node, key):
    value = node.get(key)
    require(value is None or (type(value) in (float, int) and math.isfinite(value) and value >= 0))
    return value


def pg(data):
    require(isinstance(data, list) and len(data) == 1)
    doc = data[0]
    stack, rows = [("1", doc["Plan"])], []
    while stack:
        path, node = stack.pop()
        name = node["Node Type"]
        require(isinstance(name, str))
        item = {"node": path, "kind": name if name in NODES else "Other"}
        for key, out in (("Plan Rows", "estimated_per_loop"), ("Actual Loops", "loops"),
                         ("Actual Rows", "actual_per_loop"), ("Total Cost", "cost"),
                         ("Temp Read Blocks", "temp_read"), ("Temp Written Blocks", "temp_written")):
            value = metric(node, key)
            if value is not None:
                item[out] = value
        loops = item.get("loops", 0)
        if loops:
            for key, out in (("Actual Rows", "output_rows_approx"),
                             ("Actual Total Time", "inclusive_ms_approx"),
                             ("Rows Removed by Filter", "filtered_rows_approx")):
                val = metric(node, key)
                if val is not None:
                    item[out] = round(val * loops, 3)
            if item.get("estimated_per_loop") and "actual_per_loop" in item:
                item["actual_over_estimate"] = round(item["actual_per_loop"] / item["estimated_per_loop"], 4)
        rows.append(item)
        children = node.get("Plans", [])
        require(isinstance(children, list))
        stack.extend((path + "." + str(i + 1), child) for i, child in enumerate(children))
    rows.sort(key=lambda r: (r.get("inclusive_ms_approx", -1), r.get("cost", 0)), reverse=True)
    return {"execution_ms": metric(doc, "Execution Time"), "nodes": len(rows),
            "omitted": max(0, len(rows) - 20), "top_nodes": rows[:20]}


def tag(element):
    return element.tag.rsplit("}", 1)[-1]


def tests(path):
    paths = [path]
    if path != "-" and Path(path).is_dir():
        require(not Path(path).is_symlink())
        paths = sorted(Path(path).glob("TEST-*.xml"))
    require(0 < len(paths) <= 2000)
    counts, reasons = Counter(), Counter()
    empty_files = 0
    for file in paths:
        raw = read_text(file)
        require("<!DOCTYPE" not in raw.upper() and "<!ENTITY" not in raw.upper())
        root = ET.fromstring(raw)
        require(tag(root) in ("testsuite", "testsuites"))
        cases = [case for case in root.iter() if tag(case) == "testcase"]
        if not cases:
            empty_files += 1
        for case in cases:
            fields = {tag(child): child for child in case}
            status = next((s for s in ("error", "failure", "skipped") if s in fields), "passed")
            counts[status] += 1
            if fields.keys() & {"flakyFailure", "flakyError", "rerunFailure", "rerunError"}:
                counts["retry_markers"] += 1
            if status in ("failure", "error"):
                exc = fields[status].get("type", "").rsplit(".", 1)[-1]
                group = "other"
                for suffix, label in (("TimeoutException", "timeout"), ("AssertionError", "assertion"),
                                      ("AssertionFailedError", "assertion"), ("SQLException", "sql"),
                                      ("NullPointerException", "null_pointer"), ("ConnectException", "connect")):
                    if exc.endswith(suffix):
                        group = label
                        break
                reasons[group] += 1
    stats = {s: counts[s] for s in ("passed", "skipped", "failure", "error")}
    return {"files": len(paths), "empty_files": empty_files, "testcases": sum(stats.values()), **stats,
            "retry_markers": counts["retry_markers"], "failure_groups": dict(reasons)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kind", choices=SAMPLES)
    cli.add_argument("input", nargs="?", help="file, JUnit directory, or - for standard input")
    cli.add_argument("--demo", action="store_true", help="run on bundled synthetic input")
    args = cli.parse_args()
    if args.demo == bool(args.input):
        cli.error("provide either an input or --demo")
    path = EXAMPLES / SAMPLES[args.kind] if args.demo else args.input
    try:
        if args.kind == "tests":
            result = tests(path)
        else:
            data = json.loads(read_text(path))
            result = {"pg": pg, "plan": plan}[args.kind](data)
        print(json.dumps({"workkit": args.kind, "demo": args.demo, **result},
                         sort_keys=True, allow_nan=False))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError,
            RecursionError, ET.ParseError, LookupError):
        print("Cannot summarize. Check input type, UTF-8, paths and 64 MiB limit per file.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
