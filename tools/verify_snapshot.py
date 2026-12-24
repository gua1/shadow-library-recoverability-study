"""Verify a descriptor snapshot offline.

    python3 tools/verify_snapshot.py SNAPSHOT_DIR [--catalog FILE] [--parent PARENT_SNAPSHOT_DIR]

FILE is the pinned catalog: the upstream JSON, or cases/case-1/torrents.tsv from this repository.
Prints one JSON report; its checked_against_ fields are true only for a comparison that ran to its end, and not_canonical
counts descriptors that are valid but not in bencoding's canonical form, which is no failure. Exit 0: every check passed.
1: at least one failed. 2: usage, or a file that cannot be read. The snapshot format is in notes/snapshot-format.md.
Reads files only.
"""

import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import sys

import snapshot_lib as lib


SCHEMA = pathlib.Path(__file__).resolve().parent.parent / "schemas" / "snapshot-summary-v1.schema.json"
PARENT_FIELDS = {"parent_snapshot", "parent_pack_sha256", "parent_manifest_sha256"}


def check_sums(d, problems):
    lines = (d / "SHA256SUMS").read_text().splitlines()
    want = dict(reversed(line.split("  ", 1)) for line in lines if "  " in line)
    if tuple(want) != lib.SUMMED or len(lines) != len(lib.SUMMED):
        problems.append("SHA256SUMS does not list pack.bin, manifest.tsv and summary.json in that order")
    for name in lib.SUMMED:
        if lib.file_sha256(d / name) != want.get(name):
            problems.append(f"{name}: SHA-256 differs from SHA256SUMS")


def check_slices(d, rows, problems):
    """Check every descriptor. Returns how many are valid but not in canonical form."""
    counts, not_canonical = collections.Counter(), 0
    with open(d / "pack.bin", "rb") as pack:
        for r in rows:
            data = pack.read(r["info_len"])  # slices are back to back, which read_manifest has checked
            counts["descriptor_cut_short"] += len(data) != r["info_len"]
            counts["sha1_differs"] += hashlib.sha1(data).hexdigest() != r["btih"]
            counts["sha256_differs"] += hashlib.sha256(data).hexdigest() != r["info_sha256"]
            fault, canonical = lib.read_bencode(data)
            counts["not_one_dictionary"] += fault is not None
            not_canonical += fault is None and not canonical
        counts["bytes_after_last_slice"] = len(pack.read())
    problems += [f"{k}: {v}" for k, v in counts.items() if v]
    return not_canonical


def check_catalog(rows, summary, path, problems):
    catalog = lib.read_catalog(path)
    if pathlib.Path(path).suffix == ".json" and lib.file_sha256(path) != summary["catalog"]["sha256"]:
        problems.append("summary.json catalog.sha256 is not this catalog's")
    differs = 0
    for r in rows:
        c = catalog.get(r["btih"], {"status": "out_of_catalog", "group": "", "size": 0})
        differs += (r["catalog"], r["group"], r["data_size"]) != (c["status"], c["group"], c["size"])
    if differs:
        problems.append(f"manifest rows that disagree with the catalog: {differs}")
    mine = lib.recount(catalog, {r["btih"] for r in rows})
    for k in ("active_ids", "active_bytes", "obsolete_ids"):
        if summary["catalog"][k] != mine[k]:
            problems.append(f"summary.json catalog.{k}: {summary['catalog'][k]}, recounted {mine[k]}")
    for k in ("active_held", "active_held_bytes", "active_missing", "active_missing_bytes", "by_group"):
        if summary[k] != mine[k]:
            problems.append(f"summary.json {k} differs from the recount")
    in_order = sorted(mine["by_group"], key=lambda g: -mine["by_group"][g]["active"])  # stable: ties keep the catalog's order
    if pathlib.Path(path).suffix == ".json" and list(summary["by_group"]) != in_order:
        problems.append("summary.json by_group does not keep the catalog's order in a tie")


def name_parts(name):
    """(number, minute) from a snapshot's name. Raises ValueError if the minute is not a real one."""
    first, minute = name.split("-")
    return int(first[1:]), datetime.datetime.strptime(minute, "%Y%m%dT%H%MZ")


def check_summary(d, rows, summary, problems):
    wrong = lib.schema_problems(summary, json.loads(SCHEMA.read_text()))
    if len(PARENT_FIELDS & set(summary)) not in (0, len(PARENT_FIELDS)):
        wrong.append("some of the parent's three fields are missing")
    if wrong:
        problems += [f"summary.json {w}" for w in wrong]
        return  # the counts below need every field, of the right type
    if (d / "summary.json").read_bytes() not in [json.dumps(summary, indent=1, ensure_ascii=a).encode() for a in (True, False)]:
        problems.append("summary.json is not indented by one space without a final newline, or repeats a key")
    number, minute = name_parts(d.name)
    if datetime.datetime.strptime(summary["frozen_utc"], "%Y-%m-%dT%H:%M:%SZ") < minute:
        problems.append("summary.json frozen_utc is before the minute in the snapshot's name")
    if "parent_snapshot" in summary:
        parent_number, parent_minute = name_parts(summary["parent_snapshot"])
        if parent_number >= number or parent_minute > minute:
            problems.append("summary.json parent_snapshot is not an earlier snapshot")
    groups, whole = summary["by_group"], summary["catalog"]
    sizes = [g["active"] for g in groups.values()]
    if sizes != sorted(sizes, reverse=True):
        problems.append("summary.json by_group does not run from most active entries to fewest")
    status = collections.Counter(r["catalog"] for r in rows)
    held = {g: [0, 0] for g in groups}
    for r in rows:
        if r["catalog"] == "active":
            entry = held.setdefault(r["group"], [0, 0])
            entry[0] += 1
            entry[1] += r["data_size"]
    if held != {g: [v["held"], v["held_bytes"]] for g, v in groups.items()}:
        problems.append("summary.json by_group's held counts differ from the manifest's")
    if any(not 0 < g["active"] >= g["held"] or g["bytes"] < g["held_bytes"] or (g["active"] == g["held"] and g["bytes"] != g["held_bytes"]) for g in groups.values()):
        problems.append("summary.json by_group has a collection with no active entry, more held than active, or all held but not all bytes")
    if whole["obsolete_ids"] < status["obsolete"]:
        problems.append("summary.json catalog.obsolete_ids is less than the obsolete rows held")
    for name, added_up in (("active_ids", sum(sizes)), ("active_bytes", sum(g["bytes"] for g in groups.values()))):
        if whole[name] != added_up:
            problems.append(f"summary.json catalog.{name}: {whole[name]}, by_group adds up to {added_up}")
    mine = {
        "snapshot_id": d.name,
        "verified_info": {s: status[s] for s in lib.STATUSES},
        "active_by_source_type": dict(collections.Counter(r["source_type"] for r in rows if r["catalog"] == "active")),
        "pack_bytes": sum(r["info_len"] for r in rows),
        "active_held": status["active"],
        "active_held_bytes": sum(b for _, b in held.values()),
        "active_missing": whole["active_ids"] - status["active"],
        "active_missing_bytes": whole["active_bytes"] - sum(b for _, b in held.values()),
    }
    problems += [f"summary.json {k}: {summary[k]!r}, recounted {v!r}" for k, v in mine.items() if summary[k] != v]


def check_parent(rows, summary, parent, problems):
    old = lib.read_manifest(parent / "manifest.tsv")
    new = {r["btih"]: r for r in rows}
    ignore = {"pack_offset": 0}  # offsets move when rows are inserted; nothing else may
    changed = sum(r["btih"] not in new or {**new[r["btih"]], **ignore} != {**r, **ignore} for r in old)
    if changed:
        problems.append(f"parent rows lost or changed: {changed}")
    for key, value in (("parent_snapshot", parent.name), ("parent_pack_sha256", lib.file_sha256(parent / "pack.bin")),
                       ("parent_manifest_sha256", lib.file_sha256(parent / "manifest.tsv"))):
        if summary.get(key) != value:
            problems.append(f"summary.json {key} does not name this parent")
    return len(new) - len(old)


def verify(directory, catalog=None, parent=None):
    d, problems = pathlib.Path(directory).resolve(), []
    report = {"snapshot": d.name, "checked_against_catalog": False, "checked_against_parent": False}
    try:
        check_sums(d, problems)
        rows = lib.read_manifest(d / "manifest.tsv")
        summary = json.loads((d / "summary.json").read_text())
        report["descriptors"] = len(rows)
        report["not_canonical"] = check_slices(d, rows, problems)
        check_summary(d, rows, summary, problems)
        if catalog is not None:
            check_catalog(rows, summary, catalog, problems)
            report["checked_against_catalog"] = True
        if parent is not None:
            report["added_since_parent"] = check_parent(rows, summary, pathlib.Path(parent).resolve(), problems)
            report["checked_against_parent"] = True
    except (lib.Bad, LookupError, ValueError, TypeError, AttributeError) as e:
        problems.append(f"{type(e).__name__}: {e}")
    return {**report, "ok": not problems, "problems": problems}


def main():
    p = argparse.ArgumentParser(description="Verify a descriptor snapshot offline.")
    p.add_argument("snapshot")
    p.add_argument("--catalog")
    p.add_argument("--parent")
    a = p.parse_args()
    if "" in (a.snapshot, a.catalog, a.parent):
        p.error("an empty path")
    try:
        report = verify(a.snapshot, a.catalog, a.parent)
    except OSError as e:
        print(f"cannot read: {e}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
