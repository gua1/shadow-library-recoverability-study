"""Recount case 1 from the per-torrent table and compare with the published result files.

    python3 tools/recount.py [REPOSITORY_ROOT]

Needs nothing but this repository. The snapshots are the table's held_rN columns, however many there are, and each
must have a result file, results/aggregates/snapshot-*.json. Prints the totals as JSON, then any difference.
Exit 0: none. 1: something differs. 2: usage, or a file that cannot be read.

Compared with the table:
- results/catalog/baseline.json: torrents and content bytes by status and collection. Its totals, which also cover
  .torrent file sizes and file counts, are only checked to be the sum of its own parts; the rest of it is not compared.
- cases/case-1/torrents-missing.tsv: every row.
- a snapshot file without a "build" part (R1's): every count in it.
- a snapshot file with one (R2's and R3's): in build, the rows, those carried and added, pack_bytes and catalog_keying;
  in sha256, both manifests, rebuilt from the table byte for byte; in verify_i_every_slice, the rows, pack bytes, source
  types, descriptor sizes, how many rows are active and obsolete, and the size, collection and source type of the largest
  and smallest descriptor; in verify_ii, the rows, and how many moved in the pack; in verify_iii_counts, every count; and
  all of by_collection.
In those parts, a count that is absent, is true or false, or is about a snapshot the file does not compare is a
difference too. So is a key given twice anywhere in a file.

Not compared, because the table does not hold them: the SHA-256 of a pack, a summary or the catalog, and the catalog's
name and commit; what is inside the descriptors (files, version, private flag); what the builders read or rejected;
times; and the outcomes of checks, such as how many rows passed or matched, samples, negative controls and verdicts.
"""

import collections
import hashlib
import json
import pathlib
import re
import statistics
import sys

import snapshot_lib as lib


COUNTS = ("active", "active_bytes", "held", "held_bytes", "missing", "missing_bytes")
NAME = re.compile(r"R[1-9][0-9]*-[0-9]{8}T[0-9]{4}Z")
BUCKETS = (("under_1KiB", 1 << 10), ("1KiB_to_under_10KiB", 10 << 10), ("10KiB_to_under_100KiB", 100 << 10), ("100KiB_to_under_1MiB", 1 << 20),
           ("1MiB_to_under_8MiB", 8 << 20), ("exactly_8MiB", (8 << 20) + 1), ("over_8MiB", float("inf")))


# In the parts compared whole, where a file gives something other than a count: a name, or the outcome of a check.
NOT_COUNTS = {"snapshot_id", "note", *(f"catalog {k}" for k in ("name", "git_commit", "sha256")), "verify_iii_counts differences", "verify_iii_counts ok",
              *(f"verify_iii_counts expected_from_drill {k}_matches" for k in ("held", "missing", "pct"))}
WHOLE = {"verify_iii_counts", "by_collection"}
OF_A_SNAPSHOT = re.compile(r"R[1-9][0-9]*(_rows_carried)?|verify_ii_R[1-9][0-9]*_contained")


def describe_pack(table, held):
    """What the table says of a snapshot's descriptors: its manifest, rebuilt, and their sizes."""
    offsets, end, lines = {}, 0, ["\t".join(lib.HEADER)]
    for b in sorted(held):
        r = table[b]
        offsets[b] = end
        lines.append("\t".join((b, str(end), r["descriptor_bytes"], r["descriptor_sha256"], r["source_type"], r["catalog_status"], r["collection"], r["catalog_bytes"])))
        end += int(r["descriptor_bytes"])
    facts = [{"bytes": int(table[b]["descriptor_bytes"]), "collection": table[b]["collection"], "source_type": table[b]["source_type"]} for b in offsets]
    sizes = sorted(f["bytes"] for f in facts)
    buckets = collections.Counter({name: 0 for name, _ in BUCKETS})
    buckets.update(next(name for name, limit in BUCKETS if s < limit) for s in sizes)
    return {
        "offsets": offsets, "pack_bytes": end, "manifest_sha256": hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest(),
        "source_type": collections.Counter(f["source_type"] for f in facts),
        "largest": max(facts, key=lambda f: f["bytes"]), "smallest": min(facts, key=lambda f: f["bytes"]),  # the first in the pack, in a tie
        "sizes": {"count": len(sizes), "total_bytes": end, "min": sizes[0], "max": sizes[-1], "mean": round(end / len(sizes), 1), "median": statistics.median(sizes),
                  "buckets": buckets, **{f"p{p:02}": sizes[p * len(sizes) // 100] for p in (5, 25, 75, 95, 99)}},
    }


def tally(table, catalog, held, earlier):
    """What one snapshot holds, lacks and adds. A Counter names everything there is; a plain dict may leave things out."""
    r, new = lib.recount(catalog, held), held - earlier
    active = [b for b in held if catalog[b]["status"] == "active"]
    obsolete = collections.Counter(catalog[b]["group"] for b in held if catalog[b]["status"] == "obsolete")
    all_obsolete = collections.Counter(c["group"] for c in catalog.values() if c["status"] == "obsolete")
    added, added_bytes = collections.Counter(), collections.Counter()
    for b in new:
        if catalog[b]["status"] == "active":
            added[catalog[b]["group"]] += 1
            added_bytes[catalog[b]["group"]] += catalog[b]["size"]
    return {
        "rows": len(held), "obsolete_held": r["obsolete_held"], "obsolete_ids": r["obsolete_ids"],
        **dict(zip(COUNTS, (r[k] for k in ("active_ids", "active_bytes", "active_held", "active_held_bytes", "active_missing", "active_missing_bytes")))),
        **describe_pack(table, held),
        "active_by_source_type": collections.Counter(table[b]["source_type"] for b in active),
        "by_collection": {g: {**dict(zip(COUNTS, (v["active"], v["bytes"], v["held"], v["held_bytes"], v["active"] - v["held"], v["bytes"] - v["held_bytes"]))),
                              "obsolete_in_pack": obsolete[g], "obsolete_in_catalog": all_obsolete[g]} for g, v in r["by_group"].items()},
        "new": {"count": len(new), "info_bytes_total": sum(int(table[b]["descriptor_bytes"]) for b in new),
                "by_catalog_status": collections.Counter(catalog[b]["status"] for b in new), "source_type": collections.Counter(table[b]["source_type"] for b in new),
                "by_collection": added, "active_bytes_by_collection": added_bytes, "active_bytes_total": sum(added_bytes.values())},
    }


def expected(j, tallies, entries):
    """The counts a result file should give, laid out as the file lays them out."""
    own = j["snapshot_id"].split("-")[0]
    t = tallies[own]
    if "build" not in j:  # a recount of one snapshot
        return {
            "catalog": {"rows": entries, "active": t["active"], "obsolete": t["obsolete_ids"], "active_bytes": t["active_bytes"]},
            "manifest": {"rows": t["rows"], "distinct_infohashes": t["rows"], "duplicates": 0, "catalog_active": t["held"], "catalog_obsolete": t["obsolete_held"],
                         "outside_catalog": 0, "active_by_source_type": t["active_by_source_type"], "info_bytes_total": t["pack_bytes"]},
            "totals": {f"active_{k}": t[k] for k in COUNTS[2:]},
            "by_collection": t["by_collection"],
        }
    parent = j["parent_snapshot"].split("-")[0]
    before, new = tallies[parent], t["new"]
    build = {"rows": t["rows"], "added": new["count"], f"{parent}_rows_carried": before["rows"], "added_by_catalog_status": new["by_catalog_status"],
             "pack_bytes": t["pack_bytes"], "catalog_keying": {"keyed": entries, "rows": entries}}
    if own != "R2" or "added_by_source_type" in j["build"]:  # R2's builder did not count these
        build["added_by_source_type"] = new["source_type"]
    percent = {s: {"ids": round(100 * v["held"] / v["active"], 2), "bytes": round(100 * v["held_bytes"] / v["active_bytes"], 2)} for s, v in ((parent, before), (own, t))}
    drill = {"expected_from_drill": {"held": t["held"], "missing": t["missing"], "held_pct": percent[own]["ids"]}}
    return {
        "build": build,
        "sha256": {s: {"manifest.tsv": v["manifest_sha256"]} for s, v in ((parent, before), (own, t))},
        "verify_i_every_slice": {
            "manifest_rows": t["rows"], "distinct_btih": t["rows"], "pack_bytes": t["pack_bytes"], "slices_cover_bytes": t["pack_bytes"],
            **{k: t[k] for k in ("source_type", "sizes", "largest", "smallest")}, "catalog_crosscheck": {"catalog_active": t["held"], "catalog_obsolete": t["obsolete_held"]}},
        f"verify_ii_{parent}_contained": {"parent_rows": before["rows"], "child_rows": t["rows"], "child_rows_not_in_parent": new["count"],
                                          "columns": {"pack_offset_moved": sum(t["offsets"].get(b) != at for b, at in before["offsets"].items())}},
        "verify_iii_counts": {
            **(drill if own == "R2" else {}),  # only R2's counts were compared with the restore drill's
            **{s: {**{k: v[k] for k in COUNTS}, "obsolete_in_pack": v["obsolete_held"], "manifest_rows": v["rows"], "outside_catalog": 0,
                   "held_pct_of_active_ids": percent[s]["ids"], "held_pct_of_active_bytes": percent[s]["bytes"]}
               for s, v in ((parent, before), (own, t))},
            "additions": new, "change": {k: t[k] - before[k] for k in COUNTS[2:]}},
        "by_collection": {g: {"catalog_active": v["active"], "catalog_active_bytes": v["active_bytes"], "added": new["by_collection"][g], "added_bytes": new["active_bytes_by_collection"][g],
                              **{s: {k: x["by_collection"][g][k] for k in (*COUNTS[2:], "obsolete_in_pack")} for s, x in ((parent, before), (own, t))}}
                          for g, v in t["by_collection"].items()},
    }


def has_boolean(value):
    """Python takes True for 1 and False for 0; a count must be neither."""
    return isinstance(value, bool) or any(map(has_boolean, value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()))


def differences(want, given, where, whole):
    """Each place where a result file lacks a count, gives another one, or, in a part compared whole, has one too many."""
    if type(want) is dict and type(given) is dict:
        extra = [k for k in given if k not in want and (whole and f"{where} {k}".split(" ", 1)[1] not in NOT_COUNTS or OF_A_SNAPSHOT.fullmatch(k))]
        return [f"{where} {k}: not a part of this file that the table can give" for k in extra] + \
               [d for k, v in want.items() for d in differences(v, given.get(k), f"{where} {k}", whole or k in WHOLE)]
    return [] if want == given and not has_boolean(given) else [f"{where}: recounted {want}, given {given}"]


def main():
    if len(sys.argv) > 2 or any(a.startswith("-") for a in sys.argv[1:]):
        print(__doc__, file=sys.stderr)
        return 2
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent
    case, results = root / "cases" / "case-1", root / "results"
    catalog = lib.read_catalog(case / "torrents.tsv")
    columns, rows = lib.read_tsv(case / "torrents.tsv")
    table = {r["btih"]: r for r in rows}
    numbers = sorted(int(c[6:]) for c in columns if re.fullmatch(r"held_r[1-9]\d*", c))
    listed, missing = lib.read_tsv(case / "torrents-missing.tsv")
    baseline = lib.read_json(results / "catalog" / "baseline.json")

    problems = []

    def same(what, a, b):
        if a != b or has_boolean(a) or has_boolean(b):
            problems.append(f"{what}: {a} against {b}")

    counted = collections.defaultdict(lambda: [0, 0])
    for c in catalog.values():
        counted[c["status"], c["group"]][0] += 1
        counted[c["status"], c["group"]][1] += c["size"]
    same("catalog by status and collection", dict(counted),
         {(s, g): [v["torrents"], v["data_size_bytes"]] for s, groups in baseline["by_status_and_collection"].items() for g, v in groups.items()})

    same("catalog baseline holds true or false for a count", has_boolean(baseline["by_status_and_collection"]) + 0, 0)
    fields = ("torrents", "data_size_bytes", "torrent_size_bytes", "num_files")
    for status in ("active", "obsolete", "all"):
        groups = [g for s, v in baseline["by_status_and_collection"].items() if status in (s, "all") for g in v.values()]
        same(f"catalog baseline total, {status}", {k: sum(g[k] for g in groups) for k in fields}, baseline["totals"].get(status))

    tallies, earlier = {}, set()
    for n in numbers:
        snapshot, column = f"R{n}", f"held_r{n}"
        if odd := {r[column] for r in table.values()} - {"yes", "no"}:
            problems.append(f"{snapshot}: values other than yes and no: {sorted(map(str, odd))}")
        held = {b for b, r in table.items() if r[column] == "yes"}
        same(f"{snapshot} lacks descriptors an earlier snapshot holds", len(earlier - held), 0)
        tallies[snapshot] = tally(table, catalog, held, earlier)
        earlier = held

    covered, sized = set(), set()
    for path in sorted((results / "aggregates").glob("snapshot-*.json")):
        j = lib.read_json(path)
        names = [j.get("snapshot_id"), *([j.get("parent_snapshot")] if "build" in j else [])]
        if not all(isinstance(name, str) and NAME.fullmatch(name) for name in names):
            problems.append(f"{path.name}: snapshot_id or parent_snapshot is not a snapshot's name: {names}")
            continue
        own = [name.split("-")[0] for name in names]
        covered.update(own)
        sized.add(own[0])
        if set(own) <= set(tallies):
            problems += differences(expected(j, tallies, len(catalog)), j, path.name, whole="build" not in j)
    same("snapshots in the table and in the result files", sorted(tallies), sorted(covered))
    problems += [f"{s}: no result file gives its pack size" for s in tallies if s not in sized]
    same("missing list columns", listed, ["btih", "collection", "catalog_bytes", "dashboard_seeders"])
    same("missing list", missing, [{k: r.get(k) for k in listed} for b, r in sorted(table.items()) if catalog[b]["status"] == "active" and b not in earlier])
    print(json.dumps({s: {k: v for k, v in t.items() if k not in ("by_collection", "new", "offsets")} for s, t in tallies.items()}, indent=1))
    for p in problems:
        print("DIFFERS", p[:300])
    print("differences:", len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as e:
        print(f"cannot read: {e}", file=sys.stderr)
        sys.exit(2)
    except (lib.Bad, LookupError, ValueError, TypeError, AttributeError) as e:
        print(f"DIFFERS a file does not follow its format: {type(e).__name__}: {e}")
        sys.exit(1)
