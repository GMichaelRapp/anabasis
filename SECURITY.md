# Security policy

Anabasis runs entirely in your browser and has no server, so most security problems are about the page itself. Examples:

- a project file, pasted text, imported document, ePub or clipped page that can run code;
- a weakness in how locked projects are encrypted or unlocked;
- a way to get Anabasis to contact an address you didn’t ask it to;
- leaking a GitHub token, or anything else from your work, to someone you didn’t send it to.

## Supported versions

Only the latest release gets security fixes.

## Reporting a vulnerability

Please **don’t open a public issue**. Report it privately through [GitHub’s private vulnerability reporting](https://github.com/gmichaelrapp/anabasis/security/advisories/new). Include:

- the version and browser;
- steps or a file that shows the problem;
- what an attacker could do with it.

You’ll get an acknowledgement within a week. Once the problem is confirmed, a fix will be released as soon as practical, and you’ll be credited in the release notes unless you’d rather not be.

## Checking a download

Every release is built and published by the [Release workflow](.github/workflows/release.yml) from a tagged commit, and nothing else. Ways to check that the `anabasis.html` you have is that file, unaltered:

- **In your browser.** [Check your copy](https://anabasis.zerohistory.net/check/) works out the file’s fingerprint on your computer and finds it in the list of every release. The page makes no connections (its policy forbids them), so the file never leaves your computer. The same list, with every fingerprint, is the [release ledger](https://anabasis.zerohistory.net/releases/). In Anabasis itself, Help → About this copy → **Check a file** does the same against GitHub’s list.
- **The checksum.** Compare `sha256sum anabasis.html` (macOS: `shasum -a 256 anabasis.html`; Windows: `certutil -hashfile anabasis.html SHA256`) with `SHA256SUMS.txt` on the release page.
- **The build provenance** (2.10.2 and later). Each release carries a signed attestation of where, from which commit and by which workflow the file was built. With the [GitHub CLI](https://cli.github.com/):

  ```
  gh attestation verify anabasis.html -R gmichaelrapp/anabasis
  ```

  It succeeds only for a file this repository’s workflow built.

## Threat model

**What’s worth protecting.** Your writing, notes and sources; the PDFs, photos and transcripts kept with them; a locked project’s password and key; a GitHub token; and the integrity of what you send out (a review copy, a Quartermaster report, an exported page).

**Who might try.** Someone who sends you a file or a link (a project, a returned copy, a review, a Word file, an ePub, a library export, a clip link); a web page you clip; a citation service that returns something it shouldn’t, or someone in the network path; someone who gets your project file, your backup folder or your computer while Anabasis is closed. Out of scope: someone using your computer while a project is open and unlocked, and software already running on it (see below).

**Where outside data comes in, and what stands in its way.**

| Way in | Examples | Checked by |
|---|---|---|
| A file you open | `.anabasis` and `.json` projects, returned copies, merged copies, review files | schema allowlist and SQLite’s defensive mode for packages; `normalize` and `hardenProject` for every field; DOMPurify for every document |
| A file you import | BibTeX, RIS, CSL JSON, Zotero, your library export, Markdown notes, SRT and VTT transcripts, Word, ePub, SVG and other pictures, settings | each importer’s own parser, run in an inert document for HTML; `cslTidy` for citation data; DOMPurify for anything shown |
| A link | `#clip=` from the web clipper | the address and every field checked; a clip without this browser’s own clipper key is shown and added only if you agree, and nothing is looked up before then |
| A service’s answer | DOI, Crossref, DataCite, Open Library, Wikipedia, the Wayback Machine, GitHub | only the hosts in the page’s policy; answers tidied like a file (`cslTidy`); addresses rebuilt by the URL parser; a notice’s DOI must look like a DOI |
| Another window of Anabasis | pop-out panes, a second tab | messages accepted only from Anabasis’s own windows, by type |

**How the layers fit.** Cleaning on the way in, cleaning on the way to the screen (Trusted Types), and the page’s content security policy, as below. A fault in one layer is caught by the next. `tests/t95.py` feeds hostile files through every importer and hostile answers through every service, and fails if anything runs, loads, reaches a sink uncleaned, pollutes a prototype, crashes or hangs. It also fails if the sanitizer ever has to strip a script or a handler at a sink, because that means an earlier layer missed it.

**What goes out.** Every saved web page carries its own strict policy. CSV exports put an apostrophe before a cell that a spreadsheet would run as a formula. A locked project asks once a session before anything leaves it unsealed: a Word file, a PDF, a web page, a copy for someone, or its sources going into your library.

## What Anabasis defends against

**Someone sends you a file.** A project, a collaborator’s returned copy, a review, a Word document, an ePub, a PDF or a web page you clip can all be crafted to attack the app. The defenses, in layers, so that a mistake in one is caught by the next:

1. **Cleaning on the way in.** Everything from a file passes through DOMPurify when it is opened; pasted HTML goes through a stricter allowlist of its own. Ids, references, colors and kinds in a project file are reduced to plain characters before they reach the page, and board positions must be numbers. ePubs are read without their scripts, styles or forms.
2. **Cleaning on the way to the screen.** In Chrome and Edge, Trusted Types make the browser refuse any HTML written into the page that hasn’t passed through the app’s policy. The policy cleans with DOMPurify anything that could carry script (an event handler, a `javascript:` address however it’s spelled or spaced, a script, frame, object, form, `<base>` or `<meta>`, or a character reference that could hide one); the interface’s own markup, with every value escaped, passes as it is. A string can’t become script at all: the policy refuses every attempt.
3. **A strict content security policy.** The page may run only its own scripts, each pinned by its SHA-256 hash when Anabasis is built, plus scripts the app itself makes from those (in blob: addresses). Inline event handlers, `javascript:` links, `eval`, plug-ins, `<base>` and form submission are all refused, and the page can connect only to the citation services and GitHub listed in [docs/privacy.md](docs/privacy.md). So even text that slipped past both cleanings could neither run nor send anything anywhere.
4. **Tested.** The test suites open crafted projects with script payloads in every field (`tests/t57.py`, `tests/t58.py`), feed hostile files to every importer and hostile answers to every lookup (`tests/t95.py`), visit every part of the interface and every saved web page, and fail if anything runs or anything is fetched. GitHub’s CodeQL scans every change.

**A Quartermaster ledger or report from someone else.** A ledger in a project file is checked entry by entry when the file opens: known kinds of entry only, numbers as numbers, dates as dates, ids in a safe set of characters, and caps on size; anything malformed is dropped, and a ledger too large to read is set aside while the rest of the project opens. A report is never opened by Anabasis. It holds the ledger as escaped data, draws everything with `textContent`, and runs only its own script, pinned by hash in its own content security policy, so an edited report's script doesn't run. The Quartermaster's own limits are stated in every report: its hash chain shows a ledger hasn't been edited, not that it's genuine.

**A locked project's working copy.** An unlocked project's working copy in this browser keeps each chapter's words and each picture under keys of their own, written when they change. When the project is locked, those plain pieces are removed and the working copy is one sealed record again. Backups name their pictures and keep each once; a locked project's are sealed like the backups.

**Packages from someone else (package 2).** A package's pictures are files of their own; each must be listed in the manifest with a matching SHA-256, or it's left out and the person is told. Only `manifest.json`, `project.sqlite` or `project.sealed.json`, `readable/` copies and `pictures/` are read, with sizes capped before unpacking (an entry that unpacks to more than it declares is stopped). A readable copy is reused on the next save only if this version wrote it and it still matches its chapter's opening and closing words.

**Locked copies merging.** A locked `.anabasis` package seals the project database, merge record included, with the project's own key, so another device's save of the same locked project merges in without asking for the password (both copies hold the key; nothing is decrypted that this browser couldn't already read). The decrypted database goes through the same checks as an unlocked package: a schema allowlist, SQLite's defensive mode and an integrity check. A copy locked again with a new key isn't merged automatically; merging it by hand asks for its password. If the copy being merged changed its ways in more recently (its `keysAt`), this copy takes them, so a password changed on one device isn't put back by another; an unlocked project that merges a locked copy becomes locked.

**A settings file from someone else.** Importing settings takes only the settings Anabasis lists for each area, each checked for its kind and size; theme colors must be `#RRGGBB`, toolbar entries and note-template ids must be plain identifiers, a GitHub repository must look like `owner/name`, and keys that could reach an object's prototype are refused. A settings file never carries the GitHub token, and an import never sets one.

**A drawing from someone else.** Sketches are drawn with Excalidraw, which runs in a sandboxed frame with no origin of its own: it can't reach the project, the page or this browser's storage, and runs only Anabasis's own scripts, matched by hash. Every drawing is cleaned before Excalidraw sees it (links, embedded web pages, AI frames and custom data removed; pictures inside it must be PNG, JPEG, GIF or WebP), and the drawing and its picture are checked again when they come back. One published advisory, GHSA-v2vq-3h6w-9r3c, affects every Excalidraw release so far; it's recorded in `vendor/advisories-accepted.json` with the reasons it can't reach you here and a date to review it, and Excalidraw will be updated when a fixed release is published.

**Someone gets your file or your computer.** A locked project, its browser copy, its checkpoints and backups, the PDFs and photos it keeps in this browser and the text index made from them, and a GitHub token remembered while it is open are encrypted with AES-256-GCM under a random 256-bit key of the project’s own (a random 12-byte IV for each). That key is stored only wrapped (AES-256-GCM with a fixed label as additional data) by keys made from: your password, by Argon2id (64 MiB, 3 passes, 1 lane, a random 16-byte salt); a recovery key, 160 random bits shown once, by HKDF-SHA-256; and a passkey, by HKDF-SHA-256 from the WebAuthn PRF extension’s output, if you add them. A file’s Argon2 settings are checked against fixed bounds before use, so a crafted file can’t demand gigabytes of memory, and at most 12 wraps are tried. The project key and the keys that wrap it are kept in memory only. Changing the password rewraps the key; removing the lock and locking again makes a new one, which is the way to shut out an old password or passkey from copies saved after that. Files locked by 2.x (PBKDF2-SHA-256, 600,000 iterations, the password’s key used directly) still open, and move to the new form, with everything sealed under the old key, when opened. Argon2id is [hash-wasm](https://github.com/Daninet/hash-wasm) 4.12.0 (MIT), vendored and pinned like every other library; its output is checked in the tests against the reference implementation. Passwords must be at least 10 characters and not one of the first ones an attacker would try. A locked project hides itself after a spell with no typing or clicking (15 minutes unless you choose otherwise) and asks for the password again; **Lock now** does it at once.

**What you send out says more than you meant.** Pictures you add lose their location (GPS), camera and other details before they are stored. Every web page Anabasis saves (an exported document, a reviewer’s page, a dashboard, a comparison of drafts, a fact-check sheet) carries its own content security policy: it can run only the scripts written into it and load nothing from the internet (a dashboard’s YouTube and Vimeo tiles excepted). A Word file says how many of your comments it includes.

**The network.** Anabasis contacts nothing unless you use a feature that needs it, and **Work offline** in Settings turns all of those off. GitHub backups go to a private repository: Anabasis won’t back up to a public one without asking, and never does so automatically.

**The supply chain.** Every library is vendored (copied into this repository) with its version, license and SHA-256 recorded in `vendor/manifest.json`; the build refuses to run if a file doesn’t match. A weekly workflow checks every vendored library against the OSV advisory database and opens an issue if one is affected. The workflows pin each action to an exact commit, keep their permissions to what each job needs, and don’t leave credentials on disk; Dependabot proposes action updates for review. An advisory with no fixed release yet can be accepted only with the reason written down and a review date (`vendor/advisories-accepted.json`); it is reported every week and fails the check again once the date passes.

## What it can’t defend against

- Someone who can use your unlocked computer while a project is open, or who installs software on it (a keylogger, a malicious browser extension). Browser extensions can read any page you open, including this one.
- A forgotten password. Nobody can open a locked project without it, including the author.
- What happens to a file after you send it.

## For contributors

- Build HTML with `esc()` for every value, never by pasting text in; prefer `textContent`.
- Don’t add a network address to the content security policy without adding it to [docs/privacy.md](docs/privacy.md) and saying why.
- New inline `<script>` blocks are hashed into the policy by `build.py` automatically; nothing else may run.
- A change to how files are read needs a hostile example in the tests.
