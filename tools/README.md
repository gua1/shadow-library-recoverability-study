# Offline tools

Small programs that check this repository and any snapshot you hold. They need Python 3.10 or later and nothing else: no packages, no network. They only read files, except `make_synthetic_example.py`, which writes to the folder you name. Run them from the repository's root.

| Program | What it answers | What it needs |
|---|---|---|
| `recount.py` | Do the per-torrent table, the list of missing torrents, the catalog totals and the snapshots' result files (`results/aggregates/snapshot-*.json`) agree on what each snapshot holds, lacks and adds? | This repository |
| `check_claims.py` | Does each number on the pages follow from a result file, and is each one that has none marked †? `--list no-file` shows those | This repository |
| `verify_snapshot.py` | Does a snapshot follow [the format](../notes/snapshot-format.md), byte for byte, and match its catalog and parent? | A snapshot, and optionally its catalog and parent |
| `make_synthetic_example.py` | What does a snapshot look like? Writes [the synthetic pair](../examples/synthetic-snapshot/README.md) | Nothing |

Each exits with 0 if everything agrees, 1 if something does not, and 2 if it was called wrongly or could not read a file. `make_synthetic_example.py` only writes. A descriptor that is valid but not in bencoding's canonical form is counted in the `not_canonical` field of `verify_snapshot.py`'s report, and does not change the exit code.

```text
python3 tools/recount.py
python3 tools/check_claims.py
python3 tools/verify_snapshot.py SNAPSHOT_DIR --catalog cases/case-1/torrents.tsv --parent PARENT_DIR
python3 -m unittest discover -s tests
```

`--catalog` takes either the upstream catalog file or this repository's per-torrent table, so a copy of any case 1 snapshot can be verified without the upstream file. On a case 1 snapshot, a pack of about 8 GB, checked with its parent, `verify_snapshot.py` takes several minutes and prints nothing until it ends.

## Limits

- `check_claims.py` also exits with 1 while a page still carries a number the register marks `mismatch`.
- `check_claims.py` shows that a number follows from a result file. It cannot show that the result file is right.
- `recount.py` works from the published table, which the study made. From it, it recounts what each snapshot holds, lacks and adds, in torrents and bytes, in total and by collection; the source types of what it holds and adds; and the sizes of the descriptors it holds. It also rebuilds each manifest to compare its SHA-256. It does not compare the SHA-256 of a pack, a summary or the catalog, what is inside the descriptors, what the builders read or rejected, times, or the outcomes of checks. The top of the program lists the fields. The descriptors themselves can only be checked with a snapshot; R3 is published in [a separate repository](https://github.com/gua1/shadow-library-descriptor-snapshots).
- These programs were written after the results, for readers. They are not the programs that built or first checked the snapshots; [results/README.md](../results/README.md) lists the check scripts used then.

## License

MIT ([LICENSE](LICENSE)), for the code in `tools/` and `tests/`, the files in `schemas/` and `examples/`, and the catalog schema.
