# Cross-checking

The work is done by one person using two different AI systems. The main system produces the snapshot measurements and other results. The checking system, a separate system, checks parts of that work, writes check scripts, and produces some results of its own, including the offline simulations. Other results are checked by code written separately from the code that produced the result, or by a separate session of the main system. Not every result has been checked independently yet: the checks of snapshots R2 and R3 share no code with their builders but were run by the sessions that built them, the client tests on the real snapshot have not been repeated by the checking system or in a separate session, and all three runs of the IPFS probe reported here, and the comparison between them, were made by the main system alone.

## Case 1: checks done

| What was checked | Checked by | Outcome |
|---|---|---|
| Snapshot R1's counts, totals and per-collection gaps | An audit script written by the checking system (run in the restore drill), a separately written recount, and the restore drill's own verifier | all three agree in every total and in all 25 collections |
| R1's held and missing torrents against the catalog | The checking system | held plus missing reconcile exactly, by count and by bytes |
| The four check scripts, on synthetic data | The checking system wrote them; each was matched against its stated SHA-256 and run twice with no network connection | every check behaved as documented, and every deliberately broken input was caught ([result files](../results/README.md)) |
| The aria2 8 MiB limit and the fallback timing | found by the checking system on loopback; rerun with the same scripts; then tested on the real snapshot | reproduced on loopback each time; on the real snapshot, consistent (the exact 8 MiB edge was measured on synthetic data only) ([measurements](../cases/case-1/measurements.md#the-test-server-and-bittorrent-clients)) |
| Whether the piece-map probe could see peers with complete copies | The checking system asked | it could not: the probe was disconnecting them. It was fixed and its earlier figures were withdrawn |
| Two indexes of hash prefixes for the files listed in the library's own metadata records, one built by the checking system and one by the main system | compared with each other | 3,817,070 records in both, which is 99.975% of the checking system's and 99.976% of the main system's (about 3.818 million each), across the 54 torrents both covered; the remaining differences are not resolved |

## Case 1: checks waiting

- The checking system's own check of the restore drill's audit output.
- An audit of R2 with the checking system's audit script, once its built-in expected values are updated.
- The checking system's comparison of fresh and cache-assisted peer discovery on real rounds, from a frozen snapshot.

## Conventions

- A check of a snapshot uses the same snapshot and the same pinned catalog as the result it checks, and names both. A changed catalog gets a new snapshot, so two runs are only compared on the same denominator.
- When a tool and an independent client disagree, the smallest example that reproduces the disagreement is kept.
- Measured, documented, inferred, modeled and synthetic figures are reported separately. Anything not observed stays unknown rather than being counted as zero.
- Checks run on counts, checksums and synthetic examples. Nothing that identifies a peer passes between the two systems.
