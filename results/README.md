# Results

Files for independent checking, in JSON and CSV. Every file here so far belongs to case 1. **Start at [index.json](index.json).** It lists every result file with its SHA-256, when it was produced, its basis (measured, documented, inferred or synthetic; `index` for the register of numbers), the snapshot and catalog it was computed from, and the files planned but not produced yet. Someone fetching files needs only that one address to find the rest.

No file here holds a peer address, a .torrent file, a magnet link, a list of info-hashes or any snapshot manifest; the info-hashes are in case 1's [per-torrent table](../cases/case-1/torrents.md), outside this folder. Files from real data carry aggregate measurements, test conditions, outcomes and checksums. A snapshot's own files are identified here by their SHA-256 and row counts; every manifest field except the pack offset is in that table. The descriptors themselves are in snapshot R3, published in [a separate repository](https://github.com/gua1/shadow-library-descriptor-snapshots).

## Reference inputs

| Input | Value |
|---|---|
| Catalog | ATor `torrentlist_combined.json`, commit `3faffa67b0065dae1a1e1590b9de281b321b9730` |
| Catalog SHA-256 | `e296851bc1d5cb9bbe8d103909768fdd76075747caa48d3e6fd4b6e6ca70e2fa` |
| Snapshot R1-20261219T2040Z | manifest SHA-256 `d7d2cf1557ad7fb23337d20ae81eaf806509009649c6e3b35a94364d90e76585`, 19,542 rows; pack SHA-256 `295cc70bcb70c2e1a8cb3934c37d73a0471d5642da61fa87b423748a958571f1`, 6,753,752,458 bytes |
| Snapshot R2-20261220T0253Z | manifest SHA-256 `93c625269fab4eb1f8e937e5ce24f019b53136d59c5a866c857b70cc4885ece4`, 20,385 rows; pack SHA-256 `eea745a22a1ddbe4992eff1a2cdf493066aa8385ba50cf395475efc6e026909a`, 7,946,273,648 bytes |
| Snapshot R3-20261222T1002Z | manifest SHA-256 `cfb4a0f90c1ab25160c616e3538e2ca095b5a01fd372204d79d98b63a744059f`, 20,479 rows; pack SHA-256 `1fa7f8ba7f8a7de149965ab4d5140c5134d79a27e2fd4e1efca4db06db119214`, 8,123,437,787 bytes |

The check scripts, which are not published here:

| Script | SHA-256 |
|---|---|
| `R1Audit.py` | `abf391acd11efbda7528d702d0cc3297e18f7e7a39ca1719e5d28907651354a2` |
| `Coverage.py` | `526616ed4486dd6f25211cdeb4e2e782b55a6ddfc6fd64b45125c84f083ea7a1` |
| `LocalCheck.py` | `42ecae5cfaaef915c995ae89a5e1db28ab4c25248fe8cd290d3f73fc5c35f936` |
| `Timing.py` | `f3ec5c5ca6af43e3f02eebe15c28fe118ef3a3bb4f1c26646032c1f3393c83b5` |

## How to check a file

1. Fetch `index.json` and the file, and compare the file's SHA-256 with its entry: `sha256sum <file>`.
2. Only for someone who holds the snapshot and the check scripts; the scripts, and snapshots R1 and R2, are not published: confirm that your catalog and snapshot hash to the values above. Rerunning the audit or coverage script should reproduce `restore-drill/r1audit.json` and `restore-drill/coverage.csv` exactly. Rerunning a timed or synthetic test should reproduce its outcomes, not its exact times.
3. Report a mismatch with the file name and both hashes.

## Contents

| Folder | Contents | Basis |
|---|---|---|
| [aggregates/](aggregates/) | One JSON file per piece of work: the recount of R1 (`snapshot-1-recount.json`), the restore drill (`restore-drill.json`), the build and checks of R2 with R1 and R2 side by side per collection (`snapshot-2-build.json`), the same for R3 with R2 (`snapshot-3-build.json`), the client timing, server memory and robustness tests (`client-timing.json`), the comparison of two file indexes (`file-index-comparison.json`), and the three runs of the probe of folders published on IPFS (`ipfs-folders.json`) | measured |
| [catalog/](catalog/) | The pinned catalog's counts and byte totals by status and collection (`baseline.json`), as [defined for case 1](../cases/case-1/catalog/README.md) | documented |
| [swarm/](swarm/) | The probes of the torrents marked dead, as counts of torrents: who was probed, each round, each outcome, the fetch passes, and the method (`method.json`) | measured |
| [restore-drill/](restore-drill/) | The audit script's output (`r1audit.json`) and the coverage script's output (`coverage.csv`), unchanged, from the restore drill of R1 | measured (the audit); inferred (the coverage table, whose gap counts are built into its script) |
| [synthetic/](synthetic/) | **Synthetic test data, not the real snapshot.** The four check scripts run twice on made-up data with no network connection: per-run case counts (`check-script-self-tests.json`), one row per client check (`localcheck-synthetic.csv`), and median timings per requester setting (`timing-synthetic.csv`) | synthetic |
| [claims.csv](claims.csv) | A register of the numbers on the main pages, with the file and calculation behind each where there is one (below) | index |

The charts in [assets/](../assets/) are drawn by a script, not published here, from the result files and from `progress.json`. That file is kept by hand: it names the result file and key behind each charted figure, and gives the state of each item of case 1's procedure with the page, heading and words that report it. It is not a result file, so `index.json` does not list it.

In `localcheck-synthetic.csv`, `passed` means the row behaved as the script expects: the 8,388,609-byte aria2 row passes because aria2 refused it.

The aggregate files are the programs' own summaries, with selected fields and keys renamed, removed or summarized for publication: a machine's name, a file location or a raw log line is replaced by a plain description, and in `client-timing.json` Transmission's failure reasons are summarized, and aria2's are quoted without their source-location prefix. Snapshot R2's name is used as its public identifier.

Reading `client-timing.json`:

- Most runs used a copy of the server with timing fields added; `raw-origresp` is the same client against the unmodified server.
- Per-connection counts and first-attempt times for the raw client can include the previous descriptor's connection, because the window that assigns connections to a descriptor opens 2 ms early; some first-attempt times are negative for that reason. The stage times are not affected.
- In the failing Transmission runs, the last row can include the next run's first connection.
- In `tr-ns-utp-clear`, the summary keeps six failure entries for ten failed tests; why four have none is not known.
- Millisecond figures carry some noise from other load on the machine. Delays of about a second or longer repeated across descriptors run under the same settings.

## Reading the swarm files

- Start with `method.json`: definitions, settings, known defects, and what was left out. A setting that was not recorded says "unknown".
- Every count is a number of torrents, never of peers, except in `metadata-torrents.csv`, which counts the pieces and log readings of three torrents. A count of 1 to 4 torrents is shown as `<5` or merged with its neighbor, so that no cell points at a single observation.
- `piece-map-rounds.csv` has a different denominator in its first three rounds, because file lists were still arriving.
- A tracker's seeder count and a peer's advertised pieces are claims. None of these files shows that any content exists.

## Tracing a number

`claims.csv` has a row for each number written in digits on the front page, in the notes on procedure and cross-checking, on case 1's pages and on this page. Numbers written as words, and those drawn in the charts, are not in it.

| Column | Meaning |
|---|---|
| `document`, `section`, `quote` | Where the number is; the quote is exact |
| `position`, `published` | Which number in the quote it is, and how it is written |
| `inputs`, `calculation`, `rounding` | The result file and field for each name, the arithmetic on those names, and the decimals (or the part of a time, or the minute in a snapshot's `name`) shown |
| `status` | See below |
| `note` | What a reader should know about the number, or what is missing |

| Status | Meaning |
|---|---|
| `checked` | The calculation gives the published number |
| `mismatch` | The calculation gives another number |
| `no-file` | The number is stated on the page, and no file here supports it. The page marks it †, and `note` says what is missing |
| `documented` | Taken from the outside source the page names |
| `setting` | A setting, limit, definition or software version, not a result |

[tools/check_claims.py](../tools/README.md) recomputes every row that can be recomputed, and fails if a page has a number with no row.

## License

The files in this folder are dedicated to the public domain under CC0 1.0 Universal ([LICENSE](LICENSE)).
