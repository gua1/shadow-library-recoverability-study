# What survives when a shadow library goes dark

This repository measures how much of a large shadow library's BitTorrent metadata is still reachable after its site goes offline, and tests whether a verified copy of what is reachable can be restored and used. It is written as a method to repeat for other libraries, one case at a time. Case 1, Anna's Archive, which went offline in mid-December 2026, is the first.

## Case 1 in short

A descriptor is the part of a .torrent file that names its files and carries its piece hashes; a snapshot is a frozen, checksummed set of descriptors. Both are explained under [How it works](#how-it-works).

| Question | Answer so far |
|---|---|
| Of the 25,386 active torrents in the public catalog of case 1, how many have a verified descriptor on hand? | 20,375 (80.26%) in the second snapshot, up from 19,532 (76.94%) in the first. The 5,011 still missing are concentrated: three collections have descriptors for 12.0% of their torrents, the other 22 for 97.9%. |
| Does a snapshot survive the loss of the machine that built it? | The first snapshot was restored from a copy held on a second machine. All 19,542 of its descriptors (19,532 for active torrents, 10 for obsolete ones) verified, and it was checked and ready to serve in about 2.5 minutes of machine time, not counting the time to move it between machines, which was not measured. |
| Did peers still advertise complete copies of torrents a dashboard marked "dead"? | For some. Of the 4,481 marked dead, 1,940 could be probed for which pieces their peers hold. For 315 of those, a peer advertised a complete copy at some point over six rounds; for 486, no peer returned a piece map. An advertisement is not a verified copy: no content was transferred. |
| Can ordinary BitTorrent clients fetch descriptors from a server that holds nothing else? | In a closed test on one machine, libtorrent and Transmission fetched all 241 test descriptors, and aria2 all but the two over 8 MiB. Given the server's address directly, libtorrent took 6 s per descriptor by default, about 5 s of it spent on connection attempts this server does not accept, and 1 s once those were turned off; finding the server through a tracker, it took 4 s. Transmission worked in only one of the setups tried. |

The main figures are in [case 1's measurements](cases/case-1/measurements.md), and the result files hold more. These results concern torrent metadata only; the study has not verified whether the books and papers themselves are still available.

## How it works

The approach is disaster recovery: take an inventory of what is still reachable, freeze a verified copy, restore that copy on a separate machine, and test that ordinary BitTorrent clients can fetch descriptors from a snapshot. Each step is reported as its own result; together they do not yet amount to a full independent rebuild.

A large library of this kind can publish through several layers. So far the method covers one, BitTorrent descriptors. A descriptor is the part of a .torrent file that names its files and carries its piece hashes; with it, a client can check every byte of a download. A snapshot is a frozen, checksummed set of descriptors that can be copied, restored and checked without the machine that built it. Other layers, such as provider records for content-addressed copies on IPFS, are being researched and have not been measured.

- [The method, step by step](notes/procedure.md)
- [How the results are checked, and by whom](notes/cross-checking.md)
- [Case 1: measurements](cases/case-1/measurements.md) and [related efforts](cases/case-1/related-efforts.md)
- [Result files](results/README.md), indexed with their SHA-256 in [results/index.json](results/index.json)
- [Revision history](notes/revisions.md)

## Boundaries

No book or paper content, .torrent file, magnet link or list of info-hashes is published here, and the study has not downloaded any book or paper content. The test server that serves descriptors has only been run on closed test setups and has not been offered to the public; the study's experimental cache of recently seen peers, for finding seeders that come and go, has only been simulated. Nothing here describes an individual peer: only counts and other totals are published. This is an independent study.

## License

The text in this repository is by gua1 and is licensed under the Creative Commons Attribution 4.0 International License ([LICENSE](LICENSE)). The files under `results/` are dedicated to the public domain under CC0 1.0 Universal ([results/LICENSE](results/LICENSE)). Neither license covers quoted material from others, the catalogs' collection names, or the names of other projects.
