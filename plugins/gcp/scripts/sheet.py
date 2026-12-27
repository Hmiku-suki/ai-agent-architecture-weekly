"""Read only an explicitly selected visible XLSX range. No links, formula evaluation or macros."""
import argparse
import json
from pathlib import Path
import posixpath
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile
import zlib


def require(test):
    if not test:
        raise ValueError("unsupported sheet or range")


def xml(archive, name):
    info = archive.getinfo(name)
    require(info.file_size <= 16 * 1024 * 1024)
    data = archive.read(info).decode("utf-8-sig")
    require("<!DOCTYPE" not in data.upper() and "<!ENTITY" not in data.upper() and "\x00" not in data)
    return ET.fromstring(data)


def position(cell):
    m = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,6})", cell)
    require(m)
    x = 0
    for ch in m[1]:
        x = x * 26 + ord(ch) - 64
    require(x <= 16384 and int(m[2]) <= 1048576)
    return x, int(m[2])


def rich(el):
    return "".join((t.text or "") for t in el.findall("./{*}t") + el.findall("./{*}r/{*}t"))


def extract(archive, title, area):
    start, end = area.split(":")
    x1, y1 = position(start)
    x2, y2 = position(end)
    require(x2 >= x1 and y2 >= y1 and (x2 - x1 + 1) * (y2 - y1 + 1) <= 500)
    wb = xml(archive, "xl/workbook.xml")
    sheet, = [s for s in wb.findall("./{*}sheets/{*}sheet") if s.get("name") == title]
    require(sheet.get("state", "visible") == "visible")
    rid, = [v for k, v in sheet.attrib.items() if k.endswith("}id")]
    rels = xml(archive, "xl/_rels/workbook.xml.rels")
    rel, = [r for r in rels if r.get("Id") == rid]
    require(rel.get("TargetMode", "Internal") == "Internal" and rel.get("Type", "").endswith("/worksheet"))
    target = posixpath.normpath(posixpath.join("/xl", rel.attrib["Target"]))
    require(re.fullmatch(r"/xl/worksheets/[\w.-]+\.xml", target))
    doc = xml(archive, target[1:])
    hidden = [(int(c.attrib["min"]), int(c.attrib["max"])) for c in doc.findall("./{*}cols/{*}col")
              if c.get("hidden", "").lower() in ("1", "true")]
    strings = None
    cells = {}
    budget = 48000
    for row in doc.findall("./{*}sheetData/{*}row"):
        if row.get("hidden", "").lower() in ("1", "true"):
            continue
        for c in row.findall("./{*}c"):
            ref = c.attrib["r"]
            x, y = position(ref)
            if not (x1 <= x <= x2 and y1 <= y <= y2) or any(a <= x <= b for a,b in hidden):
                continue
            value = c.findtext("./{*}v", "")
            if c.find("./{*}f") is not None:
                value = "[formula omitted]"
            elif c.get("t") == "s":
                if strings is None:
                    strings = xml(archive, "xl/sharedStrings.xml").findall("./{*}si")
                index = int(value)
                require(0 <= index < len(strings))
                value = rich(strings[index])
            elif c.get("t") == "inlineStr":
                value = rich(c.find("./{*}is"))
            if value:
                budget -= len(value)
                require(budget >= 0 and ref not in cells)
                cells[ref] = value
    return {"sheet":title, "range":area, "cells":cells, "raw_values_only":True}


def main():
    p = argparse.ArgumentParser()
    for key in ("file", "sheet", "area"):
        p.add_argument(key)
    a = p.parse_args()
    try:
        path = Path(a.file)
        require(path.suffix.lower() == ".xlsx" and path.stat().st_size <= 32 * 1024 * 1024)
        with ZipFile(path) as archive:
            data = extract(archive, a.sheet, a.area)
        print(json.dumps(data, ensure_ascii=True))
    except (ValueError, OSError, TypeError, AttributeError, KeyError, IndexError, ET.ParseError,
            BadZipFile, RuntimeError, zlib.error, EOFError, OverflowError):
        p.exit(2, "Cannot read this XLSX selection. Check visible sheet, range, size or export a clean CSV.\n")


if __name__ == "__main__":
    main()
