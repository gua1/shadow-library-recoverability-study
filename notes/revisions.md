# Revisions

| Date (UTC) | What changed |
|---|---|
| 2026-12-21 | First public revision (03:37 UTC), with case 1's results up to this date. |
| 2026-12-21 | Added coverage charts from the result files, procedure status from the study pages, and case 1's per-torrent table and list of torrents whose descriptor is missing. |
| 2026-12-22 | Case 1 moved to snapshot R3, with the corrections below. Added the first IPFS results, the swarm counts by round, the catalog's definition and totals, the snapshot format, offline tools that check the snapshots and recount the table, and a register of the numbers on the main pages. |
| 2026-12-23 | Added a repeat of the IPFS lookups, two days after the first. The pages lead with its result and keep the first run and the separate run with another client apart from it. |
| 2026-12-24 | The code, schemas and examples are under the MIT License. |
| 2026-12-24 | Added [case 1's background](../cases/case-1/background.md) from public sources: the shutdown, the library's stated size and the copies of its source code. Added ArchiveBot's jobs and the Wayback Machine's capture lists to related efforts. |
| 2026-12-28 | Snapshot R3 is published, with an add-on that restores original .torrent files the library released, in [a separate repository](https://github.com/gua1/shadow-library-descriptor-snapshots). Added links to it on the study's pages. |

## Corrections made with snapshot R3

Each was checked against the files in [results/](../results/README.md) before it was changed.

| Where | Was | Now | Why |
|---|---|---|---|
| Coverage in R2 (case 1's measurements) | presented as all the study had | the same figures, with a note that R2 left out 94 descriptors | R2's builder read one folder of fetched descriptors; 94 more, fetched before R2 was built, were in another. R3 has them: 20,469 of 25,386 active torrents (80.63%), against 20,375 (80.26%) in R2 |
| Size of the 269 marked-dead torrents with a seeder on one of six trackers | about 18.7 TiB | about 18.3 TiB | The sum in GiB had been divided by 1,000 instead of 1,024 (`swarm/tracker-rounds.csv`: 18.266) |
| Torrents with a complete copy advertised "in every round" | only 11 | 11, in every round each was probed in; fewer than 5 of them were probed in all six | Torrents were probed in 3 to 6 rounds (`swarm/method.json`, `swarm/piece-map-rounds-probed.csv`) |
| Complete copies found in a single round | "one round alone found 48", with no denominator | round 1 found 48 of the 661 torrents it probed; the most in one round was 116 of 1,940, in round 4 | All 1,940 torrents were probed only in rounds 4 to 6 (`swarm/piece-map-rounds.csv`) |
| Torrents whose best peer advertised under 10% | 1,010, in one row | 135 above zero and under 10%, and 875 whose peers all advertised no pieces | The single row hid that, for most of them, the peers that answered advertised no pieces (`swarm/piece-map-buckets.csv`) |
| Marked-dead torrents with no file list | about 2,540: "two counts, 2,541 and 2,546, not yet reconciled" | 2,541 | 5 file lists had been saved but were logged as failed when the fetch was restarted (`swarm/method.json`) |
| Numbers with no result file behind them | not marked | marked †, 22 in all, among them the 11 of the peer-cache simulation | No output file was found for them, or the file is not published (`claims.csv`, status `no-file`) |
| `source_type` of 843 rows in the per-torrent table | `fetched-raw-unchecked` | `fetched-raw` | The label was checked against the folders the labeling rule covers, as they now stand, and holds (`aggregates/snapshot-3-build.json`) |
