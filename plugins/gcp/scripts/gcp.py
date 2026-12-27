"""Offline helpers for the Claude Code gcp plugin. Python 3.9+, stdlib only."""
import argparse
import collections
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


def check(ok):
    if not ok:
        raise ValueError("invalid evidence")


def read(path):
    with Path(path).open("rb") as stream:
        data = stream.read(32 * 1024 * 1024 + 1)
    check(len(data) <= 32 * 1024 * 1024)
    return json.loads(data.decode("utf-8-sig"))


def asset_names(obj):
    if isinstance(obj, dict):
        check(not obj.get("nextPageToken") and not obj.get("next_page_token"))
        obj = obj.get("assets", obj.get("results"))
    check(isinstance(obj, list))
    names = set()
    for item in obj:
        check(isinstance(item, dict))
        name = item.get("name")
        check(isinstance(name, str) and re.fullmatch(r"//[A-Za-z0-9.-]+/[^\s\x00-\x1f]+", name))
        check(name not in names)
        names.add(name)
    return names


def compare(target, observed):
    want, have = asset_names(target), asset_names(observed)
    out = {"matched_names": len(want & have)}
    for key, group in [("only_target", want - have), ("only_observed", have - want)]:
        out[key] = {"count": len(group), "sample": sorted(group)[:40]}
    return out


def plan(obj):
    check(isinstance(obj, dict) and re.fullmatch(r"1\.\d+", str(obj.get("format_version"))))
    changes = obj.get("resource_changes")
    check(isinstance(changes, list) and "values" not in obj)
    counts = collections.Counter()
    kinds = collections.Counter()
    warnings = collections.Counter()
    labels = {("create",): "create", ("delete",): "delete", ("update",): "update",
              ("no-op",): "unchanged", ("read",): "read", ("forget",): "forget",
              ("delete", "create"): "destroy_first", ("create", "delete"): "create_first"}
    for rc in changes:
        check(isinstance(rc, dict) and isinstance(rc.get("change"), dict))
        change = rc["change"]
        actions = change.get("actions")
        check(isinstance(actions, list) and actions and all(isinstance(a, str) for a in actions))
        label = labels.get(tuple(actions), "unknown")
        counts[label] += 1
        if rc.get("previous_address"):
            warnings["moved"] += 1
        if change.get("importing") is not None:
            warnings["imports"] += 1
        if label == "unchanged":
            continue
        kind = str(rc.get("type", ""))
        group = next((tag for tag, pattern in [
            ("iam", r"_iam_|service_account"), ("network", r"network|firewall|dns|forwarding|route"),
            ("ai", r"vertex_ai|discovery_engine|notebooks"), ("storage", r"storage|sql_|bigquery"),
            ("compute", r"cloud_run|container_cluster|compute_instance")] if re.search(pattern, kind)), "other")
        kinds[group + "/" + label] += 1
    return {"entries": len(changes), "actions": counts, "changed_groups": kinds, "markers": warnings,
            "flags": {k: obj[k] if type(obj.get(k)) is bool else None for k in ("complete", "errored", "applyable")},
            "deferred": bool(obj.get("deferred_changes")), "drift": bool(obj.get("resource_drift")),
            "action_invocations": bool(obj.get("action_invocations"))}


def label(s):
    check(isinstance(s, str) and len(s) <= 90 and all(c.isprintable() or c == "　" for c in s))
    return s


def render(spec):
    colors = {"service": ("#E8F0FE","#1967D2"), "network": ("#E0F2F1","#00796B"),
              "identity": ("#FFF3E0","#AD5800"), "data": ("#F3E8FD","#8430CE"),
              "decision": ("#FFF8DC","#A56800"), "end": ("#E6F4EA","#188038")}
    lines = {"flow":"strokeColor=#1967D2;endArrow=block;",
             "ref":"strokeColor=#526273;dashed=1;endArrow=open;",
             "iam":"strokeColor=#AD5800;dashed=1;dashPattern=2 4;endArrow=classic;"}
    check(isinstance(spec, dict))
    nodes, edges = spec.get("nodes"), spec.get("edges")
    check(isinstance(nodes, list) and 1 <= len(nodes) <= 100 and isinstance(edges, list) and len(edges) <= 200)
    root = ET.Element("mxfile", host="app.diagrams.net")
    page = ET.SubElement(root, "diagram", name=label(spec.get("title")))
    model = ET.SubElement(page, "mxGraphModel", grid="1", page="0")
    cells = ET.SubElement(model, "root")
    ET.SubElement(cells, "mxCell", id="0")
    ET.SubElement(cells, "mxCell", id="1", parent="0")
    def vertex(key, text, x, y, w, h, style):
        cell = ET.SubElement(cells, "mxCell", id=key, vertex="1", parent="1",
                             value=label(text), style="html=0;whiteSpace=wrap;fontColor=#172B4D;" + style)
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as":"geometry"})
    vertex("title", spec["title"], 36, 20, 800, 40, "text;align=left;fontSize=21;fontStyle=1;")
    vertex("legend", "Flow ━   Reference - -   IAM ···", 36, 64, 550, 24, "text;align=left;fontSize=13;")
    keys, positions = set(), set()
    for row in nodes:
        check(isinstance(row, list) and len(row) == 5)
        key, text, r, c, kind = row
        check(isinstance(key, str) and re.fullmatch(r"[A-Za-z][\w-]{0,47}", key) and key not in keys)
        check(type(r) is int and type(c) is int and 0 <= r < 100 and 0 <= c < 12 and (r,c) not in positions)
        check(kind in colors and label(text).strip())
        keys.add(key)
        positions.add((r,c))
        bg, stroke = colors[kind]
        shape = "rhombus;" if kind == "decision" else "rounded=1;arcSize=14;"
        vertex("n-"+key, text, 40+c*320, 116+r*176, 210, 88,
               f"{shape}fillColor={bg};strokeColor={stroke};strokeWidth=2;fontSize=14;")
    for i, row in enumerate(edges):
        check(isinstance(row, list) and len(row) == 4)
        src, dst, text, kind = row
        check(src in keys and dst in keys and kind in lines)
        edge = ET.SubElement(cells, "mxCell", id=f"e{i}", parent="1", edge="1", source="n-"+src,
                             target="n-"+dst, value=label(text),
                             style="edgeStyle=orthogonalEdgeStyle;html=0;strokeWidth=2;labelBackgroundColor=#FFFFFF;"+lines[kind])
        ET.SubElement(edge, "mxGeometry", relative="1", **{"as":"geometry"})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, args in {"draw": ["spec","output"], "diff": ["target","observed"], "plan": ["input"]}.items():
        cmd = sub.add_parser(name)
        for arg in args:
            cmd.add_argument(arg)
    a = p.parse_args()
    try:
        if a.cmd == "draw":
            data = render(read(a.spec))
            check(Path(a.output).suffix == ".drawio")
            with Path(a.output).open("xb") as stream:
                stream.write(data)
            result = {"created": True}
        elif a.cmd == "diff":
            result = compare(read(a.target), read(a.observed))
        else:
            result = plan(read(a.input))
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except FileExistsError:
        p.exit(2, "Destination exists. Choose a new .drawio path.\n")
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError):
        p.exit(2, "Cannot process input. Check schema, pagination, size and paths.\n")


if __name__ == "__main__":
    main()
