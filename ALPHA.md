# Anabasis 3.0 alpha

This branch (`v3-alpha`) is where Anabasis 3.0 is being built: the same browser app, made excellent for writing
and research, plus everything planned for 2.13. It is for testing only. Version 2.12 on the website is still the
one to use for real work.

**Use copies.** Open copies of your projects in the alpha, never your only copy. The file format may still change
before 3.0 is released.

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

**Publishing a test build:** set `APP_VERSION` in `src/app.js` to the next test version (`3.0.0-alpha.2`), add a
`## [3.0.0-alpha.2]` section to `CHANGELOG.md`, merge into `v3-alpha`, then push the tag `v3.0.0-alpha.2` on that
commit. The Release workflow runs the full suite and publishes a **pre-release**, never marked latest. The 2.12
download, the GitHub Pages copy and zerohistory.net/anabasis/app/ stay as they are, and zerohistory.net rebuilds so
alpha.zerohistory.net picks up the new build.

**Between test builds:** every push builds the app. On GitHub, open **Actions → CI**, choose the most recent run with a green check, and
download **anabasis-…** from the **Artifacts** list at the bottom. Unzip it and double-click `anabasis.html`.

To build it yourself: `python build.py`, then open `dist/anabasis.html`.

## What's in it so far

- **The new project file.** Save makes an `.anabasis` package: a zip holding the project as a SQLite database, a
  manifest with a checksum, and a plain Markdown copy of every document, so your writing can be read without
  Anabasis. Pictures are stored as pictures rather than text, so projects with images get smaller. A locked
  project's package holds only the encrypted project: no title, no Markdown copy. 2.x `.json` projects still open,
  and save back as `.json` until you choose Save As.
- **The storage probe.** `python tools/probe/probe.py` builds `dist/probe.html`, which checks what a browser allows
  for keeping a database in its private storage. The Storage probe workflow runs it in Chromium, Firefox and WebKit
  on every change; open it yourself in real Safari and on an iPad.
- **Merging copies (prototype).** Each package now carries a merge record for every document. If you edit the
  same project on two devices, or send a copy to a co-author, open the command palette and choose *Merge another
  copy of this project*. Edits to different paragraphs, and to different sentences of one paragraph, simply combine.
  If you both rewrote the same sentence, both versions are kept one after the other with a dashed outline, yours
  first, so you choose. A paragraph one of you deleted and the other edited comes back, outlined. New notes and
  sources from either copy come in, and a safety copy of each document is kept before anything changes.

## What's next on this branch

The stress tests (merging included), then the work folded in from 2.13. The plan lives in the design document, *Anabasis 3.0: User Guide and Design*.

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
