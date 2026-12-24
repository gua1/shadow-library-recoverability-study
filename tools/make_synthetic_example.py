"""Write the synthetic snapshots under examples/synthetic-snapshot/. Every byte is invented.

    python3 tools/make_synthetic_example.py OUTPUT_DIR

Deterministic: the same files every time. No real torrent, name, size or hash is used, and no content exists
for these descriptors: their piece hashes are SHA-1 values of short made-up strings.
"""

import collections
import hashlib
import json
import pathlib
import sys

import snapshot_lib as lib


def bencode(x):
    if isinstance(x, int):
        return b"i%de" % x
    if isinstance(x, str):
        x = x.encode()
    if isinstance(x, bytes):
        return b"%d:%s" % (len(x), x)
    if isinstance(x, list):
        return b"l" + b"".join(map(bencode, x)) + b"e"
    return b"d" + b"".join(bencode(k) + bencode(v) for k, v in sorted(x.items())) + b"e"


def descriptor(name, size, piece=16384, files=None):
    pieces = b"".join(hashlib.sha1(f"synthetic {name} piece {i}".encode()).digest() for i in range(-(-size // piece)))
    info = {"name": name, "piece length": piece, "pieces": pieces}
    if files:
        assert sum(n for n, _ in files) == size
        info["files"] = [{"length": n, "path": [p]} for n, p in files]
    else:
        info["length"] = size
    return bencode(info)


# name, collection, status, size, first snapshot that holds it, source type
TORRENTS = [
    ("synthetic-a1", "example_alpha", "active", 50000, 1, "original"),
    ("synthetic-a2", "example_alpha", "active", 70000, 1, "original"),
    ("synthetic-a3", "example_alpha", "active", 90000, 2, "fetched-raw"),
    ("synthetic-a4", "example_alpha", "active", 110000, None, None),
    ("synthetic-b1", "example_beta", "active", 32768, 1, "fetched-wrapper"),
    ("synthetic-b2", "example_beta", "active", 1000000, None, None),
    ("synthetic-g1", "example_gamma", "active", 1, 1, "fetched-raw"),
    ("synthetic-g0", "example_gamma", "obsolete", 20000, 1, "original"),
    ("synthetic-g9", "example_gamma", "obsolete", 30000, None, None),
    ("synthetic-x1", "", "out_of_catalog", 40000, 1, "fetched-raw"),
]


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    made = {}
    for name, group, status, size, since, source in TORRENTS:
        files = [(size - 7, "part-1.bin"), (7, "part-2.bin")] if name == "synthetic-a2" else None
        data = descriptor(name, size, files=files)
        made[hashlib.sha1(data).hexdigest()] = (data, group, status, size, since, source)
    entries = [{"btih": b, "group_name": g, "data_size": n, "obsolete": s == "obsolete"}
               for b, (_, g, s, n, _, _) in made.items() if s != "out_of_catalog"]
    (out / "catalog.json").write_text(json.dumps(entries, indent=1) + "\n")
    catalog = lib.read_catalog(out / "catalog.json")
    parent = None
    for number, sid, frozen in ((1, "S1-20000101T0000Z", "2000-01-01T00:00:30Z"), (2, "S2-20000102T0000Z", "2000-01-02T00:00:30Z")):
        d = out / sid
        d.mkdir(exist_ok=True)
        held = {b: v for b, v in sorted(made.items()) if v[4] and v[4] <= number}
        pack, lines = b"", ["\t".join(lib.HEADER)]
        for b, (data, group, status, size, _, source) in held.items():
            size = 0 if status == "out_of_catalog" else size
            lines.append("\t".join(map(str, (b, len(pack), len(data), hashlib.sha256(data).hexdigest(), source, status, group, size))))
            pack += data
        n = lib.recount(catalog, held)
        status = collections.Counter(v[2] for v in held.values())
        summary = {
            "snapshot_id": sid, "frozen_utc": frozen,
            "catalog": {"file": "catalog.json (synthetic)", "sha256": lib.file_sha256(out / "catalog.json"), "git_commit": "none: synthetic",
                        **{k: n[k] for k in ("active_ids", "active_bytes", "obsolete_ids")}},
            "verified_info": {s: status[s] for s in lib.STATUSES}, "sha1_failures": 0,
            "active_by_source_type": dict(collections.Counter(v[5] for v in held.values() if v[2] == "active")),
            "pack_bytes": len(pack),
            **{k: n[k] for k in ("active_held", "active_held_bytes", "active_missing", "active_missing_bytes")},
            "by_group": dict(sorted(n["by_group"].items(), key=lambda kv: -kv[1]["active"])),
        }
        if parent:
            summary.update(parent_snapshot=parent.name, parent_pack_sha256=lib.file_sha256(parent / "pack.bin"),
                           parent_manifest_sha256=lib.file_sha256(parent / "manifest.tsv"))
        (d / "pack.bin").write_bytes(pack)
        (d / "manifest.tsv").write_bytes(("\n".join(lines) + "\n").encode())
        (d / "summary.json").write_text(json.dumps(summary, indent=1))
        (d / "SHA256SUMS").write_text("".join(f"{lib.file_sha256(d / f)}  {f}\n" for f in lib.SUMMED))
        parent = d


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    main()
