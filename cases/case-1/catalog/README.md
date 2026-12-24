# Case 1: the catalog, defined

Case 1's coverage (how many of its active torrents, and of the bytes they stand for, have a verified descriptor) is a share of one file: ATor's `torrentlist_combined.json`, at one commit. This page says what that file contains and how the study reads it, so that the totals still make sense if the file's own repository disappears. The field types are in [schema.json](schema.json), and the exact counts and byte totals, by status and collection, are in [baseline.json](../../../results/catalog/baseline.json). All times are UTC.

## Which file

| Property | Value |
|---|---|
| Upstream file | `torrentlist_combined.json`, in ATor's repository |
| Commit | `3faffa67b0065dae1a1e1590b9de281b321b9730`, committed 2026-12-19 05:52 |
| Size | 21,520,817 bytes |
| SHA-256 | `e296851bc1d5cb9bbe8d103909768fdd76075747caa48d3e6fd4b6e6ca70e2fa` |

A copy found elsewhere is the same file if its SHA-256 matches. [The per-torrent table](../torrents.md) keeps the fields the study counts by (info-hash, status, collection and content size), but not the rest, so the original file cannot be rebuilt from it.

## How the study reads it

- **One entry, one torrent.** The file is a JSON list. An entry is identified by `btih`, its info-hash: 40 lowercase hex digits, used exactly as written. The magnet link in each entry carries the same info-hash.
- **Duplicates.** There are none: every `btih` is distinct. The snapshot builder would keep the last of two entries with one info-hash; the published [recount](../../../tools/README.md) stops with an error instead.
- **Status.** `obsolete` is true or false. An entry with `false` is **active**, and only active entries are in the denominator. An entry with `true` is **obsolete**: counted separately, never as missing. A third status, **out_of_catalog**, is the study's own, for a descriptor whose info-hash is not in the file; no case 1 snapshot has one.
- **Nothing else excludes an entry.** Entries marked `embargo`, `is_metadata` or `partially_broken` count like any other.
- **Collection.** The collection is `group_name`, unchanged. Each collection belongs to one `top_level_group_name`; the mapping is in baseline.json.
- **Size.** `data_size` is in bytes and is the content the torrent describes. `torrent_size` is the size of its .torrent file. TB on these pages are decimal; TiB are binary.
- **Missing values.** There are none: every entry has every field, and no field is null. The builder would count a missing `data_size` as 0.

## Totals

| Status | Torrents | Content bytes | Bytes of .torrent files |
|---|---|---|---|
| Active | 25,386 | 1,531,007,005,831,099 | 21,559,001,811 |
| Obsolete | 119 | 28,979,867,624,690 | 11,414,654 |
| Both | 25,505 | 1,559,986,873,455,789 | 21,570,416,465 |

The active entries fall into 25 collections and the obsolete ones into 9 of the same 25.

## What is not known

- The study has found no definition of these fields by the upstream project. The meanings above are read from the names and values, and hold for this file only.
- What `embargo`, `partially_broken` and `random` are for is unknown.
- `seeders`, `leechers` and `completed` are older counts, with their own time in `stats_scraped_at`. The study does not use them: the seeder counts it cites come from a [later scrape](../torrents.md#seeder-counts).
