# Test builds of Anabasis

Anabasis 3.0 was built on the `v3-alpha` branch and tested in public as pre-releases (3.0.0-alpha.1 and alpha.2) at
alpha.zerohistory.net before its release on 30 November 2026. This page records how that worked, how the 3.0
project file and merging are put together, and how to publish a test build of a later version the same way.

**Testers of a test build: use copies.** Open copies of your projects in a test build, never your only copy.

## The shape of 3.0

One app, two ways in, both offline:

- **Installed from zerohistory.net:** Chrome, Edge and other Chromium browsers install it as an app with its own
  window; Safari adds it to the Dock (Mac) or Home Screen (iPad, iPhone). It updates itself.
- **Downloaded as one HTML file:** double-click it and it runs, no install, no internet. Keep it on a USB stick.

Any Chromium browser (Chrome, Edge, Brave, Vivaldi, Arc, Opera) gets everything, including saving straight to your
files. Firefox and Safari are tested too; there, saving downloads the project file, as in 2.12.

## Getting an alpha build

**Testers:** open **alpha.zerohistory.net**, and install it from there if you like, or download `anabasis.html` from
the newest pre-release on the [Releases page](https://github.com/gmichaelrapp/anabasis/releases). The alpha lives
at its own address, so it can't see or change projects in Anabasis 2.12. The **Alpha** button at the top says what to
try and opens **Report a problem**.

**Publishing a test build:** set `APP_VERSION` in `src/app.js` to the next test version (`3.0.0-alpha.3`), add a
`## [3.0.0-alpha.3]` section to `CHANGELOG.md` and its lines to What’s new, merge into `v3-alpha`, then push the tag `v3.0.0-alpha.3` on that
commit. The Release workflow runs the full suite and publishes a **pre-release**, never marked latest. The 2.12
download, the GitHub Pages copy and the hosted 2.12 app stay as they are, and zerohistory.net rebuilds so
alpha.zerohistory.net picks up the new build.

**Between test builds:** every push builds the app. On GitHub, open **Actions → CI**, choose the most recent run with a green check, and
download **anabasis-…** from the **Artifacts** list at the bottom. Unzip it and double-click `anabasis.html`.

To build it yourself: `python build.py`, then open `dist/anabasis.html`.

## What's in it so far

Everything in the `3.0.0-alpha` sections of [CHANGELOG.md](CHANGELOG.md), newest first. In short: the `.anabasis`
project file; merging copies, by hand or through a sync folder, locked projects included; automatic backups and a
backup folder; a stronger lock with a recovery key and passkeys; the manuscript map and Projects; updates you
control, earlier versions kept, and checking a copy against the releases; script tools; and the work folded in
from 2.13. The wiki's [Projects and saving](docs/wiki/Projects-and-Saving.md) page explains the file, sync folders
and merging for users.

The storage probe (`python tools/probe/probe.py`, which builds `dist/probe.html`) checks what a browser allows for
keeping a database in its private storage. The Storage probe workflow runs it in Chromium, Firefox and WebKit on
every change; open it yourself in real Safari and on an iPad.

## Before a release

The stress tests in `tests/stress/` (Part 6 of the 3.0 design) run in Chromium, Firefox and WebKit before every
release to `main`, weekly, and when they change. See `tests/stress/README.md`.

## How the project package is put together

- `src/app.js`, section "Project packages": `projectPackage()` builds one, `packageToText()` opens one, and
  `projectToSqlite()` / `sqliteToProject()` move the project in and out of the database.
- Opening a package treats it as hostile: only three file names are read from the zip, sizes are capped before
  anything is unpacked, the checksum must match, and the database may hold only the tables Anabasis makes (no
  triggers, no views) before a single row is read. Then the usual project checks run, as for any file.
- `tests/projfile.py` reads a package with nothing but Python's own zip and SQLite modules: proof the format stays
  open. `tests/t64.py` is the package's own test suite.

## How merging works

- `src/app.js`, section "CRDT": each document gets a Yjs record (`crNewDoc`). At each save, `crSync()` compares the
  document with what the record last held and records only the difference, down to the letter. Formatting rides
  on each letter as the stack of tags around it, and footnotes, citations and pictures ride as single pieces.
- `crMergeDoc()` combines two records, then reads from the records themselves which paragraphs each copy changed
  (`crSide`) and, for a paragraph both changed, which sentences (`crSentencesTouched`). Different sentences merge;
  the same sentence is kept twice.
- Records start with a random origin, so two projects that were never one are told apart and refused.
- `tests/t65.py` covers fidelity, every merge case, a merge through real packages in two browser profiles, and the
  timings for a 300,000-word book.

## Reporting problems

Open an issue on GitHub with "3.0 alpha" in the title: what you did, what happened, your browser and device, and
the build (the run number from Actions).
