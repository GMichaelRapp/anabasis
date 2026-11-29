# Anabasis 3.0 alpha

This branch (`v3-alpha`) is where Anabasis 3.0 is being built: a desktop app for Mac, Windows and Linux, a new
project format, and everything planned for 2.13. It is for testing only. Version 2.12 on the website is still the
one to use for real work.

**Use copies.** Open copies of your projects in the alpha, never your only copy. The file format will change
before 3.0 is released.

## Getting a build

Every push to this branch builds the desktop app. On GitHub, open **Actions → Desktop alpha**, choose the most
recent run with a green check, and download the artifact for your system from the **Artifacts** list at the bottom:

| System | Artifact | Inside |
| --- | --- | --- |
| Mac (Apple Silicon and Intel) | anabasis-3.0-alpha-Mac | a .dmg disk image |
| Windows | anabasis-3.0-alpha-Windows | a setup .exe |
| Linux | anabasis-3.0-alpha-Linux | an .AppImage and a .deb |

The alpha isn't signed yet, so your computer will warn you the first time:

- **Mac:** open the .dmg and drag Anabasis to Applications. Open it once; when macOS says it can't check the
  developer, go to **System Settings → Privacy & Security**, scroll down, and choose **Open Anyway**. If macOS
  instead says the app is damaged, run this once in Terminal, then open it again:
  `xattr -dr com.apple.quarantine /Applications/Anabasis.app`
- **Windows:** when SmartScreen says it protected your PC, choose **More info → Run anyway**.

Signed builds come later in 3.0, and these steps go away then.

## What's in it so far

- **The desktop app:** Anabasis in its own window, with your system's Open and Save dialogs, autosave straight to
  the file, a recent-files list that survives restarts, and exports that ask where to save.
- **Double-click to open:** .anabasis files open in Anabasis from the Finder or Explorer.
- **The new project file:** Save now makes an `.anabasis` package: a zip holding the project as a SQLite database,
  a manifest with a checksum, and a plain Markdown copy of every document, so your writing can be read without
  Anabasis. Pictures are stored as pictures rather than text, so projects with images get smaller. A locked project's
  package holds only the encrypted project: no title, no Markdown copy. 2.x `.json` projects still open, and save
  back as `.json` until you choose Save As.
- **The storage probe:** `dist/probe.html` (build it with `python tools/probe/probe.py`) checks what your browser
  allows. Open it by double-clicking it, and from a web address, in Safari, Chrome and Firefox, then reload it.

## What's coming next on this branch

The CRDT prototype (text that merges itself across devices and co-authors), then the work folded in from 2.13.
The plan lives in the design document, *Anabasis 3.0: User Guide and Design*.

## Building it yourself

You need Python 3.12, Node 22 and Rust (rustup.rs). On a Mac, also the Xcode command-line tools
(`xcode-select --install`).

```sh
python build.py --desktop        # the app page, with the desktop bridge, into desktop/dist/
cd desktop
npm ci
npx tauri dev                    # runs the app from source
npx tauri build                  # builds the installer for this computer
cargo test                       # the Rust side's own tests
```

`python tests/run_tests.py t63` checks the page's half of the bridge in a browser.

## How the desktop app is put together

- `src/desktop.js` is the page's half. The app already knows the browser's way of working with files (file
  handles), so this answers those same calls with the desktop app's own dialogs. It is only in the desktop build.
- `desktop/src/lib.rs` is the Rust half: six small commands (open dialog, save dialog, read, write, check, and
  files opened from the system). The page never sees a path. Each file you pick gets a random token, and a token
  the app didn't hand out is refused, so a script that slipped into the page still couldn't reach other files.
- `desktop/capabilities/default.json` lists the only things the page may ask for.
- Saves are written to a temporary file next to the project and then swapped into place in one step, so a crash
  or a sync service never sees a half-written file.

## How the project package is put together

- `src/app.js`, section "Project packages": `projectPackage()` builds one, `packageToText()` opens one, and
  `projectToSqlite()` / `sqliteToProject()` move the project in and out of the database.
- Opening a package treats it as hostile: only three file names are read from the zip, sizes are capped before
  anything is unpacked, the checksum must match, and the database may hold only the tables Anabasis makes (no
  triggers, no views) before a single row is read. Then the usual project checks run, as for any file.
- `tests/projfile.py` reads a package with nothing but Python's own zip and SQLite modules: proof the format stays
  open. `tests/t64.py` is the package's own test suite.

## Reporting problems

Open an issue on GitHub with "3.0 alpha" in the title: what you did, what happened, your system, and the build
(the run number from Actions).
