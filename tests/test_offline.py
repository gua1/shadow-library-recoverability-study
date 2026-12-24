"""Tests for the offline tools, against the synthetic example and this repository's own files.

    python3 -m unittest discover -s tests

Standard library only. The tools run as separate processes with every socket call blocked.
"""

import contextlib
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS, EXAMPLE = ROOT / "tools", ROOT / "examples" / "synthetic-snapshot"
S1, S2 = "S1-20000101T0000Z", "S2-20000102T0000Z"
sys.path.insert(0, str(TOOLS))
import check_claims  # noqa: E402
import snapshot_lib as lib  # noqa: E402

BLOCK_NETWORK = "import socket\ndef no(*a, **k): raise RuntimeError('network call')\nsocket.socket = socket.create_connection = socket.getaddrinfo = no\n"


def run(tool, *args, code=None):
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / "sitecustomize.py").write_text(BLOCK_NETWORK)
        env = {**os.environ, "PYTHONPATH": d, "PYTHONDONTWRITEBYTECODE": "1"}
        command = ["-c", code] if code else [str(TOOLS / tool), *map(str, args)]
        return subprocess.run([sys.executable, *command], capture_output=True, text=True, env=env)


@contextlib.contextmanager
def example():
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(EXAMPLE, pathlib.Path(d) / "x")
        yield pathlib.Path(d) / "x"


def reseal(snapshot):
    """Make SHA256SUMS agree with changed files, so that only the deeper checks can object."""
    (snapshot / "SHA256SUMS").write_text("".join(f"{lib.file_sha256(snapshot / n)}  {n}\n" for n in lib.SUMMED))


def replace_the_row_outside_the_catalog(snapshot, data):
    """Put another descriptor, with its right hashes, in place of the one that no catalog entry describes."""
    pack, rows = (snapshot / "pack.bin").read_bytes(), lib.read_manifest(snapshot / "manifest.tsv")
    slices = {r["btih"]: (pack[r["pack_offset"]:][:r["info_len"]], r) for r in rows if r["catalog"] != "out_of_catalog"}
    slices[hashlib.sha1(data).hexdigest()] = data, next(r for r in rows if r["catalog"] == "out_of_catalog")
    lines, new = ["\t".join(lib.HEADER)], b""
    for btih, (part, r) in sorted(slices.items()):
        r = {**r, "btih": btih, "pack_offset": len(new), "info_len": len(part), "info_sha256": hashlib.sha256(part).hexdigest()}
        lines.append("\t".join(str(r[k]) for k in lib.HEADER))
        new += part
    (snapshot / "pack.bin").write_bytes(new)
    (snapshot / "manifest.tsv").write_text("\n".join(lines) + "\n")
    summary = json.loads((snapshot / "summary.json").read_text())
    (snapshot / "summary.json").write_text(json.dumps({**summary, "pack_bytes": len(new)}, indent=1))
    reseal(snapshot)


def verify(x, sid=S2, parent=True):
    r = run("verify_snapshot.py", x / sid, "--catalog", x / "catalog.json", *(["--parent", x / S1] if parent else []))
    return r.returncode, json.loads(r.stdout)


class Example(unittest.TestCase):
    def test_network_block_works(self):
        self.assertIn("network call", run(None, code="import socket; socket.create_connection(('localhost', 9))").stderr)

    def test_example_is_reproduced_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run("make_synthetic_example.py", d).returncode, 0)
            made = {p.relative_to(d): p.read_bytes() for p in pathlib.Path(d).rglob("*") if p.is_file()}
        self.assertEqual(len(made), 9)
        for name, data in made.items():
            self.assertEqual(data, (EXAMPLE / name).read_bytes(), name)

    def test_good_snapshots_pass(self):
        code, report = verify(EXAMPLE)
        self.assertEqual((code, report), (0, json.loads((EXAMPLE / "expected-verify.json").read_text())))
        self.assertEqual(verify(EXAMPLE, S1, parent=False)[0], 0)

    def test_a_form_that_is_not_canonical_is_counted_not_refused(self):
        for data, code, count, problems in ((b"d4:name1:x6:lengthi1ee", 0, 1, []), (b"d1:a0:1:a0:e", 0, 1, []), (b"d1:ai-0ee", 0, 1, []), (b"d1:a01:xe", 0, 1, []),
                                            (b"d1:ai1ee", 0, 0, []), (b"d1:ai1eee", 1, 0, ["not_one_dictionary: 1"]), (b"d1:b0:1:a0:", 1, 0, ["not_one_dictionary: 1"])):
            with self.subTest(data=data), example() as x:
                replace_the_row_outside_the_catalog(x / S1, data)
                got, report = verify(x, S1, parent=False)
                self.assertEqual((got, report["not_canonical"], report["problems"]), (code, count, problems))

    def test_table_can_stand_in_for_the_catalog(self):
        entries = json.loads((EXAMPLE / "catalog.json").read_text())
        with tempfile.TemporaryDirectory() as d:
            t = pathlib.Path(d) / "torrents.tsv"
            t.write_text("btih\tcatalog_status\tcollection\tcatalog_bytes\n" + "".join(
                f"{e['btih']}\t{'obsolete' if e['obsolete'] else 'active'}\t{e['group_name']}\t{e['data_size']}\n" for e in entries))
            self.assertEqual(run("verify_snapshot.py", EXAMPLE / S2, "--catalog", t).returncode, 0)

    def test_usage_and_missing_files(self):
        self.assertEqual(run("verify_snapshot.py").returncode, 2)
        for empty in ([""], [EXAMPLE / S2, "--catalog", ""], [EXAMPLE / S2, "--parent", ""]):
            self.assertEqual(run("verify_snapshot.py", *empty).returncode, 2, empty)
        self.assertEqual(run("verify_snapshot.py", EXAMPLE / "S9-20000103T0000Z").returncode, 2)
        self.assertEqual(run("make_synthetic_example.py").returncode, 2)
        for wrong in (["--list", "bogus"], ["--list"], ["--other"], [ROOT, ROOT]):
            self.assertEqual(run("check_claims.py", *wrong).returncode, 2, wrong)
        self.assertEqual(run("recount.py", ROOT, ROOT).returncode, 2)


class Faults(unittest.TestCase):
    """Each fault is planted in a copy; the report must name it."""

    def fault(self, change, expected, sealed=True, **kw):
        with example() as x:
            change(x)
            if sealed:
                reseal(x / S2)
            code, report = verify(x, **kw)
        self.assertEqual(code, 1, report)
        self.assertRegex(" | ".join(report["problems"]), expected)

    @staticmethod
    def edit(name, old, new):
        def change(x):
            p = x / S2 / name
            text = p.read_text()
            assert old in text, old
            p.write_text(text.replace(old, new, 1))
        return change

    @staticmethod
    def pack(f):
        def change(x):
            p = x / S2 / "pack.bin"
            p.write_bytes(f(p.read_bytes()))
        return change

    def test_flipped_byte(self):
        self.fault(self.pack(lambda b: b[:300] + bytes([b[300] ^ 1]) + b[301:]), "sha1_differs: 1.*sha256_differs: 1")

    def test_flipped_byte_unsealed(self):
        self.fault(self.pack(lambda b: b[:300] + bytes([b[300] ^ 1]) + b[301:]), "pack.bin: SHA-256 differs from SHA256SUMS", sealed=False)

    def test_byte_appended(self):
        self.fault(self.pack(lambda b: b + b"e"), "bytes_after_last_slice: 1")

    def test_byte_cut(self):
        self.fault(self.pack(lambda b: b[:-1]), "sha1_differs: 1")

    def test_wrong_collection(self):
        self.fault(self.edit("manifest.tsv", "example_beta", "example_alpha"), "disagree with the catalog: 1")

    def test_wrong_source_type_against_the_parent(self):
        self.fault(self.edit("manifest.tsv", "\toriginal\tactive", "\tfetched-raw\tactive"), "parent rows lost or changed: 1")

    def test_unknown_source_type(self):
        self.fault(self.edit("manifest.tsv", "fetched-wrapper", "elsewhere"), "unknown source_type")

    def test_offset(self):
        self.fault(self.edit("manifest.tsv", "\t238\t131\t", "\t239\t131\t"), "not back to back")

    def test_order(self):
        def change(x):
            p = x / S2 / "manifest.tsv"
            lines = p.read_text().splitlines(keepends=True)
            a, b = lines[1].split("\t"), lines[2].split("\t")
            a[1], b[1] = b[2], "0"  # keep the slices back to back, so that only the order is wrong
            p.write_text("".join([lines[0], "\t".join(b), "\t".join(a), *lines[3:]]))
        self.fault(change, "ascending")

    def test_summary_count(self):
        self.fault(self.edit("summary.json", '"active_missing": 2', '"active_missing": 1'), "active_missing differs")

    def test_summary_names_another_parent(self):
        self.fault(self.edit("summary.json", '"parent_snapshot": "S1-', '"parent_snapshot": "S0-'), "does not name this parent")

    def test_summary_names_another_catalog(self):
        self.fault(self.edit("summary.json", '"sha256": "', '"sha256": "0'), "catalog.sha256 is not this catalog's")

    def test_summary_field_missing_or_unknown(self):
        self.fault(self.edit("summary.json", '"sha1_failures": 0,', ""), "sha1_failures is missing")
        self.fault(self.edit("summary.json", '"sha1_failures": 0,', '"sha1_failures": 0, "extra": 1,'), "extra is unknown")

    def test_summary_group_order(self):
        def change(x):
            p = x / S2 / "summary.json"
            s = json.loads(p.read_text())
            s["by_group"] = dict(reversed(s["by_group"].items()))
            p.write_text(json.dumps(s, indent=1))
        self.fault(change, "does not run from most")

    def test_last_length_past_the_end_of_the_pack(self):
        def change(x):
            lines = (x / S2 / "manifest.tsv").read_text().splitlines(keepends=True)
            f = lines[-1].split("\t")
            f[2] = str(int(f[2]) + 1)
            (x / S2 / "manifest.tsv").write_text("".join([*lines[:-1], "\t".join(f)]))
            size = (x / S2 / "pack.bin").stat().st_size
            self.edit("summary.json", f'"pack_bytes": {size}', f'"pack_bytes": {size + 1}')(x)
        self.fault(change, "^descriptor_cut_short: 1$")

    def test_out_of_catalog_row_with_a_group_or_a_size(self):
        self.fault(self.edit("manifest.tsv", "out_of_catalog\t\t0", "out_of_catalog\tfoo\t0"), "out_of_catalog with a group")
        self.fault(self.edit("manifest.tsv", "out_of_catalog\t\t0", "out_of_catalog\t\t42"), "out_of_catalog with a group")

    def test_summary_form(self):
        frozen = '"frozen_utc": "2000-01-02T00:00:30Z"'
        for old, new, expected in ((frozen, '"frozen_utc": null', "frozen_utc is not of type string"), (frozen, '"frozen_utc": "2000-01-02"', "frozen_utc does not have the right form"),
                                   (frozen, '"frozen_utc": "2000-13-02T00:00:30Z"', "ValueError"), (frozen, '"frozen_utc": "2000-01-01T00:00:30Z"', "before the minute"),
                                   ('  "file": "catalog.json (synthetic)",\n', "", "catalog.file is missing"), ('"obsolete": 1', '"obsolete": true', "verified_info.obsolete is not of type integer"),
                                   ('"sha1_failures": 0', '"sha1_failures": -1', "sha1_failures is under 0"), ('"sha1_failures": 0', '"sha1_failures":  0', "not indented by one space"),
                                   ('"original": 2', '"originals": 2', "active_by_source_type.originals is unknown"), (' "sha1_failures": 0,\n', ' "sha1_failures": 0,\n "sha1_failures": 0,\n', "repeats a key")):
            with self.subTest(new=new):
                self.fault(self.edit("summary.json", old, new), expected)
        self.fault(lambda x: (x / S2 / "summary.json").write_text((x / S2 / "summary.json").read_text() + "\n"), "without a final newline")
        with example() as x:  # a name outside ASCII is fine, escaped or not
            for text in ("synth\\u00e9tique", "synth\u00e9tique"):
                shutil.copy(EXAMPLE / S2 / "summary.json", x / S2 / "summary.json")
                self.edit("summary.json", "synthetic)", text + ")")(x)
                reseal(x / S2)
                self.assertEqual(verify(x)[0], 0, text)
        self.fault(lambda x: (x / S2 / "summary.json").write_text(re.sub(r'"parent_pack_sha256": "\w+",\n ', "", (x / S2 / "summary.json").read_text())), "parent's three fields")

    def test_totals_are_checked_without_a_catalog(self):
        for old, new, expected in (('"active_missing": 2', '"active_missing": 999', "active_missing: 999, recounted 2"), ('"active_ids": 7', '"active_ids": 8', "by_group adds up to 7"),
                                   ('"held": 3', '"held": 2', "by_group's held counts"), ('"obsolete_ids": 2', '"obsolete_ids": 0', "obsolete_ids is less"),
                                   ('"active": 4,\n   "bytes": 320000', '"active": 3,\n   "bytes": 320000', "all held but not all bytes"),
                                   (f'"parent_snapshot": "{S1}"', f'"parent_snapshot": "{S2}"', "not an earlier snapshot"), (f'"parent_snapshot": "{S1}"', '"parent_snapshot": "S3-20000101T0000Z"', "not an earlier snapshot"),
                                   (f'"parent_snapshot": "{S1}"', '"parent_snapshot": "S1-20001301T0000Z"', "ValueError")):
            with self.subTest(new=new), example() as x:
                self.edit("summary.json", old, new)(x)
                reseal(x / S2)
                r = run("verify_snapshot.py", x / S2)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertRegex(r.stdout, expected)

    def test_a_comparison_that_did_not_run_is_not_claimed(self):
        with example() as x:
            self.edit("summary.json", "2000-01-02T00:00:30Z", "2000-13-02T00:00:30Z")(x)
            reseal(x / S2)
            code, report = verify(x)
        self.assertEqual((code, report["checked_against_catalog"], report["checked_against_parent"]), (1, False, False))

    def test_summary_schema_uses_only_what_is_checked(self):
        def keywords(s):
            found = set(s) - {"$schema", "title", "description", "properties", "additionalProperties"}
            for part in [*s.get("properties", {}).values(), s.get("additionalProperties")]:
                found |= keywords(part) if isinstance(part, dict) else set()
            return found
        schema = json.loads((ROOT / "schemas" / "snapshot-summary-v1.schema.json").read_text())
        # the parent's fields are checked in verify_snapshot.py, more strictly than dependentRequired says
        self.assertEqual(keywords(schema), {"type", "required", "pattern", "minimum", "propertyNames", "dependentRequired"})

    def test_wrong_kinds_of_file_are_reported_not_a_crash(self):
        self.fault(lambda x: (x / S2 / "summary.json").write_text("[]"), "Error")
        self.fault(lambda x: (x / "catalog.json").write_text('{"a": 1}'), "Error")
        self.fault(lambda x: (x / S2 / "SHA256SUMS").write_bytes(b"\xff\xfe"), "Error", sealed=False)

    def test_duplicate_in_catalog(self):
        def change(x):
            p = x / "catalog.json"
            entries = json.loads(p.read_text())
            p.write_text(json.dumps(entries + entries[:1]))
        self.fault(change, "appears twice")


class Bencode(unittest.TestCase):
    def test_forms(self):
        for good in (b"de", b"d1:ai1ee", b"d1:ali1eli2eee1:b2:xye", b"d1:ad1:b0:ee", b"d1:ai-1ee", b"d1:ai10e2:aa0:1:b0:e"):
            self.assertEqual(lib.read_bencode(good), (None, True), good)
        for odd in (b"d1:ai-0ee", b"d1:ai00ee", b"d1:ai01ee", b"d1:ai-01ee", b"d1:a01:xe", b"d01:a1:xe", b"d1:b0:1:a0:e", b"d1:a0:1:a0:e", b"d1:ad1:b0:1:a0:ee", b"d1:a" + b"0" * 30 + b"1:xe"):
            self.assertEqual(lib.read_bencode(odd), (None, False), odd)
        for bad in (b"", b"i1e", b"le", b"d", b"d1:ae", b"d1:ai1e", b"d1:ai1eee", b"d1:ai1eex", b"di1ei2ee", b"d1:a9:xe", b"d1:aixee", b"d1:aiee", b"d1:ai-ee", b"d1:a?e", b"d1:a-1:e", b"d1:b0:1:a0:", b"d1:a" + b"9" * 5000 + b":xe"):
            self.assertIsNotNone(lib.read_bencode(bad)[0], bad)


class Repository(unittest.TestCase):
    """The published results agree with each other, and the checks notice when they do not."""

    def copy(self, d):
        root = pathlib.Path(d) / "repo"
        shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".*", "__pycache__"))
        return root

    def test_recount(self):
        r = run("recount.py", ROOT)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr)
        with tempfile.TemporaryDirectory() as d:
            root = self.copy(d)
            t = root / "cases" / "case-1" / "torrents.tsv"
            original = t.read_text()
            t.write_text(original.replace("\tyes\tyes\tyes\t", "\tno\tno\tno\t", 1))
            r = run("recount.py", root)
            self.assertEqual(r.returncode, 1)
            self.assertIn("DIFFERS missing list", r.stdout)
            t.write_text(original.replace("\tyes\tyes\tyes\t", "\tyes\tno\tyes\t", 1))
            r = run("recount.py", root)
            self.assertEqual(r.returncode, 1)
            self.assertIn("DIFFERS R2 lacks descriptors an earlier snapshot holds: 1 against 0", r.stdout)

    def test_recount_reads_the_published_totals(self):
        cases = [(f"aggregates/snapshot-{n}.json", path, f"snapshot-{n}.json {' '.join(path[:depth])}") for n, path, depth in (
            ("3-build", ("verify_iii_counts", "R3", "held"), 3), ("3-build", ("verify_iii_counts", "R2", "missing_bytes"), 3), ("3-build", ("verify_iii_counts", "additions", "count"), 3),
            ("3-build", ("verify_iii_counts", "additions", "source_type", "fetched-wrapper"), 3), ("3-build", ("verify_iii_counts", "change", "held"), 3), ("3-build", ("build", "rows"), 2),
            ("3-build", ("build", "added_by_source_type", "fetched-wrapper"), 2), ("3-build", ("by_collection", "upload", "added_bytes"), 3), ("3-build", ("by_collection", "upload", "R3", "held"), 4),
            ("3-build", ("verify_iii_counts", "additions", "active_bytes_by_collection", "upload"), 3), ("1-recount", ("manifest", "catalog_active"), 2), ("1-recount", ("manifest", "active_by_source_type", "original"), 2),
            ("1-recount", ("totals", "active_missing"), 2), ("1-recount", ("by_collection", "zlib", "obsolete_in_catalog"), 3),
            *(("3-build", ("verify_i_every_slice", k), 2) for k in ("pack_bytes", "slices_cover_bytes")),
            ("3-build", ("verify_i_every_slice", "source_type", "original"), 2), ("3-build", ("verify_i_every_slice", "sizes", "buckets", "over_8MiB"), 3),
            *(("3-build", ("verify_i_every_slice", "sizes", k), 3) for k in ("count", "total_bytes", "min", "p05", "p25", "median", "mean", "p75", "p95", "p99", "max")),
            *(("3-build", ("verify_i_every_slice", "catalog_crosscheck", k), 3) for k in ("catalog_active", "catalog_obsolete")),
            *(("3-build", ("verify_i_every_slice", x, k), 3) for x in ("largest", "smallest") for k in ("bytes", "collection", "source_type")),
            ("3-build", ("verify_ii_R2_contained", "columns", "pack_offset_moved"), 3), *(("3-build", ("sha256", s, "manifest.tsv"), 3) for s in ("R2", "R3")),
            *(("2-build", ("verify_iii_counts", "expected_from_drill", k), 3) for k in ("held", "missing", "held_pct")))]
        cases += [("catalog/baseline.json", ("totals", "active", "torrents"), "catalog baseline total, active")]
        with tempfile.TemporaryDirectory() as d:
            root = self.copy(d)
            for name, path, _ in cases:
                f = root / "results" / name
                j = json.loads(f.read_text())
                at = j
                for k in path[:-1]:
                    at = at[k]
                at[path[-1]] += "x" if isinstance(at[path[-1]], str) else 1
                f.write_text(json.dumps(j))
            r = run("recount.py", root)
        self.assertEqual(r.returncode, 1, r.stderr)
        for _, _, expected in cases:
            self.assertIn(f"DIFFERS {expected}:", r.stdout)

    def test_recount_takes_nothing_from_what_a_file_leaves_out(self):
        def drop(*path):
            def change(j):
                for k in path[:-1]:
                    j = j[k]
                del j[path[-1]]
            return change

        def put(value, *path):
            def change(j):
                for k in path[:-1]:
                    j = j[k]
                j[path[-1]] = value
            return change
        for name, change, expected in (
                ("2-build", drop("verify_iii_counts", "expected_from_drill"), "verify_iii_counts expected_from_drill: recounted"),
                ("3-build", drop("build", "added_by_source_type"), "build added_by_source_type: recounted"),
                ("3-build", drop("by_collection", "zlib"), "by_collection zlib: recounted"),
                ("3-build", put(1, "verify_iii_counts", "R3", "heId"), "verify_iii_counts R3 heId: not a part"),
                ("3-build", put({}, "by_collection", "no_such_collection"), "by_collection no_such_collection: not a part"),
                ("3-build", put({}, "by_collection", "note"), "by_collection note: not a part"),
                ("3-build", put(1, "verify_iii_counts", "R3", "ok"), "verify_iii_counts R3 ok: not a part"),
                ("2-build", put({"fetched-wrapper": 94}, "build", "added_by_source_type"), "build added_by_source_type: recounted"),
                ("1-recount", put(1, "totals", "active_hold"), "totals active_hold: not a part"),
                ("3-build", put(False, "verify_i_every_slice", "sizes", "buckets", "exactly_8MiB"), "verify_i_every_slice sizes buckets: recounted"),
                ("3-build", put(True, "verify_iii_counts", "additions", "by_collection", "libgen_li_non_fic"), "verify_iii_counts additions by_collection: recounted"),
                ("3-build", put(True, "by_collection", "aa_derived_mirror_metadata", "R3", "held"), "by_collection aa_derived_mirror_metadata R3 held: recounted")):
            with tempfile.TemporaryDirectory() as d:
                root = self.copy(d)
                f = root / "results" / "aggregates" / f"snapshot-{name}.json"
                j = json.loads(f.read_text())
                change(j)
                f.write_text(json.dumps(j))
                r = run("recount.py", root)
            self.assertEqual((r.returncode, r.stderr), (1, ""), expected)
            self.assertIn(f"DIFFERS snapshot-{name}.json {expected}", r.stdout)

    def test_recount_refuses_true_for_one_in_the_catalog_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.copy(d)
            f = root / "results" / "catalog" / "baseline.json"
            j = json.loads(f.read_text())
            group = next(g for g in j["by_status_and_collection"]["active"].values() if g["num_files"] == 1)
            group["num_files"] = True
            f.write_text(json.dumps(j))
            r = run("recount.py", root)
        self.assertEqual((r.returncode, r.stderr), (1, ""))
        self.assertIn("DIFFERS catalog baseline holds true or false for a count", r.stdout)

    def test_a_key_given_twice_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.copy(d)
            f = root / "results" / "aggregates" / "snapshot-3-build.json"
            text = f.read_text()
            self.assertEqual(text.count('"manifest_rows": 20479'), 2)
            f.write_text(text.replace('"manifest_rows": 20479', '"manifest_rows": 20385, "manifest_rows": 20479', 1))
            for tool in ("recount.py", "check_claims.py"):
                r = run(tool, root)
                self.assertEqual((r.returncode, r.stderr), (1, ""), tool)
                self.assertIn("snapshot-3-build.json: a key is given twice", r.stdout)

    def test_recount_reads_the_source_type_of_an_obsolete_row(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.copy(d)
            t = root / "cases" / "case-1" / "torrents.tsv"
            lines = t.read_text().splitlines(keepends=True)
            n = next(i for i, line in enumerate(lines) if "\tobsolete\t" in line and "\toriginal\t" in line)
            lines[n] = lines[n].replace("\toriginal\t", "\tfetched-raw\t")
            t.write_text("".join(lines))
            r = run("recount.py", root)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("DIFFERS snapshot-3-build.json verify_i_every_slice source_type:", r.stdout)
        self.assertIn("DIFFERS snapshot-3-build.json sha256 R3 manifest.tsv:", r.stdout)

    def test_recount_reports_a_bad_snapshot_name(self):
        for key, value in (("snapshot_id", None), ("snapshot_id", 3), ("snapshot_id", "R3"), ("parent_snapshot", None)):
            with tempfile.TemporaryDirectory() as d:
                root = self.copy(d)
                f = root / "results" / "aggregates" / "snapshot-3-build.json"
                f.write_text(json.dumps({**json.loads(f.read_text()), key: value}))
                r = run("recount.py", root)
            self.assertEqual((r.returncode, r.stderr), (1, ""), (key, value))
            self.assertIn("DIFFERS snapshot-3-build.json: snapshot_id or parent_snapshot is not a snapshot's name", r.stdout)

    def test_recount_takes_any_number_of_snapshots(self):
        def columns(root, change):
            t = root / "cases" / "case-1" / "torrents.tsv"
            t.write_text("".join("\t".join(change(line.split("\t"), i == 0)) for i, line in enumerate(t.read_text().splitlines(keepends=True))))

        with tempfile.TemporaryDirectory() as d:  # a fourth snapshot, the same as the third
            root = self.copy(d)
            columns(root, lambda f, head: f[:7] + ["held_r4" if head else f[6]] + f[7:])
            r = run("recount.py", root)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("R4: no result file gives its pack size", r.stdout)
            aggregates = root / "results" / "aggregates"
            j = json.loads((aggregates / "snapshot-3-build.json").read_text())
            j["snapshot_id"], j["parent_snapshot"] = "R4-20270101T0000Z", j["snapshot_id"]
            for part in (*j["by_collection"].values(), j["sha256"], j["verify_iii_counts"]):
                del part["R2"]
            del j["build"]["R2_rows_carried"], j["verify_ii_R2_contained"]
            for g in j["by_collection"].values():
                g["R4"], g["added"], g["added_bytes"] = g["R3"], 0, 0
            rows = j["build"]["rows"]
            j["build"].update(added=0, R3_rows_carried=rows, added_by_catalog_status={}, added_by_source_type={})
            j["verify_ii_R3_contained"] = {"parent_rows": rows, "child_rows": rows, "child_rows_not_in_parent": 0, "columns": {"pack_offset_moved": 0}}
            j["sha256"]["R4"] = j["sha256"]["R3"]
            counts = j["verify_iii_counts"]
            counts["change"] = dict.fromkeys(counts["change"], 0)
            counts["R4"] = counts["R3"]
            counts["additions"] = {"count": 0, "active_bytes_total": 0, "info_bytes_total": 0, "source_type": {}, "by_collection": {}, "by_catalog_status": {}, "active_bytes_by_collection": {}}
            (aggregates / "snapshot-4-build.json").write_text(json.dumps(j))
            r = run("recount.py", root)
            self.assertEqual((r.returncode, '"R4"' in r.stdout), (0, True), r.stdout[-2000:] + r.stderr)
            j["by_collection"]["zlib"]["R4"]["held"] -= 1
            (aggregates / "snapshot-4-build.json").write_text(json.dumps(j))
            r = run("recount.py", root)
            self.assertEqual(r.returncode, 1)
            self.assertIn("DIFFERS snapshot-4-build.json by_collection zlib R4 held:", r.stdout)
            j["by_collection"]["zlib"]["R4"]["held"] += 1
            for part, where in ((j["by_collection"]["zlib"], "by_collection zlib"), (j["verify_iii_counts"], "verify_iii_counts"), (j["sha256"], "sha256")):
                part["R2"] = part["R3"]  # a snapshot this file does not compare
                (aggregates / "snapshot-4-build.json").write_text(json.dumps(j))
                r = run("recount.py", root)
                del part["R2"]
                self.assertEqual(r.returncode, 1)
                self.assertIn(f"DIFFERS snapshot-4-build.json {where} R2: not a part of this file", r.stdout)
        with tempfile.TemporaryDirectory() as d:  # one snapshot fewer than the result files describe
            root = self.copy(d)
            columns(root, lambda f, head: f[:6] + f[7:])
            r = run("recount.py", root)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("DIFFERS snapshots in the table and in the result files", r.stdout)

    def test_recount_reads_the_whole_missing_list(self):
        def repeat(lines):
            return lines + lines[-1:]

        def resize(lines):
            f = lines[1].split("\t")
            return [lines[0], "\t".join([f[0], f[1], str(int(f[2]) + 1), f[3]]), *lines[2:]]

        def blank(lines):
            f = lines[1].split("\t")
            return [lines[0], "\t".join([f[0], f[1], "", f[3]]), *lines[2:]]

        def reseed(lines):
            f = lines[1].split("\t")
            return [lines[0], "\t".join([*f[:3], str(int(f[3]) + 1) + "\n"]), *lines[2:]]

        def cut(lines):
            return [*lines[:-1], lines[-1].rsplit("\t", 1)[0]]
        for change in (repeat, resize, blank, reseed, cut):
            with tempfile.TemporaryDirectory() as d:
                t = self.copy(d) / "cases" / "case-1" / "torrents-missing.tsv"
                t.write_text("".join(change(t.read_text().splitlines(keepends=True))))
                r = run("recount.py", t.parent.parent.parent)
                self.assertEqual((r.returncode, "DIFFERS" in r.stdout, r.stderr), (1, True, ""), change.__name__)

    def test_claims(self):
        r = run("check_claims.py", ROOT)
        self.assertIn("problems: 0;", r.stdout, r.stdout[-2000:] + r.stderr)
        clean = r.returncode  # 1 while a page still carries a known mismatch
        self.assertEqual(clean, 0 if "still on a page: 0" in r.stdout else 1)
        for old, new, expected in (("", "", None),  # an unchanged copy passes
                                   ("Active torrents | 25,386", "Active torrents | 25,387", "quote not found"),
                                   ("## Open questions", "There were 77 more.\n\n## Open questions", "77 is not in the register"),
                                   ("about 306\u2020 s", "about 306 s", "quote not found"),
                                   ("Active torrents | 25,386", "Active torrents | 25,386\u2020", "has \u2020 on the page")):
            with tempfile.TemporaryDirectory() as d:
                root = self.copy(d)
                page = root / "cases" / "case-1" / "measurements.md"
                page.write_text(page.read_text().replace(old, new, 1))
                r = run("check_claims.py", root)
                self.assertEqual(r.returncode, 1 if expected else clean)
                self.assertIn(expected or "problems: 0;", r.stdout)

    def test_the_register_cannot_be_thinned_or_mislabeled(self):
        for change, expected in ((lambda s: "".join(x for x in s.splitlines(keepends=True) if ",notes/procedure.md," not in x), "notes/procedure.md line"),
                                 (lambda s: s.replace(",checked,", ",fine,", 1), "unknown status"),
                                 (lambda s: s + "C999,results/README.md,", "a row is cut short"),
                                 (lambda s: s.replace("claim_id,", "claim,", 1), "its columns are not"),
                                 (lambda s: s.replace(",setting,", ",no-file,", 1), "lacks \u2020 on the page"),
                                 (lambda s: s.replace(",100 * a / b,", ",100 * a / (b - b),", 1), "cannot compute: ZeroDivisionError")):
            with tempfile.TemporaryDirectory() as d:
                root = self.copy(d)
                f = root / "results" / "claims.csv"
                f.write_text(change(f.read_text()))
                r = run("check_claims.py", root)
            self.assertEqual((r.returncode, r.stderr), (1, ""))
            self.assertIn(expected, r.stdout)

    def test_a_changed_result_fails_its_claims(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.copy(d)
            f = root / "results" / "swarm" / "piece-map-buckets.csv"
            f.write_text(f.read_text().replace("complete,315,", "complete,316,"))
            r = run("check_claims.py", root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("published 315, computed 316", r.stdout)

    def test_calculations_cannot_run_code(self):
        for text in ("__import__('os')", "a.real", "[1][0]", "open('x')", "'a' * 3"):
            with self.assertRaises(lib.Bad):
                check_claims.evaluate(text, {"a": 1})

    def test_index_hashes(self):
        for e in json.loads((ROOT / "results" / "index.json").read_text())["files"]:
            if e["status"] == "present":
                self.assertEqual(lib.file_sha256(ROOT / "results" / e["path"]), e["sha256"], e["path"])

    def test_swarm_files_hold_no_small_cell(self):
        for p in sorted((ROOT / "results" / "swarm").glob("*.csv")):
            for r in check_claims.load(p):
                for column, value in r.items():
                    if column in ("torrents", "tracker_reported_seeder", "dht_any_peer", "any_piece_map", "complete_copy_advertised",
                                  "complete_copy_in_at_least_one", "obtained", "not_obtained"):
                        self.assertNotRegex(value, r"^[1-4]$", f"{p.name} {column}")

    def test_no_small_cell_is_left_by_subtraction(self):
        pairs = [("tracker-rounds.csv", "eligible", c) for c in ("answered_by_any_tracker", "tracker_reported_seeder", "dht_any_peer")]
        pairs += [("piece-map-rounds.csv", "eligible", "any_piece_map"), ("piece-map-rounds.csv", "any_piece_map", "complete_copy_advertised"),
                  ("piece-map-rounds-probed.csv", "torrents", "complete_copy_in_at_least_one"), ("fetch-passes.csv", "targets", "obtained")]
        for name, whole, part in pairs:
            for r in check_claims.load(ROOT / "results" / "swarm" / name):
                if r[part].isdigit():
                    self.assertNotIn(int(r[whole]) - int(r[part]), range(1, 5), f"{name} {whole} - {part}")

    def test_tools_import_only_the_standard_library(self):
        for p in [*TOOLS.glob("*.py"), pathlib.Path(__file__)]:
            for name in re.findall(r"^(?:import|from) (\w+)", p.read_text(), re.M):
                self.assertTrue(name in sys.stdlib_module_names or (TOOLS / f"{name}.py").exists(), f"{p.name}: {name}")


if __name__ == "__main__":
    unittest.main()
