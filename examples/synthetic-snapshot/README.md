# A synthetic snapshot pair

Everything here is invented: the torrents, names, sizes, hashes and catalog. No content exists for these descriptors. The files show [the snapshot format](../../notes/snapshot-format.md) at a size a person can read.

| Path | What it is |
|---|---|
| `catalog.json` | Nine entries in three collections, with only the four fields the tools read |
| `S1-20000101T0000Z/` | A first snapshot: four active descriptors, one obsolete, one outside the catalog |
| `S2-20000102T0000Z/` | Its successor, with one descriptor added |
| `expected-verify.json` | What the verifier prints for the successor |

From the repository's root:

```text
python3 tools/verify_snapshot.py examples/synthetic-snapshot/S2-20000102T0000Z \
    --catalog examples/synthetic-snapshot/catalog.json \
    --parent examples/synthetic-snapshot/S1-20000101T0000Z
```

`python3 tools/make_synthetic_example.py OUTPUT_DIR` writes the catalog and both snapshots again, byte for byte.
