# Case 1: background

What happened to the case 1 library, how large it said it was, and where its source code is kept. Everything here comes from public sources, not from the study's own [measurements](measurements.md), and each source was read again on 2026-12-24. All times are UTC. Copies of the site's pages, and what others have done since, are in [related efforts](related-efforts.md).

## The library

The site was a search engine and catalog for shadow libraries. It opened in November 2022, days after U.S. law enforcement seized several Z-Library domains, and it brought together records from Z-Library, Sci-Hub, Library Genesis and other sources. It also released its datasets in bulk, along with torrent files ([Wikipedia, revision of 2026-12-19](https://en.wikipedia.org/w/index.php?title=Anna%27s_Archive&oldid=1392417149)).

It changed domains several times and used others besides, such as `annas-archive.se`. Its shutdown notice gives the main chain, with an archived page to support each step: `pilimi.org` (the project it grew out of), `annas-archive.org`, `annas-archive.li`, `annas-archive.gl`, and then `annas-archive.pk` and `annas-archive.gd` ([notice, first capture](https://web.archive.org/web/20261216185827/https://annas-archive.gl/)).

## Shutdown

| When (UTC) | What | Source |
|---|---|---|
| 2026-12-15 22:59 | Last Wayback Machine capture of the normal front page at `annas-archive.gl` | [capture](https://web.archive.org/web/20261215225936/https://annas-archive.gl/), [capture list](https://web.archive.org/cdx/search/cdx?url=annas-archive.gl/&from=20261214&to=20261225) |
| 2026-12-16 06:23 | The same address returns an HTTP 502 error | same list |
| 2026-12-16 18:58 | First capture of the shutdown notice there. A link to it was posted to Hacker News in the same minute | [notice](https://web.archive.org/web/20261216185827/https://annas-archive.gl/), [Hacker News](https://news.ycombinator.com/item?id=50924202) |
| 2026-12-16 19:18 and 19:29 | First captures of the notice at `annas-archive.pk` and `annas-archive.gd` | capture lists for [.pk](https://web.archive.org/cdx/search/cdx?url=annas-archive.pk/&from=20261214&to=20261225) and [.gd](https://web.archive.org/cdx/search/cdx?url=annas-archive.gd/&from=20261214&to=20261225) |
| 2026-12-18 12:07 | The notice at `annas-archive.gl` still links the source code as a zip file | [capture](https://web.archive.org/web/20261218120723/https://annas-archive.gl/) |
| 2026-12-18 20:06 | At the other two domains a magnet link stands in its place; the rest of the text is unchanged. By 22:49 `annas-archive.gl` shows the same text | captures of [.pk](https://web.archive.org/web/20261218200618/https://annas-archive.pk/) and [.gd](https://web.archive.org/web/20261218200651/https://annas-archive.gd/); the .gl capture list above |

The [notice](https://web.archive.org/web/20261216185827/https://annas-archive.gl/) is the operators' own account, and the study has not confirmed any of it:

- **Cause.** "Due to what appears to be an enforcement action, we are locked out of our servers." It does not say who acted. It adds that "without our servers or access to the data, we are unable to continue operations."
- **The data.** "Our data has for the most part been backed up by volunteers and a small number of companies." It names none of them.
- **Money.** Most donations are locked away too, and none can be refunded. The small savings left will go toward long-term preservation.
- **The name.** Anyone who hosts the code or data is asked not to use the library's name.
- **Later messages.** The notice gives a PGP public key for checking official messages, and calls anyone who claims to be the library without a message signed by that key a fraudster. The notice itself carries no signature.

## Size, as the library stated it

These are the site's own figures, from its torrents page as captured on 2026-12-15 01:09 ([capture list](https://web.archive.org/cdx/search/cdx?url=annas-archive.gl/torrents&from=20261201)). The study's own total is the one in [the catalog](catalog/README.md#totals), which counts different things.

| The site's figure | Value |
|---|---|
| Items | 72,049,838 books and 239,545,477 papers |
| Data by source | direct uploads 374 TB, DuXiu 314 TB, Internet Archive 304 TB, Libgen.li 214 TB, Z-Library 100 TB, Sci-Hub 94 TB, Libgen.rs 88 TB, HathiTrust 9 TB |
| Data by number of seeders | fewer than 4: 553.0 TB; 4 to 10: 492.3 TB; more than 10: 63.2 TB |
| How widely copied | 50% of a 1.1 PB total in at least 4 places, and 6% in more than 10 |
| Database exports for running a mirror (`aa_derived_mirror_metadata`) | 28.9 TB in 28 torrents, last updated 2026-02-08. The page puts 22.9 TB under fewer than 4 seeders. The four newest torrents are marked as embargoed: the newest had 19 seeders, the other three 1 or none |

The seeder counts came from one public tracker, opentrackr.org. A seeder is a peer that says it has all of a torrent, so these are not verified copies. The page's totals leave out torrents under embargo, which the site seeded very slowly for up to a year after release, and count torrents released by other projects; the three bands add up to the 1.1 PB. The figures by source are a separate set with a larger sum, and the page does not explain the difference. The page says the database exports are not counted in its seeding figures.

The README of [ATor](https://github.com/Project-ELYX/ATor), a public dashboard of the torrents' seeder counts, says the site's servers "were the primary seeder for most of the swarm". If so, seeder counts from before the shutdown may overstate what was left after it.

## Source code

The notice linked a zip file, `annas-archive-repo-2026-12-16.zip`, as the last full git tree of the site's code. Copies outlived the site:

| Copy | What it holds |
|---|---|
| Internet Archive, [first item](https://archive.org/details/annas-archive-repo-2026-12-16) and [second item](https://archive.org/details/annas-archive-repo-2026-12-16_202612) | The zip, 1,078,660,931 bytes, public since 2026-12-16 21:21 and 2026-12-17 10:29. Both items list the same SHA-1, `8f8bf927030cb0d75a06a8c768379de22902f502` |
| Software Heritage, [the zip's contents](https://archive.softwareheritage.org/swh:1:rev:cf008714853ae4825004fb525271fa744a87b847) | The code and its git history, unpacked, archived on 2026-12-17. The last commit is dated 2026-12-15 |
| Software Heritage, [the site's own GitLab](https://archive.softwareheritage.org/browse/origin/directory/?origin_url=https://software.annas-archive.gl/AnnaArchivist/annas-archive) | The project as last archived on 2026-08-13, about four months before the shutdown |

A SHA-256 for the zip was posted in [ArchiveTeam's public channel log](https://irclogs.archivete.am/archiveteam-ot/2026-12-16#l6fb7627f) at 2026-12-16 21:22: `51774d4690a9db457196624faccb4ec067d9f473e5c27e16e944fa906ab2886e`. The study has not downloaded either item to check it. The code's [license file](https://archive.softwareheritage.org/swh:1:cnt:1625c1793607996fcfc46420e8aa2f3d2b7efd1e;anchor=swh:1:rev:cf008714853ae4825004fb525271fa744a87b847;path=/LICENSE) is CC0 1.0 Universal.
