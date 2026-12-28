# What survives when a shadow library goes dark

This repository measures how much of a large shadow library's BitTorrent metadata is still reachable after its site goes offline, and tests whether a verified copy of what is reachable can be restored and used. It is written as a method to repeat for other libraries, one case at a time. Case 1, Anna's Archive, which went offline in mid-December 2026, is the first.

## Case 1 in short

A descriptor is the part of a .torrent file that names its files and carries its piece hashes; a snapshot is a frozen, checksummed set of descriptors. Both are explained under [How it works](#how-it-works).

![Case 1 progress. Active torrents with a verified descriptor: 19,532 of 25,386 (76.94%) in snapshot R1, 20,375 of 25,386 (80.26%) in snapshot R2 and 20,469 of 25,386 (80.63%) in snapshot R3. In R3, wikilib, r_collection and academia_edu have 682 of 5,208 (13.1%) and the other 22 collections 19,787 of 20,178 (98.1%). Availability layers: BitTorrent descriptors in use; folders published on IPFS looked up twice, two days apart; other layers none measured yet. Procedure items: 14 done, 1 partly done, 7 not done yet.](assets/case-1-progress.svg)

The bars count torrents with a verified descriptor, which is metadata; they do not show whether the books or papers themselves are available. Each square in the six procedure rows is one item, in the state these pages report; items differ in size, so the count is not a share of the work; the full charts are in [case 1's measurements](cases/case-1/measurements.md).

| Question | Answer so far |
|---|---|
| Of the 25,386 active torrents in the public catalog of case 1, how many have a verified descriptor on hand? | 20,469 (80.63%) in the third snapshot. The first had 19,532 (76.94%) and the second 20,375 (80.26%); the second left out 94 descriptors the study already had. The 4,917 still missing are concentrated: three collections have descriptors for 13.1% of their torrents, the other 22 for 98.1%. |
| Does a snapshot survive the loss of the machine that built it? | The first snapshot was restored from a copy held on a second machine. All 19,542 of its descriptors (19,532 for active torrents, 10 for obsolete ones) verified, and it was checked and ready to serve in about 2.5 minutes of machine time, not counting the time to move it between machines, which was not measured. |
| Did peers still advertise complete copies of torrents a dashboard marked "dead"? | For some. Of the 4,481 marked dead, 1,940 could be probed for which pieces their peers hold. Each was probed in 3 to 6 rounds. For 315, a peer advertised a complete copy at some point; for 875, peers answered but advertised no pieces at all; for 486, no peer returned a piece map. An advertisement is not a verified copy: no content was transferred. |
| Can the folders of books published on IPFS, a peer-to-peer network that finds files by a hash of their contents, still be fetched? | For most, not even the listing. In the latest run the study could fetch the listing of 388 of 3,024 published folders of Library Genesis and Z-Library books (12.8%); it asked for no files. Two days earlier the same client had fetched 242 (8.0%), and two readings are not a trend. Over the same two days the share of folders found to be announced fell from 98.7% to 40.6%. Almost all of the missing announcements were one peer's: it had announced nearly every folder, and when a separate run asked it, it answered "don't have" for each of them, which can mean absent or refused. |
| Can ordinary BitTorrent clients fetch descriptors from a server that holds nothing else? | In a closed test on one machine, libtorrent and Transmission fetched all 241 test descriptors, and aria2 all but the two over 8 MiB. Given the server's address directly, libtorrent took 6 s per descriptor by default, about 5 s of it spent on connection attempts this server does not accept, and 1 s once those were turned off; finding the server through a tracker, it took 4 s. Transmission worked in only one of the setups tried. |

The main figures are in [case 1's measurements](cases/case-1/measurements.md), and the result files hold more. These results concern torrent metadata and folder listings only; the study has not verified whether the books and papers themselves are still available.

## How it works

The approach is disaster recovery: take an inventory of what is still reachable, freeze a verified copy, restore that copy on a separate machine, and test that ordinary BitTorrent clients can fetch descriptors from a snapshot. Each step is reported as its own result; together they do not yet amount to a full independent rebuild.

A large library of this kind can publish through several layers. So far the method covers mainly one, BitTorrent descriptors. A descriptor is the part of a .torrent file that names its files and carries its piece hashes; with it, a client can check every byte of a download. A snapshot is a frozen, checksummed set of descriptors that can be copied, restored and checked without the machine that built it. A second layer, folders of books published on IPFS, has been looked up twice, two days apart. No other layer has been measured.

- [The method, step by step](notes/procedure.md)
- [How the results are checked, and by whom](notes/cross-checking.md)
- [Case 1: background](cases/case-1/background.md): the shutdown, the library's stated size, and where its source code is kept
- [Case 1: measurements](cases/case-1/measurements.md), [catalog](cases/case-1/catalog/README.md), [per-torrent table](cases/case-1/torrents.md) and [related efforts](cases/case-1/related-efforts.md)
- [Result files](results/README.md), indexed with their SHA-256 in [results/index.json](results/index.json)
- Snapshot R3, to download: [GitHub](https://github.com/gua1/shadow-library-descriptor-snapshots)
- [The snapshot format](notes/snapshot-format.md) and [offline tools](tools/README.md) to check a snapshot and recount the results
- [Revision history](notes/revisions.md)

## Boundaries

No book or paper content, .torrent file or magnet link is in this repository, and the study has not downloaded any book or paper content. Snapshot R3 itself, with what is needed to restore original .torrent files the library released, is published in [a separate repository](https://github.com/gua1/shadow-library-descriptor-snapshots); it is torrent metadata only. The test server that serves descriptors has only been run on closed test setups and has not been offered to the public; the study's experimental cache of recently seen peers, for finding seeders that come and go, has only been simulated. Case 1's [per-torrent table](cases/case-1/torrents.md) lists each catalog torrent's info-hash, with the size and SHA-256 of any descriptor held; the descriptors themselves are in that download. Nothing here identifies a peer: peers appear only as counts, per torrent or in total, and two IPFS peers are described only by how many folders they announced or said they have, whether they could be reached, and what they answered. This is an independent study.

## License

The text in this repository is by gua1 and is licensed under the Creative Commons Attribution 4.0 International License ([LICENSE](LICENSE)). The files under `results/`, and the two table files `cases/case-1/torrents.tsv` and `cases/case-1/torrents-missing.tsv`, are dedicated to the public domain under CC0 1.0 Universal ([results/LICENSE](results/LICENSE)). The code under `tools/` and `tests/`, the files under `schemas/` and `examples/`, and the catalog schema are under the MIT License ([tools/LICENSE](tools/LICENSE)). None of these licenses covers quoted material from others, the catalogs' collection names, or the names of other projects.
