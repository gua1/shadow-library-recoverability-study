# Case 1: measurements

Case 1 is Anna's Archive, a large shadow library that went offline in mid-December 2026. Its torrents are listed in the public [ATor catalog](https://github.com/Project-ELYX/ATor). This page holds the main figures measured for it so far, and the result files hold more detail; the method is in [the procedure](../../notes/procedure.md), and the shutdown itself is in [the background](background.md). All times are UTC.

Types of evidence on this page:

- **measured**: observed in a run by the study;
- **documented**: taken from a published source, such as the catalog or a dashboard;
- **inferred**: reasoned from measurements;
- **modeled**: a simulation, not an observation of real swarms;
- **synthetic**: measured on made-up test data rather than real torrents.

The tables and the text beside them identify documented, inferred, modeled and synthetic figures. A number marked † has no result file here behind it: no output file was found for it, or the file that has it is not published. [The register of numbers](../../results/README.md#tracing-a-number) says what is missing for each.

Terms: a torrent's **descriptor** is its info dictionary, the part of a .torrent file that names its files and carries its piece hashes. A **swarm** is the set of peers sharing one torrent, and a **seeder** is a peer that says it has all of it. A torrent is identified by its **info-hash**, the SHA-1 of its descriptor (every torrent in case 1 is BitTorrent v1). A **tracker** is a server that tells clients which peers share a torrent, and the **DHT** is a network clients use to find peers without one. **Loopback** means a program talking to another program on the same machine, with nothing sent over a network.

## The catalog

The ATor catalog file `torrentlist_combined.json`, pinned to commit `3faffa67` and checked by its SHA-256 (in [results/README.md](../../results/README.md)) in the recount, the restore drill and the builds of R2 and R3. Its fields, the rules for reading it and its exact totals are in [the catalog, defined](catalog/README.md).

| Figure | Value | Basis | When (UTC) |
|---|---|---|---|
| Active torrents | 25,386 | documented | catalog commit, 2026-12-19 05:52 |
| Bytes of content they represent | 1,531,007,005,831,099 (about 1.53 PB) | documented | same |
| Obsolete entries, counted separately | 119 | documented | same |
| Combined size of the active torrents' .torrent files, as the catalog lists them | 20.078 GiB | documented | same |

## Descriptors on hand

A descriptor counts as held only if its SHA-1 equals the torrent's info-hash. [The per-torrent table](torrents.md) lists every catalog torrent, with the size and SHA-256 of each held descriptor (not the descriptor itself), and the torrents still missing one. The descriptors held at one moment are frozen into a snapshot (see [step 3 of the procedure](../../notes/procedure.md#3-freeze-a-snapshot)).

![Active torrents with a verified descriptor, by snapshot. R1-20261219T2040Z: 19,532 of 25,386 (76.94%), torrents that represent 1,185,548,463,935,144 of 1,531,007,005,831,099 bytes of content as the catalog lists them (77.44%). R2-20261220T0253Z: 20,375 of 25,386 (80.26%), representing 1,232,710,600,014,855 bytes (80.52%). R3-20261222T1002Z: 20,469 of 25,386 (80.63%), representing 1,241,897,542,556,150 bytes (81.12%).](../../assets/case-1-coverage-by-snapshot.svg)

There are two bars per snapshot, one for torrent count and one for catalog content bytes. The count bars count torrents with a verified descriptor, which is torrent metadata, and the byte bars give the content those torrents represent as the catalog lists it, not bytes downloaded; neither shows whether the books or papers themselves are available.

| Figure | R1-20261219T2040Z | R2-20261220T0253Z | R3-20261222T1002Z |
|---|---|---|---|
| Inputs fixed (the minute in the name), UTC | 2026-12-19 20:40 | 2026-12-20 02:53 | 2026-12-22 10:02 |
| Frozen, UTC | 2026-12-19 20:43:58 | 2026-12-20 02:54:10 | 2026-12-22 10:02:56 |
| Active torrents with a verified descriptor | 19,532 of 25,386 (76.94%) | 20,375 of 25,386 (80.26%) | 20,469 of 25,386 (80.63%) |
| Bytes of content those torrents represent | 1,185,548,463,935,144 (77.44%) | 1,232,710,600,014,855 (80.52%) | 1,241,897,542,556,150 (81.12%) |
| Active torrents with no descriptor | 5,854 (345,458,541,895,955 bytes) | 5,011 (298,296,405,816,244 bytes) | 4,917 (289,109,463,274,949 bytes) |
| Descriptors in the snapshot | 19,542: 19,532 for active torrents and 10 for torrents the catalog marks obsolete | 20,385, with the same 10 | 20,479, with the same 10 |
| Active descriptors from original .torrent files / rebuilt from info dictionaries fetched from swarms / raw fetched info dictionaries | 17,639 / 1,712 / 181 | 17,639 / 1,712 / 1,024 | 17,639 / 1,806 / 1,024 |
| Size of the snapshot's pack file | 6,753,752,458 bytes | 7,946,273,648 bytes | 8,123,437,787 bytes |
| Descriptors failing SHA-1 verification | 0 of 19,542 | 0 of 20,385 | 0 of 20,479 |
| Collections with at least one gap | 17 | 15 | 15 |

R3 is the current snapshot; R1 and R2 are kept as history.

**What R2 left out.** R3 adds 94 descriptors that the study had already fetched when it built R2. R2's builder read one folder of fetched descriptors, and these were in another, so R2's count was 94 too low for what the study held at the time. No peer was contacted for R3. All 94 are for torrents that ATor's dashboard marked dead, and they add 177,164,139 bytes to the pack. R3's builder works from a listing of every folder that holds descriptors, and stops if one of them is not accounted for.

R2 holds all 19,542 of R1's descriptors with identical bytes, plus 843 swarm-fetched descriptors that R1 did not have. All 843 matched their info-hashes, and all belong to active torrents in the pinned catalog. The 843 are labeled raw because no rebuilt .torrent file for them lies in a folder that the labeling rule covers; they do have one, with an identical info dictionary, in a folder it does not cover, and so do R1's 181 raw descriptors. For R3 every label was checked again against the folders the rule covers, as they now stand; all 20,385 held. The byte figures above are the content the descriptors describe, as the catalog lists it, not bytes downloaded: the 843 descriptors themselves add 1,192,521,190 bytes to the pack.

| Check | When (UTC) |
|---|---|
| Separately written recount of R1 | 2026-12-19 23:42 (output written) |
| Restore drill of R1 | 2026-12-20 02:24 to 02:35 |
| Build and checks of R2 | 2026-12-20, from 02:53 |
| Build and checks of R3 | 2026-12-22, from 10:02 |

- **R1.** A separately written recount from R1's manifest and the catalog reproduced the counts, the byte totals, the source-type counts, the per-collection gaps and the layout of the pack as the manifest describes it. It did not have the pack itself, so it could not check the descriptor bytes. A check by the [checking system](../../notes/cross-checking.md), the second of the study's two AI systems, found that held plus missing reconcile exactly with the catalog, by count and by bytes. The restore drill below then checked every descriptor's bytes.
- **R2.** Every one of its 20,385 descriptors was hashed (SHA-1 and SHA-256) and parsed; each of R1's descriptors was compared byte for byte with its copy in R2; and three separately written counts agree in all 25 collections. Planted faults in a copy (one flipped byte, one changed collection) were each caught. R2's checksums were recorded only by the build that made it; unlike R1's, they had no separately kept record to be checked against before they were published here.
- **R3.** Every one of its 20,479 descriptors was hashed and parsed; each of R2's was compared byte for byte with its copy in R3; R3 is exactly R2 plus every other catalog descriptor in the listing of folders; and the counts agree in all 25 collections. The same two kinds of planted fault were caught. R3's checksums, too, were recorded only by the build that made it.

Descriptor sizes in R1 run from 138 bytes to 15,118,905 bytes (about 14.42 MiB), with a median of about 103 KB. Two are over 8 MiB; both are in the zlib collection.

The gaps are concentrated. Across r_collection, academia_edu and wikilib, 682 of 5,208 active torrents have a descriptor in R3 (13.1%; 626 in R2 and 333 in R1). Across all other collections, 19,787 of 20,178 do (98.1%; 97.9% in R2 and 95.1% in R1).

![Active torrents with a verified descriptor in each of the 25 collections in snapshot R3-20261222T1002Z, lowest share first: wikilib 18 of 371; r_collection 295 of 2,948; academia_edu 369 of 1,889; aa_magazines 116 of 185; nexusstc 52 of 77; aa_misc_data 9 of 11; upload 450 of 512; libgen_li_magazines 1,876 of 1,963; zlib 488 of 502; libgen_li_non_fic 1,020 of 1,048; duxiu 1,003 of 1,018; libgen_rs_fic 3,108 of 3,146; libgen_rs_non_fic 4,499 of 4,533; libgen_li_fic 1,389 of 1,399; libgen_li_comics 2,777 of 2,784; aa_derived_mirror_metadata 1 of 1; gbooks 1 of 1; hathitrust 291 of 291; ia 743 of 743; libgen_li_fiction_rus 2 of 2; libgen_li_standarts 999 of 999; magzdb 24 of 24; other_metadata 29 of 29; scihub 909 of 909; worldcat 1 of 1. Descriptors are torrent metadata only.](../../assets/case-1-coverage-by-collection.svg)

<details>
<summary>Gaps by collection</summary>

Collection names as the catalog gives them; TB are decimal.

| Collection | Active | Missing in R1 | Missing in R2 | Missing in R3 | TB missing in R3 |
|---|---|---|---|---|---|
| r_collection | 2,948 | 2,783 | 2,702 | 2,653 | 65.0 |
| academia_edu | 1,889 | 1,732 | 1,520 | 1,520 | 54.7 |
| wikilib | 371 | 360 | 360 | 353 | 104.5 |
| libgen_li_magazines | 1,963 | 170 | 104 | 87 | 2.9 |
| libgen_rs_non_fic | 4,533 | 146 | 34 | 34 | 1.0 |
| upload | 512 | 136 | 79 | 62 | 13.7 |
| libgen_li_non_fic | 1,048 | 120 | 29 | 28 | 0.1 |
| aa_magazines | 185 | 117 | 69 | 69 | 19.7 |
| libgen_rs_fic | 3,146 | 76 | 38 | 38 | 0.1 |
| libgen_li_fic | 1,399 | 70 | 10 | 10 | under 0.1 |
| zlib | 502 | 63 | 14 | 14 | 3.2 |
| nexusstc | 77 | 47 | 25 | 25 | 2.4 |
| duxiu | 1,018 | 15 | 15 | 15 | 4.2 |
| libgen_li_comics | 2,784 | 11 | 10 | 7 | 0.5 |
| aa_misc_data | 11 | 4 | 2 | 2 | 17.0 |
| scihub | 909 | 3 | 0 | 0 | 0 |
| ia | 743 | 1 | 0 | 0 | 0 |
| 8 more collections | 1,348 | 0 | 0 | 0 | 0 |
| All 25 | 25,386 | 5,854 | 5,011 | 4,917 | 289.1 |

</details>

## Restore drill

The question: if the machine that built R1 were lost, would a copy held elsewhere be enough? R1 was restored from a copy on a second machine, in a test environment with no network connection. The original machine was not contacted. When it ran is in the table under [descriptors on hand](#descriptors-on-hand).

| Check | Result |
|---|---|
| Manifest SHA-256 against a separately kept record | match (the full value) |
| Pack SHA-256 against a separately kept record | match (the record keeps only the first and last 8 hex digits; the manifest's full hash, with each descriptor's own hashes in it, covers the rest) |
| Each descriptor's SHA-1 equals its info-hash | 19,542 of 19,542 |
| Each descriptor's SHA-256 equals the value in the manifest | 19,542 of 19,542 |
| Each descriptor is exactly one bencoded dictionary, with nothing after it | 19,542 of 19,542 |
| Totals and per-collection gaps | The checking system's audit script, the recount above, the drill's own verifier and the snapshot's summary all agree: 0 differences in 25 collections |
| The test server, on loopback, serving every descriptor to the study's own client | 19,542 of 19,542 fetched and verified; no rejects, no errors |

**How long:** about 2.5 minutes of machine time from the copy to a checked snapshot ready to serve: copying by block cloning on the same storage (3 s), hashing (5 s), the audit script (12 s), rebuilding the server's index (0.2 s) and serving and verifying every descriptor (128 s). Parsing every descriptor in full (64.6 million file entries) adds 3 minutes. Moving the snapshot (6.8 GB) and the catalog between machines would add its own time, which was not measured.

**One gap found:** the test server's index pointed at file locations on the original machine, so it could not be used as it was. An index rebuilt from the snapshot's manifest took 0.2 s and worked unchanged.

**Not shown by the drill:** that the catalog itself is right or complete; survival of the second machine's loss as well (the restored copy and its source share one storage pool); restore times on other hardware; that stock BitTorrent clients accept what the server sends (tested separately, below, on R2).

## Torrents marked dead

ATor's dashboard marked torrents "dead" from one scrape of one tracker. The study rechecked them. The counts behind this section, round by round, are in [the swarm result files](../../results/README.md#reading-the-swarm-files).

| Figure | Value | Basis | When (UTC) |
|---|---|---|---|
| Torrents ATor marked dead (0 seeders on one tracker) | 4,481 | documented | ATor's scrape, 2026-12-19 10:05 |
| Of the 4,481, with a seeder on at least one of six trackers | 269 (about 18.3 TiB, by the catalog's sizes); the other 4,212 had none | measured | 2026-12-19 12:06 |
| Of the 4,481, with any peer on the DHT (a peer is not necessarily a seeder) | 4,461 | measured | first round, 2026-12-19 12:23 |
| Of the 4,481, with a tracker-reported seeder, first round against sixth round | 215, then 1,029 | measured | 2026-12-19 12:23 to 16:49 |
| Of the 4,481, with a tracker-reported seeder in some rounds only, in every round, in none | 2,211, 31 and 2,239 | measured | same |
| Of the 4,481, released after the library's July 2025 bulk release of .torrent files (so no descriptor was on hand), and of those, a file list obtained from a peer (metadata only) | 4,109; file lists for 1,568 | measured | reported 2026-12-19 19:42† |
| Of the 4,109, no file list from any peer in that fetch | 2,541; the fetch's log says 2,546, because 5 file lists it had saved were logged as failed when it was restarted | measured | same |
| A second fetch pass over the 2,546 logged as failed returned a file list for | 241 | measured | 2026-12-19 21:52† |

A tracker-reported seeder is a claim, not a verified copy. Six rounds of a piece-map probe then asked peers which pieces they hold, without requesting any content. It could only probe torrents whose file list it had: 1,940 torrents, 99.9 of the 246 TiB marked dead. File lists were still arriving during the first three rounds, which covered 661, 677 and 1,116 torrents; only rounds 4 to 6 covered all 1,940. So each torrent was probed in 3 to 6 rounds.

| Probe | When (UTC) |
|---|---|
| Six rounds of the piece-map probe: first batch finished, and last batch finished | 2026-12-19 13:33 to 16:31 |

| Best seen in the rounds a torrent was probed in | Torrents | Size | Share of probed bytes |
|---|---|---|---|
| A peer advertised a complete copy | 315 | 18.2 TiB | 18.2% |
| Partial, 10% or more | 129 | 3.2 TiB | 3.2% |
| Partial, under 10% | 135 | 7.4 TiB | 7.4% |
| Peers sent piece maps, all of them empty | 875 | 56.2 TiB | 56.2% |
| No piece map from any peer | 486 | 15.0 TiB | 15.0% |

Caveats:

- Seeders come and go. Of the 315, only 11 had a complete copy advertised in every round they were probed in, and fewer than 5 of those 11 were probed in all six rounds. The most found in one round was 116 of the 1,940, in round 4; round 1 found 48 of the 661 it probed.
- No torrent became complete by combining partial peers. Every complete one had a single peer advertising all of it at some point.
- A complete advertisement is not a verified copy. No content was transferred, so none of these bytes is verified.
- The probed set leans toward better-connected swarms, since a file list needed a peer. The 2,541 torrents with no file list are probably worse off. These figures are not extended to them.
- Figures from an earlier version of the probe, which disconnected peers holding complete copies, are left out.

## Stuck metadata torrents

Three of the library's own metadata torrents could not be completed. The study holds part of each (metadata only):

| Torrent | Pieces held | Pieces no peer was seen to hold | When (UTC) |
|---|---|---|---|
| upload_files, snapshot of 2026-08-27 | 85 of 163 (about 52%) | the last 3 | 2026-12-19 13:34† |
| upload_files, snapshot of 2026-08-06 | 69 of 89 (about 78%) | 1 | same |
| zlib3_files, snapshot of 2026-11-18 | 7 of 9 (about 78%) | the last 1 | same |
| All three, last observation | no change | | 2026-12-21 13:41 |

Peers advertising nearly complete copies of all three were seen, but the number of pieces held did not change in the following two days.

## Copies on IPFS

IPFS is a peer-to-peer network where a file or folder is requested by an identifier computed from its contents. Folders of books from Library Genesis and Z-Library, two sources whose collections case 1's catalog also lists, were published there. In its latest run, the study could fetch the listing of 388 of the 3,024 published folders it had identifiers for (12.8%). It requested no file in any folder.

For each folder, a run looks up which peers announce it, tries to ask each of them whether it has the folder, and fetches the listing's top block from one that says yes. Many could not be asked, because no connection could be made. The first run and the repeat, about 49 hours later, did this with the same client. In between, a separate run with a different client, which can also reach peers behind home routers, did not look up announcements again: it asked the peers that the first run had found. The counts are in [ipfs-folders.json](../../results/aggregates/ipfs-folders.json).

| Figure | Repeat (latest) | First run | Separate run, other client |
|---|---|---|---|
| When (UTC) | 2026-12-23 06:07 to 11:45 | 2026-12-21 05:07 to 10:55 | 2026-12-22 07:57 to 09:18 |
| Folder listings fetched, each matching its identifier | 388 (12.8%) | 242 (8.0%) | 249 (8.2%) |
| Of these, from Library Genesis (2,898 folders) | 387 | 241 | 248 |
| Of these, from Z-Library (126 folders) | 1 | 1 | 1 |
| Folders with an announcement found | 1,227 (40.6%) | 2,986 (98.7%) | not looked up |
| Folders announced by the same one peer | 703 | 2,985 | not looked up |
| That peer, asked whether it has them | could not be reached | could not be reached | "don't have" for all 2,985 |
| Peers found announcing any folder | 28 | 24 | not looked up |
| Peers that said they have at least one folder | 7 | 5 | 13 |

The repeat found announcements for fewer than half as many folders. Almost all of the missing ones were one peer's, which had answered "don't have" for all of its folders in the separate run; the counts do not show why they were gone. The number of listings that could be fetched rose. So a count of announced folders says little about how many can be fetched.

- **Two readings are not a trend.** The first run and the repeat both fetched 195 listings; 47 were fetched only in the first run and 193 only in the repeat. For each of the 47, the repeat's lookup no longer found the peer that had it, so that peer was not asked; the listing may still be there. A listing fetched only in the repeat may have been missed the first time.
- **One peer says it has most of them.** It said it has 301 of the 388 folders in the repeat, and 152 of the 242 in the first run. It is not the peer that announced almost everything.
- **Some announcements may have been missed.** Of the 1,764 folders with an announcement in the first run and none in the repeat, 1,061 had a lookup in the repeat that reached its time limit; the other 703 lookups (the same number as in the table by chance) finished and found none. In the repeat, lookups that reached the limit found an announcement about as often as those that finished (40.2% and 41.2%), so the limit probably explains only part of the fall. By default an announcement lasts 48 hours unless the peer renews it.
- **The Z-Library lookups are less comparable.** For those 126 folders the repeat ran more lookups at once, with a time limit of 45 s where the first run had 60 s. The Library Genesis settings were the same in both.
- **The separate run is not a point between the other two.** It used another client, and lookups that were 21 to 28 hours old.
- A listing names the files in a folder. Whether the files themselves can be fetched was not tested. The top block of a Library Genesis folder is its whole listing; the one Z-Library folder has a listing split over several blocks, and only the top one was fetched.
- A peer answers "don't have" when a folder is absent, and also when it is set to refuse the request. The two cannot be told apart.
- All three runs were made from one place.

## The test server and BitTorrent clients

The study's test server answers metadata requests (the BitTorrent extension for fetching a torrent's descriptor from peers, BEP 9) from a snapshot and nothing else: it advertises no pieces, never sends content, and does not support protocol encryption. All of these tests ran on one machine, in a test environment with no network connection, against a local test tracker where one was needed.

241 descriptors from R2, spread evenly by size rank from 138 bytes to 15,118,905 bytes, with the second largest added so that both descriptors over 8 MiB are in, were tested one at a time with each client. libtorrent was given the server's address directly; aria2 and Transmission found it through the local test tracker. Each client otherwise ran with its default settings apart from these and any change a row names: for libtorrent, listening on loopback with DHT, local discovery, UPnP and NAT-PMP off; for aria2, DHT, local discovery and peer exchange off, metadata-only mode, a 20 s stop timeout and a debug log; for Transmission, DHT, local discovery, peer exchange and port forwarding off. Every real-snapshot result in this section comes from one run. Times are for successful fetches.

| Run | When (UTC) |
|---|---|
| Client and server tests on snapshot R2 | 2026-12-20 12:45† to 14:57 |

| Client | Verified | Median | 95th percentile | Where the time goes |
|---|---|---|---|---|
| The study's own raw-socket client | 241 of 241 | 1.7 ms | 45 ms | connection through verification |
| libtorrent 2.1.3 | 241 of 241 | 6.00 s | 6.04 s | about 0.95 s before the first attempt; a uTP attempt that times out after 3.0 s (the server speaks TCP only); 1.0 s; an encrypted attempt the server drops; 1.0 s; then the plaintext fetch, about 50 ms |
| libtorrent 2.0.10 | 241 of 241 | 6.00 s | 6.05 s | the same sequence, to within milliseconds |
| aria2 1.37.0 | 239 of 241 | 2.07 s | 2.21 s | about 1 s from the tracker's answer to the first connection; an encrypted attempt the server drops; a plaintext retry about 1 s later (median 1.002 s). The 2 failures are the 2 descriptors over 8 MiB |
| Transmission 4.0.5, with uTP off, encryption set to "clear preferred", and the peer at a second test address on the same machine, outside 127.x.x.x | 241 of 241 | 6.55 s | 77.7 s | its handshake 0.5 s after connecting, its extension handshake 1.0 s later, then a request about every 0.4 s (median gap). The largest descriptor took 387.7 s in total |

<details>
<summary>libtorrent, one setting at a time</summary>

30 descriptors per setting, libtorrent 2.1.3. libtorrent 2.0.10, run on six of the settings tried, including the first four rows below, gave the same medians.

| Setting | Median total |
|---|---|
| defaults | 6.00 s |
| outgoing uTP off | 2.00 s |
| outgoing encryption disabled | 5.00 s |
| both | 1.00 s |
| peer from the local tracker instead of given directly | 4.00 s (no wait before the first attempt, and no encrypted attempt) |

Changing `tick_interval` (25 ms to 1,000 ms) or `connection_speed`, or turning the DHT on with no bootstrap nodes, made no material change in median time for a single torrent. With 50 torrents started together, the defaults took a median 6.99 s and uTP off with encryption disabled took 2.02 s. That the 0.95 s and 1.0 s waits come from a once-per-second timer is inferred.

</details>

**aria2.** Five settings of three options were tried. None removed the one-second plaintext retry while still fetching: the two that require encryption remove the retry by forbidding plaintext, so nothing is fetched from this server. On both real descriptors over 8 MiB (15,118,905 and 9,120,526 bytes), aria2 received the server's metadata size, logged it as 0†, and stopped without sending a request. The exact limit, 8,388,608 bytes accepted and one byte more refused, was measured on synthetic data (below).

**Transmission.** Transmission was tested as its command-line client, transmission-cli 4.0.5. With its peer at the loopback address, it never opened a connection: its source code treats any 127.x.x.x address as one it will not connect to (documented). The working configuration gave it a second test address on the same machine, with uTP off and encryption "clear preferred", and fetched 241 of 241. A control in the same setup with the loopback peer address fetched 0 of 3. The other settings tried (3 to 10 descriptors each) failed in different ways:

| uTP | Encryption | What happened |
|---|---|---|
| on (its default) | preferred (its default) | about 22† s of uTP attempts, then one encrypted TCP attempt, which the server drops; the peer is marked unreachable and no plaintext retry follows |
| on | clear preferred | about 22† s of uTP attempts, then the peer is marked unreachable; no TCP attempt |
| off | preferred | the encrypted attempt is dropped, the plaintext retry completes both handshakes, and no metadata request follows within 90† s |
| off | required | the encrypted attempt is dropped and the peer is marked unreachable (expected: the server has no encryption) |

Why the plaintext retry never asks for metadata is not known. Transmission's own log suggests that the server's first messages arrived together with its handshake and were not passed on, so Transmission never learned that the server offers metadata (inferred). In the working setup, 5† of the 241 fetches finished only on a second connection, about 306† s after the start. What the first connections delivered is not resolved: the run's notes report no delivery on them, but the timing summary records only 191 requests for the largest descriptor, which has 923 blocks. The cause was not found.

### The test server itself

It stayed up through every malformed input tried. After being killed mid-transfer and restarted, it was listening again in about 0.10 s; the interrupted fetch had to start over. Two weaknesses were found. First, while 2,100 connections that never sent anything were held open, a normal fetch timed out after 30 s, because each connection counts toward the 2,000-connection limit before the server reads the handshake; with the server's 120 s idle timeout, such a lockout could last up to about 120 s (inferred from the setting). Second, a metadata request that arrives before the peer's extension handshake is dropped without a reply; none of the three clients sends one that early.

<details>
<summary>Memory and CPU</summary>

| Descriptors indexed | Memory, idle after loading | Memory peak while serving all of them | CPU time to serve all of them | Wall time | Verified by the client |
|---|---|---|---|---|---|
| 1,000 | 18.7 MiB | 19.0 MiB | 2.4 s | 10.5 s | 1,000 of 1,000 |
| 5,000 | 20.8 MiB | 21.1 MiB | 12.7 s | 62.7 s | 5,000 of 5,000 |
| 10,000 | 23.6 MiB | 23.7 MiB | 25.2 s | 112.0 s | 10,000 of 10,000 |
| 20,385 (all of R2, 7.95 GB) | 29.7 MiB | 29.8 MiB | 48.8 s | 172.6 s | 20,385 of 20,385 |

The largest memory increase seen while serving was 0.36 MiB. The study infers that the index and interpreter account for most of the server's memory use and that memory use stays flat because the server reads each 16 KiB block from the pack on request.

</details>

<details>
<summary>Synthetic client checks</summary>

On loopback, with a libtorrent source holding no pieces. The checking system ran these checks first. Two reruns in the [main system](../../notes/cross-checking.md)'s test environment, with no network connection, gave the same outcomes on libtorrent 2.0.10 and 2.1.3. The reruns are in [results/](../../results/README.md).

| Check | Result (synthetic) |
|---|---|
| aria2 1.37.0, info dictionary of exactly 8 MiB (8,388,608 bytes) | verified, 512 blocks requested |
| aria2 1.37.0, info dictionary of 8,388,609 bytes | refused, 0 requests sent |
| libtorrent, info dictionary of 15,120,000 bytes | verified |
| A v2 test torrent with one bit flipped in its piece layer | info-hash unchanged; full validation fails |
| Content bytes moved, in any case | none (the source's payload counters read 0 in every row) |

Median time to verified metadata from a source that accepts only plaintext TCP, by requester setting. Each figure is the median, rounded, of the four three-trial medians in the result file (two runs, two libtorrent versions):

| Requester | Plaintext only | Encryption allowed |
|---|---|---|
| TCP only | 0.41 s | 1.41 s |
| uTP allowed | 4.41 s | 5.41 s |

These match the real-snapshot pattern above: the extra seconds are fallbacks after attempts the source does not accept.

</details>

## Modeled: a cache of recently seen peers

The checking system's offline simulation, on synthetic swarms only. Each row is the change in the rate of successful retrievals, in percentage points, against fresh peer discovery alone, over 4,800† trials (100† swarms, 48† rounds). No output file of the simulation was found, so none of its results can be traced to one.

| Simulated conditions | Always try the 60-minute cache | Conditional cache |
|---|---|---|
| Rotating peers, random fresh contacts | +13.46† | +13.46† |
| Rotating peers, strong fresh contacts | -1.06† | 0.00† |
| Rapid turnover, random fresh contacts | -0.48† | -0.50† |
| Rapid turnover, strong fresh contacts | -5.58† | 0.00† |

The conditional arm uses the cache only when fewer than 12 of the previous 24 fresh candidates connected. That threshold is a hypothesis to test on real rounds.

## Progress through the procedure

Each item in the chart is a step of [the procedure](../../notes/procedure.md) or a check from [cross-checking](../../notes/cross-checking.md), and the square beside it shows its state as these pages report it. The items differ in size, so their count is not a share of the work.

![Case 1's progress through the procedure: 22 items in 6 steps, 14 done, 1 partly done and 7 not done yet. Step 1. Done: Pin the catalog for the BitTorrent descriptor layer. Step 2. Partly done: Gather a verified descriptor for each active torrent. Done: Run six rounds of piece-map probes on marked-dead torrents with file lists. Not done yet: Find original .torrent files for the collections with gaps. Done: Probe the folders published on IPFS, twice. Step 3. Done: Freeze snapshots R1, R2 and R3. Step 4. Done: Restore R1 from a copy on a second machine, with no network. Not done yet: Restore onto separate hardware over a real transfer, with times. Step 5. Done: Test libtorrent, aria2 and Transmission against R2, in a closed test. Done: Simulate a cache of recently seen peers. Not done yet: Test that cache on real rounds. Not done yet: Find why Transmission's plaintext retry never asks for metadata. Step 6. Done: R1's counts and gaps, by the audit script, the recount and the drill verifier. Done: R1's held and missing torrents against the catalog. Done: The four check scripts, on synthetic data. Done: The aria2 8 MiB limit and the fallback timing. Done: Whether the piece-map probe could see peers with complete copies. Done: Two indexes of hash prefixes compared, differences not resolved. Not done yet: The checking system's own check of the restore drill's audit output. Not done yet: An audit of R2 with the checking system's audit script. Done: R2's source labels, against the folders the labeling rule covers. Not done yet: The client tests on the real snapshot, repeated independently.](../../assets/case-1-procedure-steps.svg)

## Open questions

- An audit of R2 with the checking system's audit script, which needs seven of its built-in expected values updated first.
- Restoring a snapshot onto separate hardware over a real transfer, with times.
- How many IPFS listings can be fetched in later runs, and whether the files in those folders can be fetched too.
- Finding original .torrent files for the collections with gaps, counted separately from rebuilt ones.
- Whether a cache of past peers improves discovery on real rounds.
- Why Transmission's plaintext retry never asks for metadata, and why 5† of 241 fetches needed a second connection.
