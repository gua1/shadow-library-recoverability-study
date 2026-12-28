# Case 1: the per-torrent table

Two files list case 1 torrent by torrent: [torrents.tsv](torrents.tsv) has one row for every torrent in [the pinned catalog](measurements.md#the-catalog), and [torrents-missing.tsv](torrents-missing.tsv) lists only the active torrents for which the latest snapshot, R3, holds no descriptor. A torrent's descriptor is its info dictionary, the part of a .torrent file that names its files and carries its piece hashes; this and the other terms are explained in [the measurements](measurements.md). The files carry identifiers, sizes, checksums and counts. This repository hosts no .torrent files and no content; snapshot R3, which has the descriptors, is published in [a separate repository](https://github.com/gua1/shadow-library-descriptor-snapshots). A list of identifiers is not a statement about whether any book or paper is available. All times are UTC.

## Files

| File | Rows after the header | Bytes | SHA-256 |
|---|---|---|---|
| `torrents.tsv` | 25,505 | 4,443,665 | `587bfd0d1bde4290b03b1f9710a95fb3566a85682f712ed6ab8803aa6c149793` |
| `torrents-missing.tsv` | 4,917 | 332,441 | `4be5e1948dc1ac4eb74236ff4af2015e7225ebbd152535b2044f094f52e7aeeb` |

Both are UTF-8, tab-separated, with one header row and LF line endings, sorted by `btih`. An empty field means the column does not apply to that row. Open the raw TSV to see the complete table.

## Columns

| Column | Meaning |
|---|---|
| `btih` | The torrent's info-hash: 40 lowercase hex digits, the SHA-1 of its descriptor (every torrent in the catalog has a v1 info-hash, and every held descriptor is v1). |
| `catalog_status` | `active` or `obsolete`, as the catalog marks the torrent. |
| `collection` | The catalog's collection name for it (the catalog's `group_name`). |
| `catalog_bytes` | The content size the catalog lists for the torrent (its `data_size`), in bytes; not bytes the study holds. |
| `held_r1` | `yes` if snapshot R1-20261219T2040Z holds a verified descriptor for the torrent, otherwise `no`. |
| `held_r2` | The same for snapshot R2-20261220T0253Z. |
| `held_r3` | The same for snapshot R3-20261222T1002Z, the latest. |
| `descriptor_bytes` | For a held descriptor, its length in bytes. |
| `descriptor_sha256` | For a held descriptor, the SHA-256 of its bytes. |
| `source_type` | For a held descriptor, where it came from (below). |
| `dashboard_seeders` | For an active torrent, the seeder count in the ATor dashboard's scrape (below); not a measurement by the study. |
| `dashboard_scraped_utc` | For an active torrent, the time the dashboard's file gives for that scrape. |

`torrents-missing.tsv` has the columns `btih`, `collection`, `catalog_bytes` and `dashboard_seeders`, with the same meanings.

Values of `source_type`, as the snapshots' manifests give them. A descriptor found in more than one place gets the first label that applies:

- `original`: taken from an original .torrent file of an earlier bulk release;
- `fetched-wrapper`: from a .torrent file rebuilt around an info dictionary fetched from a swarm, in one of the folders the labeling rule covers;
- `fetched-raw`: an info dictionary fetched from a swarm, with no .torrent file for it in those folders. All 1,024 such rows also have a .torrent file built around them in a folder the rule does not cover, with an identical info dictionary.

Until snapshot R3, 843 of the `fetched-raw` rows were shown here as `fetched-raw-unchecked`, because their label had not been checked against the folders as they then stood. It has now been checked, and did not change.

## What the table adds up to

| Figure | R1-20261219T2040Z | R2-20261220T0253Z | R3-20261222T1002Z |
|---|---|---|---|
| Active torrents with a verified descriptor | 19,532 of 25,386 | 20,375 of 25,386 | 20,469 of 25,386 |
| Active torrents with none | 5,854 | 5,011 | 4,917 |
| Obsolete torrents with a descriptor | 10 | 10 | 10 |
| Active by source type: `original` / `fetched-wrapper` / `fetched-raw` | 17,639 / 1,712 / 181 | 17,639 / 1,712 / 1,024 | 17,639 / 1,806 / 1,024 |

The catalog has 25,505 rows, 25,386 active and 119 obsolete, and its active torrents fall into 25 collections. These figures match [the measurements](measurements.md#descriptors-on-hand), and the table's per-collection totals match the [result files](../../results/README.md). The sum of `descriptor_bytes` over a snapshot's held rows equals the size of its pack file.

## Held, and how to check a descriptor

A torrent counts as held in a snapshot when the snapshot holds a descriptor for it, the torrent's info dictionary, whose SHA-1 equals `btih`. To check a descriptor you have, take the bytes of the `info` value exactly as they appear in the .torrent file, without decoding and re-encoding them: their SHA-1 should equal `btih`, their length `descriptor_bytes`, and their SHA-256 `descriptor_sha256`. If all three match, the descriptor is byte for byte the one in the snapshot.

## Seeder counts

Each count is what one tracker reported at one moment, not a verified copy. 4,481 active torrents have a count of 0: these are the torrents the measurements call marked dead. The dashboard does not scrape obsolete torrents, so they have no count.

The counts are the ATor dashboard's, from one scrape at 2026-12-19 10:05:13, and the dashboard publishes newer figures every two hours in [its repository](https://github.com/Project-ELYX/ATor). They are cited from the fork [gua1/ATor](https://github.com/gua1/ATor), file `swarm_triage.json` at commit `db77cf9b5325598026a18ae544a90ce37d7102c2` on the dashboard's `data` branch.

## Where the columns come from

`btih`, `catalog_status`, `collection` and `catalog_bytes` come from ATor's catalog, `torrentlist_combined.json` at commit `3faffa67b0065dae1a1e1590b9de281b321b9730`, whose SHA-256 is in the [result files](../../results/README.md). `dashboard_seeders` and `dashboard_scraped_utc` come from the dashboard's scrape above. The catalog and the dashboard are ATor's work, credited here. `held_r1`, `held_r2`, `held_r3`, `descriptor_bytes`, `descriptor_sha256` and `source_type` describe the study's snapshots.

## Still missing

[torrents-missing.tsv](torrents-missing.tsv) lists the 4,917 active torrents in 15 collections for which R3 holds no descriptor. In the dashboard's scrape, 2,303 of the 4,917 had a seeder count of 0.

## Not in the table yet

A column for whether the study's own probes saw peers for a torrent, with a date, is planned. It needs a per-torrent count made in a way that publishes no peer address and nothing that could identify a peer, and that count has not been run yet.
