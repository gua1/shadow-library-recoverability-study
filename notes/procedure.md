# Procedure

The method treats a library going dark as a disaster-recovery problem. For each case it measures three things: how much of what the library published can still be found and verified; whether a frozen, verified copy can be restored from a second machine, and how long that takes; and whether ordinary BitTorrent clients can fetch descriptors from a snapshot (in case 1, a later snapshot than the one restored). What survives the loss of the library alone is reported separately from what survives the loss of the study's own working copy as well.

The steps below are meant to be repeated for each case; so far they have been run for case 1 only. Where a step names a tool, a file or a figure, it is the one used in [case 1](../cases/case-1/measurements.md).

## 1. Pick the layers and pin a catalog

A large shadow library can publish its holdings through more than one layer: bulk downloads, torrents, mirrors, content-addressed copies. Each layer needs a catalog of what the library said it published, pinned so that every count has a fixed denominator.

| Layer | Status |
|---|---|
| BitTorrent descriptors (the info dictionary of each torrent) | in use; case 1 |
| Folders published on IPFS, by their identifiers | looked up twice in case 1, two days apart |
| Other layers | none measured yet |

In case 1 the catalog is `torrentlist_combined.json` from ATor, a public seeder-health dashboard for the library's torrents, pinned to one commit and checked by its SHA-256 in the recount, the restore drill and the builds of the second and third snapshots. It lists each torrent's info-hash, collection, size, status and the size of its .torrent file.

## 2. Gather what can be verified, without content

- **Descriptors** come from the original .torrent files of an earlier bulk release, and from swarms in metadata-only mode. A descriptor counts only if its SHA-1 equals the torrent's info-hash (for BitTorrent v1 torrents, which is all of case 1; a v2 info-hash is a SHA-256).
- **Contact with swarms.** Apart from the library's own metadata torrents (in case 1, its bundle of .torrent files and its file-list records, downloaded in full or in part), all swarm contact is metadata only. The fetcher puts each torrent in libtorrent's upload-only mode, so it never requests a content piece. It saves the info dictionary when one arrives, records which pieces each connected peer advertises, and drops the torrent. Probes also query trackers and the DHT in repeated rounds, because seeders come and go.
- **Copies on IPFS.** For each published folder identifier, a probe looks up which peers announce the folder, tries to ask each of them whether it has the folder, and fetches the top block of the folder's listing from one that says yes. It requests no file, and it serves and announces nothing.
- **Peers stay private.** Nothing that identifies a peer is published. Observations are published as counts and other totals; the one exception, on IPFS in case 1, is how many folders two unnamed peers announced or said they have, whether they could be reached, and what they answered.

## 3. Freeze a snapshot

A snapshot freezes the descriptors held at one moment into a directory that, with the pinned catalog, is enough to restore them and check their coverage: one pack file holding the info dictionaries back to back; a manifest giving each one's info-hash, offset, length, SHA-256, source type, catalog status and collection; a summary of the counts; and a checksum file. Serving them again also needs an index, which is rebuilt from the manifest. A later snapshot carries every earlier descriptor unchanged. The builder starts from a listing of every folder that holds descriptors, and stops if one is not accounted for; case 1's second snapshot was built from one named folder, and left out 94 descriptors that were in another. In case 1 a snapshot's name records, in UTC, the minute its inputs were fixed: R1-20261219T2040Z, then R2-20261220T0253Z, then R3-20261222T1002Z. The exact layout is in [the snapshot format](snapshot-format.md).

## 4. Restore drill

Copy a snapshot to a second machine, leave the original machine out of it, and work in a test environment with no network connection: check the copy's hashes against a separately kept record, run separately written check scripts against the copy and the pinned catalog and compare their results with each other, rebuild the test server's index from the manifest, and serve and verify every descriptor over loopback. Time each step.

## 5. Test that ordinary clients can use a snapshot

The test server is a small asyncio program that answers metadata requests (BEP 9, `ut_metadata`) from a snapshot. It reads each 16 KiB block from the pack when it is asked for, keeps no second copy, and advertises no pieces. It is run only on loopback or a closed test network. Peer discovery is off, apart from a local test tracker and, in one libtorrent run, the DHT turned on with no way to reach other nodes. In case 1 the restore drill served snapshot R1 to the study's own client, and a separate run served snapshot R2 to libtorrent, aria2 and Transmission.

A second experiment, a rolling cache of recently seen peers to find seeders that come and go, has been simulated but not yet tested on real rounds.

## 6. Cross-checks

The rules are in [cross-checking](cross-checking.md). In case 1, four scripts written by the checking system, the separate system described there, check the work:

| Script | What it does | Needs |
|---|---|---|
| `R1Audit.py` | Audits a frozen snapshot against the pinned catalog: slice bounds, SHA-1 against the info-hash, SHA-256 of each slice, catalog status, collection and size, contiguity of the pack, whole-file checksums, and the totals built into the script for R1. Writes JSON; exit 0 matched, 1 audit failure, 2 misuse | Python standard library |
| `Coverage.py` | Writes a per-collection table of active torrents, reported gaps and inferred holdings as CSV. Its gap counts are built into the script, so it infers coverage rather than measuring it; `R1Audit.py` is the measured cross-check | Python standard library |
| `LocalCheck.py` | Reproduces the client checks on loopback with synthetic info dictionaries of 82 bytes, 8 MiB, 8 MiB plus one byte, and 15,120,000 bytes | libtorrent, aria2 |
| `Timing.py` | Times metadata retrieval under four requester settings (uTP on or off, encryption on or off) against a plaintext-only source | libtorrent |

Each script's SHA-256 is listed in [results/README.md](../results/README.md). The scripts themselves are not published here, so step 2 of "How to check a file" there can only be done by someone who has them.
