#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Szilvia Baráth
"""Check the catalogue tables against datapackage.json.

Run it from the top folder of the catalogue:

    python scripts/check.py            everyday check: errors stop a commit, open cells are only counted
    python scripts/check.py --release  release check: open cells and [confirm] notes are errors too

Needs Python 3.8 or later and nothing else.
"""
import csv, json, re, sys
from pathlib import Path

_DIR = Path(__file__).resolve().parent
# The folder with datapackage.json: the script's own folder on Drive, its parent in the repository.
HERE = _DIR if (_DIR / "datapackage.json").exists() else _DIR.parent
RELEASE = "--release" in sys.argv
# Cells that must be filled before a release, per table.
FILL_BEFORE_RELEASE = {"paradata": ["decided_by", "attribution_basis"]}

errors, open_cells, confirms = [], [], []


def err(table, row, column, message):
    errors.append(f"{table}.csv, row {row}, {column}: {message}")


def load(resource):
    path = HERE / resource["path"]
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        errors.append(f"{path.name}: not saved as UTF-8. Save it again as 'CSV UTF-8'.")
        return [], []
    if text.startswith("﻿"):
        text = text[1:]
    rows = list(csv.reader(text.splitlines()))
    return rows[0], rows[1:]


def check_value(value, field):
    kind = field.get("type", "string")
    if kind == "integer" and not re.fullmatch(r"-?\d+", value):
        return "should be a whole number"
    if kind == "number" and not re.fullmatch(r"-?\d+(\.\d+)?", value):
        return "should be a number with a point, for example 1.35"
    c = field.get("constraints", {})
    if "enum" in c and value not in c["enum"]:
        return "'" + value + "' is not one of: " + ", ".join(c["enum"])
    if "pattern" in c and not re.fullmatch(c["pattern"].strip("^$"), value):
        return "'" + value + "' does not have the expected form"
    return None


package = json.loads((HERE / "datapackage.json").read_text(encoding="utf-8"))
tables = {}
for resource in package["resources"]:
    if "schema" not in resource:  # not a table (the Linked Art records)
        continue
    name, schema = resource["name"], resource["schema"]
    header, rows = load(resource)
    expected = [f["name"] for f in schema["fields"]]
    if header != expected:
        errors.append(f"{name}.csv: the columns differ from datapackage.json.\n  found:    {header}\n  expected: {expected}")
        continue
    seen, records = set(), []
    for n, row in enumerate(rows, start=2):  # row 1 is the header
        if len(row) != len(expected):
            err(name, n, "-", f"has {len(row)} cells, expected {len(expected)}")
            continue
        record = dict(zip(expected, row))
        records.append(record)
        for field in schema["fields"]:
            col, value = field["name"], record[field["name"]]
            if value != value.strip():
                err(name, n, col, "has a space at the start or the end")
            if chr(8212) in value:
                err(name, n, col, "contains an em dash")
            if chr(8211) in value:
                err(name, n, col, "contains an en dash; write a hyphen")
            if "[confirm" in value:
                confirms.append(f"{name}.csv, row {n}, {col}")
            if value == "":
                if field.get("constraints", {}).get("required"):
                    err(name, n, col, "is empty and must be filled")
                elif col in FILL_BEFORE_RELEASE.get(name, []):
                    open_cells.append(f"{name}.csv, row {n}, {col}")
                continue
            problem = check_value(value, field)
            if problem:
                err(name, n, col, problem)
        key = record[schema["primaryKey"]]
        if key in seen:
            err(name, n, schema["primaryKey"], f"'{key}' is used twice")
        seen.add(key)
    tables[name] = records

# Links between the tables.
work_ids = {r["work_id"] for r in tables.get("works", [])}
titles = {r["work_id"]: r["title"] for r in tables.get("works", [])}
hang_work = {r["hang_id"]: r["work_id"] for r in tables.get("hang", [])}
source_ids = {r["source_id"] for r in tables.get("sources", [])}


def related(cell):
    """Ids named in related_ids. Reads short forms such as 'ap-w01, 02, 09 to 14'."""
    ids, prefix = [], None
    for part in re.split(r"[;,]", cell):
        part = part.strip()
        m = re.fullmatch(r"(ap-[wh])?(\d{2})(?: to (ap-[wh])?(\d{2}))?", part)
        if not m:
            continue
        prefix = m.group(1) or prefix
        if prefix is None:
            continue
        last = int(m.group(4) or m.group(2))
        ids += [f"{prefix}{k:02d}" for k in range(int(m.group(2)), last + 1)]
    return ids


# A video left out of the open dataset must not have its address in it.
# The private sheet keeps the addresses, so an export can bring them back.
for n, r in enumerate(tables.get("works", []), start=2):
    if "left out of the open dataset" in r["video_note"].lower() and r["video_url"]:
        err("works", n, "video_url", f"is filled, but video_note says {r['work_id']} is left out of the open dataset. Empty the cell")

for n, r in enumerate(tables.get("hang", []), start=2):
    if r["work_id"] not in work_ids:
        err("hang", n, "work_id", f"'{r['work_id']}' is not in works.csv")
    elif r["work_title"] != titles[r["work_id"]]:
        err("hang", n, "work_title", f"is '{r['work_title']}', but works.csv has '{titles[r['work_id']]}' for {r['work_id']}")
    for sid in re.findall(r"\bS\d{2}\b", r["evidence"]):
        if sid not in source_ids:
            err("hang", n, "evidence", f"'{sid}' is not in sources.csv")
decision_ids = {r["decision_id"] for r in tables.get("paradata", [])}
for n, r in enumerate(tables.get("paradata", []), start=2):
    for sid in [s.strip() for s in r["source_ids"].split(";") if s.strip()]:
        if sid not in source_ids:
            err("paradata", n, "source_ids", f"'{sid}' is not in sources.csv")
    for rid in related(r["related_ids"]):
        wid = hang_work.get(rid, rid)
        if rid.startswith("ap-h") and rid not in hang_work:
            err("paradata", n, "related_ids", f"'{rid}' is not in hang.csv")
        elif wid not in work_ids:
            err("paradata", n, "related_ids", f"'{rid}' is not in works.csv")
        elif titles[wid] not in r["related_titles"]:
            err("paradata", n, "related_titles", f"does not name '{titles[wid]}' ({rid})")
    for did in re.findall(r"ap-d\d{2,3}", r["related_ids"]):
        if did not in decision_ids:
            err("paradata", n, "related_ids", f"'{did}' is not in paradata.csv")
    if r["decided_by"] and not r["attribution_basis"]:
        err("paradata", n, "attribution_basis", "is empty although decided_by is filled")
# Technical record and questions.
tool_ids = {r["tool_id"] for r in tables.get("tools", [])}
step_ids = {r["step_id"] for r in tables.get("process", [])}
hang_ids = set(hang_work)


def listed(cell):
    return [part.strip() for part in cell.split(";") if part.strip()]


for n, r in enumerate(tables.get("process", []), start=2):
    for tid in listed(r["tool_ids"]):
        if tid != "not recorded" and tid not in tool_ids:
            err("process", n, "tool_ids", f"'{tid}' is not in tools.csv")
    for sid in listed(r["source_ids"]):
        if sid not in source_ids:
            err("process", n, "source_ids", f"'{sid}' is not in sources.csv")
    for did in listed(r["related_decisions"]):
        if did not in decision_ids:
            err("process", n, "related_decisions", f"'{did}' is not in paradata.csv")
# References: the works they name.
for n, r in enumerate(tables.get("references", []), start=2):
    for wid in listed(r["related_works"]):
        if wid not in work_ids:
            err("references", n, "related_works", f"'{wid}' is not in works.csv")
known = work_ids | hang_ids | decision_ids | source_ids | tool_ids | step_ids
# Words allowed in questions.about besides ids and table names.
TOPICS = {"credits"}
open_questions = {"artist": 0, "reconstructor": 0}
for n, r in enumerate(tables.get("questions", []), start=2):
    for ref in listed(r["about"]):
        if not ref.endswith(".csv") and ref not in known and ref not in TOPICS:
            err("questions", n, "about", f"'{ref}' is not an id in any table, a table name or a topic word ({', '.join(sorted(TOPICS))})")
    if r["for"] == "artist" and not r["question_hu"]:
        err("questions", n, "question_hu", "is empty although the question is for the artist")
    if r["status"] == "answered" and not (r["answer"] and r["answered_on"]):
        err("questions", n, "answer", "an answered question needs its answer and its date")
    if r["status"] == "open" and r["for"] in open_questions:
        open_questions[r["for"]] += 1

# Every work must be placed at least once.
placed = {r["work_id"] for r in tables.get("hang", [])}
for wid in sorted(work_ids - placed):
    errors.append(f"works.csv: {wid} has no row in hang.csv")

if RELEASE:
    errors += [f"{c}: still empty" for c in open_cells]
    errors += [f"{c}: still has a [confirm] note" for c in confirms]

# A spreadsheet error exported as text (#ERROR!, #REF!, #N/A ...) is never a value.
SHEET_ERROR = re.compile(r"^#(ERROR!|REF!|N/A|VALUE!|NAME\?|DIV/0!|NUM!|NULL!)")
for name, records in tables.items():
    for n, r in enumerate(records, start=2):
        for column, cell in r.items():
            if cell and SHEET_ERROR.match(cell.strip()):
                err(name, n, column, f"spreadsheet error '{cell.strip()}'. Fix the formula in the Sheet and export again.")

for name, records in tables.items():
    print(f"{name}.csv: {len(records)} rows")
print(f"Cells still to fill before a release: {len(open_cells)}")
print(f"Cells with a [confirm] note: {len(confirms)}")
if "questions" in tables:
    print(f"Questions still open: {open_questions['artist']} for the artist, {open_questions['reconstructor']} for the reconstructor")
if errors:
    print(f"\n{len(errors)} problem(s):")
    for e in errors:
        print("  - " + e)
    sys.exit(1)
print("\nNo problems found." + ("" if RELEASE else " Run with --release before you publish."))
