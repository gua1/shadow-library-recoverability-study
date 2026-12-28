# Snapshot format, version 1

A snapshot is a folder of four files that holds verified BitTorrent descriptors and says how they relate to a pinned catalog. A descriptor is a torrent's info dictionary, byte for byte. This page is the contract for reading one, or for building one that the study's tools accept. The three snapshots of case 1 follow it. R3 is published, in [a separate repository](https://github.com/gua1/shadow-library-descriptor-snapshots); it carries every descriptor of R1 and R2, which are not published separately. [A small synthetic pair](../examples/synthetic-snapshot/README.md) shows the format on invented data.

## The folder

The folder is named after the snapshot: a letter and a number, a hyphen, and the UTC minute at which its inputs were fixed, as in `R1-20261219T2040Z`. A later snapshot raises the number.

| File | Contents |
|---|---|
| `pack.bin` | The descriptors, back to back, with nothing before, between or after them |
| `manifest.tsv` | One row per descriptor: where it is in the pack, its hashes, and what the catalog says about it |
| `summary.json` | Counts and byte totals, and the catalog they were counted against |
| `SHA256SUMS` | SHA-256 of the three files above, in that order, each line being the hash, two spaces and the file name |

A snapshot depends on nothing outside its folder except the catalog. A server also needs an index from info-hash to position; it is made from `btih`, `pack_offset` and `info_len`.

## pack.bin

- Descriptors are in ascending order of `btih`, compared as lowercase hex text. That is also the order of the raw hash bytes.
- Offsets count bytes from 0. Each descriptor starts where the one before it ended, and the last ends at the end of the file.
- **A descriptor is the original bytes.** It is cut out of the .torrent file as it stands, or saved as the swarm sent it. It is never decoded and encoded again: that can change the bytes, and so the info-hash.
- Each one is exactly one bencoded dictionary with nothing after it, and its SHA-1 is its `btih`. This holds for BitTorrent v1 descriptors, the only kind this version covers. A v2 info-hash is a SHA-256.
- A descriptor may depart from bencoding's canonical form: a number with leading zeros, `-0`, or dictionary keys out of order or repeated. The info-hash is of the bytes as they are, so such a descriptor is kept unchanged. The verifier counts these in `not_canonical`, as a notice and not a failure. Every descriptor in case 1's snapshots is in canonical form.

## manifest.tsv

UTF-8, tab-separated, LF line endings with one after the last row, no quoting. The first line is the header, with these columns in this order. The types are also in [manifest-v1.schema.json](../schemas/manifest-v1.schema.json).

| Column | Type | Meaning |
|---|---|---|
| `btih` | 40 lowercase hex digits | Info-hash. Unique; rows ascend by it |
| `pack_offset` | whole number | First byte of the descriptor in the pack |
| `info_len` | whole number, 1 or more | Its length in bytes |
| `info_sha256` | 64 lowercase hex digits | SHA-256 of its bytes |
| `source_type` | `original`, `fetched-wrapper` or `fetched-raw` | Where the bytes came from (below) |
| `catalog` | `active`, `obsolete` or `out_of_catalog` | Status in the pinned catalog |
| `group` | text | The catalog's collection; empty when out of the catalog |
| `data_size` | whole number | Content size the catalog lists, in bytes; 0 when out of the catalog |

Whole numbers are decimal digits with no sign, separator or leading zero.

## Which source wins

One info-hash gets one row, whatever number of files gave it. Since every candidate has the same SHA-1, only the label is at stake. The builders looked in this order, in the folders the labeling rule covers, and kept the first it found:

1. `original`: an original .torrent file from an earlier bulk release;
2. `fetched-wrapper`: a .torrent file rebuilt around an info dictionary that a peer sent;
3. `fetched-raw`: the info dictionary itself, as a peer sent it.

## What is left out

| Input | What the builder does |
|---|---|
| SHA-1 is not the info-hash it was filed under | Leaves it out. The builders of R2 and R3 count these in `sha1_failures`; both counts are 0. R1's inputs were indexed first, and the index kept its own count of paths it could not use: 2. Those were two folders whose names end in `.torrent`, not files; the .torrent files inside them were read, so no descriptor was left out. This follows from the indexing code, its count and a later listing of the same folders; the step was not rerun |
| Not exactly one dictionary | The builders of R2 and R3 leave it out and list it in a build report. R3's found one such file, in two places (so `snapshot-3-build.json` counts two rejections); it was already broken in the bulk release. R1's builder did not check; the restore drill later found none |
| Same info-hash twice | Keeps one, by the order above |
| Info-hash not in the catalog | R1's builder would have kept it as `out_of_catalog`, except one from a .torrent file over 1 MiB, which its indexing step dropped; the builders of R2 and R3 add none. No snapshot has one |
| Marked obsolete in the catalog | Keeps it, marked `obsolete` |
| A folder the builder was not told about | R2's builder read the one folder it was given and could not notice another, so R2 left out 94 descriptors. R3's builder takes a listing of every folder that holds descriptors, and stops, writing nothing, if one is neither a source nor ruled out with a reason |

## A snapshot with a parent

A later snapshot carries every row of its parent. Seven of the eight columns stay exactly the same, `source_type` included, and so do the bytes. Only `pack_offset` changes, because new rows are inserted in order. In case 1, the descriptors R2 added are labeled `fetched-raw`, and those R3 added `fetched-wrapper`, because R3 read them from rebuilt .torrent files.

## summary.json

The fields are in [snapshot-summary-v1.schema.json](../schemas/snapshot-summary-v1.schema.json).

- `catalog` names the catalog file, its SHA-256 and its commit, and gives its active entries, their content bytes and its obsolete entries.
- `verified_info` counts rows by status, and `active_missing` and `active_missing_bytes` are the catalog's active total less what is held. The other coverage counts concern active torrents only.
- `by_group` has, for each collection with an active entry, the active entries (`active`), their content bytes (`bytes`), and the part held (`held`, `held_bytes`). Collections run from most active entries to fewest; ties keep the catalog's order.
- `frozen_utc` is when the summary was written, some time after the minute in the name.
- A snapshot with a parent, which has a lower number and is no later, names it in `parent_snapshot`, with the SHA-256 of the parent's pack and manifest.

The file is indented by one space and has no final newline, so a rebuild from the same inputs gives the same bytes apart from `frozen_utc`.

## Checking one

[tools/verify_snapshot.py](../tools/README.md) checks a snapshot against this page, and against its catalog and its parent if you have them.
