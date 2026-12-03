# Changelog

All notable changes to Anabasis. Versions follow [semantic versioning](https://semver.org): a major version can change the project file format in ways older versions can’t read, a minor version adds features, and a patch fixes bugs.

## [Unreleased]

## [3.2.1] — 2026-12-03

### Fixed
- **The icon on a Mac.** Added to the Dock from Safari, Anabasis could show a plain letter instead of its icon. The website copy now names its icon and its app details as files the browser can read as the page loads, and lets the page load its own icons. To get the icon on a copy you already added, remove it from the Dock and add it again.
- **Saving right after an edit.** If you saved within about a third of a second of a change (inserting a sketch, say), the change was written to the file but then marked the project as unsaved again a moment later, so reopening it could ask about “newer work” in this browser. Saving now counts any waiting edit first.

## [3.2.0] — 2026-12-03

Citations in author-date styles can now read the way APA’s parenthetical and narrative citations do.

### Added
- **How it reads in your text.** In author-date styles (APA, MLA, Chicago author-date, Harvard and the like), the citation window offers four forms:
  - **In parentheses:** (Tuchman, 1962, p. 45). The usual form, and still the default.
  - **In your sentence:** Tuchman (1962) argued…, or Tuchman (1962, p. 45) with a page. This is APA’s narrative citation.
  - **Name only:** Tuchman, for a later mention in the same paragraph, where APA leaves out the year.
  - **Page only:** (p. 45), (pp. 45–47) or (para. 5), after a quotation whose source your sentence already names.

  Each style gives its own forms: Chicago author-date reads Tuchman (1962, 45) and (45); MLA reads (Tuchman 45) and (45). Every form counts toward the reference list. Footnote styles don’t offer the choice, but a citation keeps its form if you switch to one and back.
- **Several sources in your sentence** read as prose: “Mumford (2013) and Tuchman (1962)”.
- **APA’s named sections:** a section locator with a name reads “(Getz, 2006, Osteoarthritis section)”.
- **Suggested prefixes,** including APA’s **as cited in** for secondary sources: “(as cited in Nicholson, 2003)”.
- **Exports carry the forms.** Pandoc and Quarto get `@key [p. 45]` for a citation in your sentence. LaTeX gets `\textcite` and `\citeauthor`. A name or page alone goes as plain words.

### Changed
- **A citation in your sentence stays where you put it.** Anabasis no longer moves a full stop past it, as it still does for a citation in parentheses.
- **Block quotations keep their citation after the last full stop,** as APA, MLA and Chicago all ask, rather than having the full stop moved past it.

### Fixed
- Pasting a citation whose note text was set to come before it now keeps that setting.

## [3.1.0] — 2026-12-02

Anabasis 3.1 makes GitHub backup a way to pass drafts back and forth: between your own devices, or with a co-author, taking turns and merged word by word. Backups written by 3.1 go into a folder for each project; 3.0’s single-file backups still open.

### Added
- **Passing drafts through GitHub.** Every backup now carries the merge record that **Merge another copy** uses. **Get latest** (in the GitHub dialog) brings the newest backup’s changes into your copy: changes to different paragraphs combine, a paragraph you both changed keeps both versions, outlined for you to read over, and nothing either of you wrote is lost. Notes, sources and pictures from the other copy come in too, and each merged chapter gets a safety draft. **Back up now**, when GitHub has something newer, merges it first and then backs up both, and tells you what was merged.
- **Merge it in.** When an automatic backup finds GitHub ahead, the notice offers **Merge it in**, as well as opening the newer backup instead. Automatic backups never change the text while you’re writing.
- **The GitHub token’s own password.** Tick **Remember** and Anabasis asks you to choose a password, then stores the token encrypted with it (Argon2id, then AES-256-GCM), never as plain text. It asks once a session, the first time you back up or open something from GitHub. If an automatic backup comes due while the token is locked, a notice says backups are paused, with **Unlock**. The dialog shows only the token’s last four characters. **Show** and **Copy** ask for the password every time. **Forgot it? Forget the token** lets you start again with a new token; nothing on GitHub is lost. The token locks again when a locked project hides itself after being idle.
- **A readable copy of each chapter on GitHub.** Unlocked projects back up `chapters/NN Title.md` for each chapter and a README listing them with word counts, so the book can be read on GitHub, and each chapter’s History there shows what changed in it at each backup.
- **Commit messages say what changed:** below the summary line, a line for each chapter (“Book Two: +412 words”, new, edited, removed or renamed). **History** in Anabasis shows who made each backup.
- **The wiki page [GitHub backups and co-writing](https://github.com/gmichaelrapp/anabasis/wiki/GitHub-Backups-and-Co-Writing):** setting up, the token and its password, what’s in the repository, passing drafts, writing with someone else through a free GitHub organization, locked projects, the limits, and what to do when something goes wrong.

### Changed
- **Each project backs up to a folder of its own** on GitHub: `project.json`, `pictures/` with each picture once, `merge/` with the merge record, and the readable chapters. A backup sends only what changed, so a picture-heavy book no longer re-sends every picture each time. Pictures the project no longer uses leave the folder; every earlier backup keeps the pictures it named, so History still opens it whole. An empty repository gets a short README. Your first 3.1 backup moves a project from its 3.0 file into its folder; 3.0’s backups still list, open and show in History.
- **A remembered token is no longer stored as plain text.** A token 3.0 stored that way still works this session, and a notice offers a password; the plain-text copy is deleted once you choose one. A token 3.0 sealed with a locked project’s key is read when that project unlocks, and moved over the same way.
- **Back up now no longer asks whether to put your copy on top** of a newer 3.1 backup: it merges. For a newer backup made by 3.0, which has no merge record, it asks as before.
- **Two backups at the same moment:** a backup that loses the race to another is tried again on top of it, merging first, so both are kept.

### Security
- **Pictures from GitHub are checked.** An unlocked project’s pictures are named by their SHA-256, recomputed when they come back; a picture changed or damaged on GitHub stops the open with a plain message. The file type must match what the project says, only PNG, JPEG, GIF and WebP are accepted, and names must be 40–64 hex characters, so a name can’t climb out of the folder.
- **Locked projects stay locked on GitHub.** Pictures and merge records are sealed with the project’s key (AES-256-GCM), each with its own path as associated data so they can’t be swapped; picture names come from a keyed hash, not a fingerprint anyone could check a known picture against. There are no readable chapters, the project’s README only says it’s locked, commit messages leave out the title, and a project locked before its first backup goes into a folder named `Locked-project-…`. Locking a project that was backed up unlocked removes its readable copies from the folder; GitHub’s history still holds what earlier backups held.
- **Merge records from GitHub are checked** before they’re used: names must belong to a chapter the backup lists, and each must load as a merge record, or the merge stops before any text changes.

## [3.0.1] — 2026-12-01

### Changed
- **The hosted app opens at once, even on a weak signal.** It opens from the copy kept in your browser instead of waiting on the network first, which on a poor connection could take as long as the connection took to fail. A new release still arrives by itself: Anabasis looks for one in the background when it opens and every hour after, and when it has one, says **A new version of Anabasis is ready**, with **Reload**. Stay on this version works as before, and stays quiet.
- **A newer release, once found, stays mentioned.** When you’re staying on a version (or using a downloaded copy with update checks on), the notice that a newer release is out comes back after a reload, until you close it; it used to show only on the page that checked, then not for a week.
- A message that only informs, such as **Copies merged** or a file that can’t be opened, has **OK** alone, with no Cancel that does nothing.
- The sample project and the tour say that Save writes a `.anabasis` file (they still said `.json`).

### Fixed
- **Projects search** shows clean text around a match: footnote numbers and citations no longer run into the words beside them (“with it.3 Living off the land”).
- **The manuscript map** counts a chapter’s words as the document list does (headings and text were run together, and citations counted as words, so the two could differ).

## [3.0.0] — 2026-11-30

Anabasis 3.0: one `.anabasis` file for each project, copies that merge by themselves (by hand, or through a sync folder), a stronger lock, automatic backups, its own address at anabasis.zerohistory.net, and long books that stay quick, tested in Chromium, Firefox and WebKit against the stress tests in the 3.0 design. Everything below is new since the second test build; the two test builds' own notes follow. Anabasis 2.12 stays at zerohistory.net/anabasis/app/. 3.0 opens 2.12's `.json` projects; 2.12 can't open `.anabasis` files.

### Added
- **The manuscript map.** Every chapter as a column of section cards, each with its words, citations, open flags and claims. Drag a section to another place or another chapter (or use ↑ ↓ and Move to), drag a chapter to move it in the book, click a section to open it. Margin comments go with their text, and each chapter touched gets a safety draft first.
- **Pre-writing tools** at the top of the Outline tab: a **mind map** that becomes the plan’s outline, a **question grid** (who, what, when, where, why, how, so what?) whose answers become notes or research questions, and Freewrite.
- **From WordStar**: blocks that stay marked while you go elsewhere, then move, copy, delete or count them; place markers 0–9; go back to where you were. All in the command search, and with **WordStar keys** on in Settings, Ctrl+K and Ctrl+Q work as WordStar’s prefixes.
- **A lighter Quartermaster ledger.** A change inside one paragraph is kept as just that change, not the whole paragraph again, and saved files leave out the ledger’s copy of the text (rebuilt from the chain on opening). An afternoon of revising one long paragraph now takes a small fraction of the room it did. The report’s replay follows both kinds of entry.
- **Compact merge records** (command search): starts each document’s merge record again from the text as it is now, after checking the text is unchanged to the character. A document with a Quartermaster ledger gets a receipt in its chain, and the report says the history was compacted with the text verified unchanged and the ledger intact. Copies made before compacting are reported as started separately rather than merged into a muddle.
- **Locked projects merge.** A locked project in a synced folder now merges another device’s save by itself, as an unlocked one does, with no password to enter: every copy shares the project’s key. A new password, recovery key or passkey set on one device comes along with its save. Merging a copy by hand that was locked again with a new key asks for that copy’s password. An unlocked project that merges a locked copy becomes locked.
- **Review copies for comments only.** Send for review now asks what your reviewer can do: comment and suggest changes, or comment only. A comments-only copy has just **Comment**, its review file holds only comments, and when it comes back only comments go in, even if the file was edited to carry changes. The project remembers which copies went out for comments only.
- **The Oracle follows the thread.** It answers “yes”, “no” and “hmm” against what it actually asked; knows who “he” is when you’ve just named someone; never takes “Maybe” or “Perhaps” for a subject; asks whether a writer’s motive is in the text or in what you know; gives a chapter’s real word count when you say it’s too long; and, when you name a source’s author just after a claim, points to where the draft makes that claim with nothing citing it. Something you said you could do comes back when you pause, with **Add it as a next step**.
- **Socrates listens.** In Examine a claim, a definition that only repeats the word is sent back once; the passage held against the claim really pushes against it (never your own restatement); waving it away, or calling the witness unreliable, is asked about; ground given and then taken back is noticed; a hedge becomes the last question; and “I don’t know” is kept as a question still open, which one click adds to your research questions. If you’ve marked the claim in the draft, Socrates says how it stands.
- **Slope charts.** Labels and two columns of values, for who rose and who fell between two dates: rises and falls in two colors, the end labels kept apart, and the check under the chart says how many of each. In Chart from data and on dashboard tiles.
- **Datasets from this project.** Under “From this project” in Data: words by chapter, citations by chapter, words written each day for the last 90 days, sources by type and by year, notes by kind. They update by themselves and any tile or chart can use them. **Dashboard of this project** lays one out for you.
- **Timelines with groups and eras.** Give events a group and each group gets its own color and a key; add eras, shaded spans with their names, for a war, a reign, a term in office. A timeline can start by hand when no notes have dates, and × removes an event or an era.
- **Maps with words on them.** The Text tool puts a region’s name, a sea or a short note anywhere on the map; drag a marker’s label where it reads best (with a leader line if it goes far); add a north arrow.
- **The release ledger and Check your copy**, on the website. anabasis.zerohistory.net/releases/ lists every release with the SHA-256 fingerprint of its `anabasis.html`, and how to check one by hand or check where it was built. anabasis.zerohistory.net/check/ checks a copy you have: pick the file, and it says whether it’s a release exactly as published, which one, and whether there’s a newer one, or that it has been changed. The file never leaves your computer and the page connects to nothing: the list is written into the page when the site is built.
- **Sync folders.** Keep the project file in a folder Google Drive, iCloud Drive or OneDrive syncs, with Autosave to file on (Chrome and Edge), and another device’s save is merged in by itself before Anabasis writes: both sets of edits kept, paragraphs changed in both places outlined, the cursor left where it was. It checks every 15 seconds while you’re looking and when you come back to the window. A file it can’t merge (a 2.x `.json`, or a copy locked again with a new key) is never written over: it asks.
- **Automatic backups.** A copy of the whole project at the first change of a session and every half hour of work after: the newest 12, plus the first of each day for a week, kept in this browser, apart from the project, and locked if the project is. Find them in Project checkpoints, to restore or download. One is also taken before opening another project with unsaved changes. **Backup folder** (Chrome and Edge): each Save also writes a dated copy to a folder you pick, a USB drive or a synced folder; the newest 10 are kept.
- **Projects** (Project home, or the command search): every project opened in this browser, with its kind and counts, and a search across all of them: their documents, notes and sources, grouped by project. A result opens the project at the match. A locked project is never indexed or searched.
- **Updates you control.** Settings → **Stay on this version** keeps the version you have through new releases; Anabasis says when there’s a newer one, and **Update now** brings it in one click. Earlier versions are kept whole on the website, at anabasis.zerohistory.net/versions/, with how to go back safely, and an earlier version warns before opening work a newer one saved.
- **Its own address.** Anabasis 3.0 lives at anabasis.zerohistory.net. The first visit says once where projects kept at the old address are and how to bring them across. Where the browser can install it in one click, a notice offers that from the second day you use it; **Not now** waits two weeks.
- **About this copy** (Help, or the command search): where the copy you’re using runs from (an official Zero History address, a downloaded file, this computer, or an address that isn’t official, named plainly), and **Check a file**, which fingerprints any `anabasis.html` on your computer and compares it with every published release.
- **Script tools.** A screenplay’s **Scenes**: every scene with its length and who’s in it, and numbered scenes in every export. The copies a production needs, each a new document: a clean copy for the cast, sides for one character, and a shot list. A video or podcast script gets a **Rundown**: every cue with its start time at the script’s pace. New templates: an interview rundown and a 60-second video script.
- **Explain it plainly** (research journal): the Feynman test. Name an idea and explain it as if to a bright twelve-year-old; as you type, Anabasis lists specialists’ words, abbreviations, long words and long sentences, with a reading grade. Where you got stuck becomes an unknown in Known and unknown, and each attempt can be saved to see it get simpler.
- **An annotated bibliography** (Page setup → Bibliography → Annotated): each source’s annotation under its entry, in every export, Word included. New parts: half title, copyright page, a note on usage, a colophon, a pull quote and a section break.
- **Share a usage summary** (Help, the command search, the Alpha button): which of Anabasis’s tools you’ve opened and on how many days, counted in this browser only. It shows you every line first, then opens it as a GitHub issue or copies it, only if you choose. Nothing you wrote can reach a count; turn counting off or clear it in the same place.
- **Your settings in another browser.** Settings → This browser → Your settings: **Export settings** to a file, **Import settings** in another browser and choose which areas to bring in (writing, look and layout, reading and the prompter, starting and saving, research tools, GitHub backup), or **Reset** an area to how it started. They take effect at once; your work isn’t touched. The file never holds a project or your GitHub token.

### Changed
- **Starts faster, most of all on older computers.** Word export and Word import now load the first time you use them instead of at every start, and the citation engine (which takes a second or more to build on a slower machine) waits until Anabasis is ready and idle; the page shows its citations as last formatted until then, and a document with no citations never builds it. On a computer four times slower than a current laptop, Anabasis is ready in about 2.5 seconds instead of 3.9; six times slower, 3.8 instead of 6.7.
- **The same reading font on every computer.** Drafts, notes, cards and quotations were set in whatever serif the computer had, so on Linux, Android and ChromeOS (which have none of the document fonts) they fell back to a Times look-alike. Anabasis now carries Charis SIL, an open-licensed book face in the same family as Charter and Palatino, and uses it when the computer has none of its own; PDFs and quotation cards use it too. (Adds about 0.4 MB.)
- **Clearer icons.** Outline, the plan, combining documents into a manuscript, reading a PDF, page setup, margin notes and the Internet Archive check each had an icon that looked like another button's; each now has its own. Every icon is hidden from screen readers, which read the button's name instead.
- **Dates before the common era.** “431–404 BCE” is now read as BCE at both ends (it put the start in 431 CE, stretching the timeline across eight centuries), and short years with their era written, like “50 BCE” or “14 AD”, are read as dates.
- **Map scale bars** no longer print their “0” on top of the distance when the bar is short.
- **Phones and tablets.** On the notes board, hold a card to pick it up; a swipe that starts on a card now scrolls the board instead of getting stuck. The plan’s outline has ⇤ ⇥ ↑ ↓ buttons on the chosen item for what Tab and Alt+arrows do, and its details open from ⓘ instead of covering the outline on a phone or upright tablet. Board column actions and drag handles no longer wait for a mouse to hover. Messages sit above the on-screen keyboard, the page scrolls its last lines clear of it, and typewriter scrolling keeps your line where you can see it. Connections draws a tall graph on a phone so names stay readable, and Project home’s buttons fit on one row.
- **A stronger lock.** Each locked project has a random key of its own, opened by your password (now stretched with Argon2id, which makes guessing on graphics cards slow and costly), by a **recovery key** you print or save, or by a **passkey** (Touch ID, Face ID, Windows Hello, a security key) in the installed app or at anabasis.zerohistory.net. Changing the password no longer re-encrypts anything. Checkpoints and backups kept in this browser are locked and unlocked with the project. Projects locked by 2.x open with their password and move to the new lock; once saved, 2.x can’t open them.
- **Long books save, open and type quickly.** A 1,000,000-word book with 5,000 sources, 10,000 notes and 500 pictures opens in about 2 seconds and saves in about 3 (it took 9 and 20), and typing in a 20,000-word chapter stays under 50 ms from key to screen (it froze for up to a second at every pause). Each chapter's readable copy is kept until the chapter changes; the package is compressed and unpacked by the browser on its own thread; the working copy in this browser keeps each chapter's words and each picture apart and writes only what changed.
- **Pictures in a package are files of their own** (package 2). 500 MB of pictures opens and saves; it ran the tab out of memory before. Each picture is checked against the manifest, and one that's damaged is left out and said so. Anabasis 3.0 test builds before this can't open the new packages; 3.0 opens theirs.
- **Backups keep each picture once**, for every backup that has it, rather than a copy in every backup.
- **A warning past 150 MB of pictures**, the most a phone or tablet's browser could hold in testing.
- **Lookups give up after 20 seconds** with a plain message when the network doesn't answer, rather than waiting for ever, and say "Couldn't reach…" rather than the browser's "Failed to fetch".

### Fixed
- **Merge another copy of this project** is now in the Export menu, next to Save as, as well as the command search.
- **Opening and merging project files on an iPhone or iPad.** Safari greyed out `.anabasis` files in its file picker, because it doesn’t know the extension; there, the picker now lists every file, and Anabasis checks what you choose.
- **Citations and punctuation.** Author-date styles put the citation inside the sentence, before the period and after a closing quote (“the long war” (Tuchman, 1962).); note styles put the number after the punctuation and the closing quote (“the long war.”¹). A citation typed on the wrong side is moved when citations are laid out, every export agrees, and “et al.” and quoted questions are left alone.
- **Arranging Project home** had no way out in sight once you moved a card. A bar now stays at the top while you arrange, with **Done arranging** and **Back to the standard layout**; Esc finishes too.
- Socrates’ owl is redrawn: round, with no ear tufts, so it no longer reads as a hooded figure.
- Test screenshots no longer land in the top folder of the repository (eight had been committed by mistake); they go with the rest of the test output.
- **On an upright tablet, the top bar ran off the screen** once “Unsaved changes · kept in browser” appeared, pushing Settings and Help out of reach and letting the page scroll sideways. The bar now fits itself again whenever what’s in it changes, moving the least-needed buttons into ⋯.
- **On a phone, the command search and Recent documents ran off the bottom** of the screen; they now fill it, like every other window there.
- **Versions: save or compare** in the command search did nothing (it called something that no longer existed); it opens Drafts.
- The checkboxes in Compile manuscript and Compile notes, and the status and deadline fields in Writing record, now have names a screen reader can say; so does the command search.
- “canceled” and “traveled”, in American spelling.
- **A QA sweep in CI.** A new test runs every command on a phone in the dark theme with an example project open, every tab and research-desk view on a phone, a tablet and a desktop, and the top bar at six widths, and fails on any error, any window bigger than the screen, sideways scrolling, anything past the edge of the screen, or a control without a name.
- **A failed retraction or link check erased what the last one found**, so a retraction could vanish because the network did. It's kept now, marked as not checked again.
- When this browser has no room left to keep the working copy, Anabasis now says so, calmly, with **Save now**. Nothing typed is lost while the tab is open.
- Clearing this browser's storage for the site while Anabasis was open left it writing to a database that was gone; it starts a fresh one at once.
- Restoring a backup asked whether to keep newer work from this browser, which would undo the restore.
- Storage use is shown and warned about in browsers that can't say whether it's kept.

### Security
- **A code-scanning pass over all of 3.0** (CodeQL’s first look before 3.0 reached `main`). A document’s role, status, deadline and script pace from a file now take only the values Anabasis itself writes. Fountain export, script tools and quick-print read a document’s HTML in a page with no window, where nothing loads. The ledger replays only its own kinds of event. A Fountain title page can’t make the reader work for seconds. And the web clipper’s address is escaped inside its script.
- **Clip links ask first.** A clip arrives in the page’s address, so any link could carry one. The web clipper bookmark now carries a key that belongs to your browser; a clip without it is shown to you and added only if you agree, and no lookup runs before you do. Every field of a clip is checked, and its address must be a real web address. (Made your bookmark before 3.0? Drag the new one over it.)
- **A locked project’s search index is sealed.** The text read from its PDFs and photos for **Search inside sources** was kept in the browser unencrypted; it’s now sealed with the project’s key, like the PDFs themselves.
- **A locked project asks before anything leaves it unsealed.** Exporting a Word file, PDF, web page, Markdown or a copy for someone, printing, or saving its sources to your (unlocked) library asks once a session. Saving the project itself, a backup or the recovery key never asks.
- **CSV exports can’t carry formulas.** A cell that would start with `=`, `+`, `-` or `@` gets an apostrophe first, so a crafted dataset or returned copy can’t run a formula when you open the CSV in a spreadsheet. Plain numbers are left alone.
- **Citation data is tidied on the way in.** From any file, library, project or lookup: names must be lists of names, dates must be dates, everything else text, nothing enormous, and nothing that could reach an object’s prototype. A file whose author was plain text, or that was nested thousands deep, no longer stops the sources panel.
- **Word files are read in an inert document** until they’re cleaned, as pasted text, ePubs and Markdown already were.
- **Answers from lookups are checked harder.** A Crossref notice’s DOI must look like a DOI, and a Wayback Machine address is rebuilt by the browser’s own URL parser.
- **Fuzzing in CI.** A new test feeds hostile files through every importer and hostile answers through every lookup service, and fails if anything runs, loads, reaches the page uncleaned, pollutes a prototype, crashes or hangs. SECURITY.md now has a threat model: what’s protected, from whom, and where outside data comes in.

## [3.0.0-alpha.2] — test build

The second test build of Anabasis 3.0, at alpha.zerohistory.net and as a download. Not for your only copy of anything.

### Added
- **A parts library.** Templates, grouped: front matter (foreword, author’s note, a note on translation and transliteration, dramatis personae, maps), inside a chapter (sidebar, case study, key points, chapter epigraph, at the cursor), chapters (prologue, interlude, epilogue, screenplay), back matter (afterword, appendix, notes on method, further reading, permissions and credits), for papers (introduction–method–results–discussion, limitations, data availability, ethics, author contributions) and for reports (bottom line up front, executive summary, key findings, scope, methodology, implications, recommendations, about the organization).
- **Paper details** (Page setup): affiliation, ORCID iD, author note, funding, conflicts of interest, correspondence and a running head. They appear in the title block in APA order and in HTML, Markdown, Word and PDF; the running head goes at the top of each page.
- **Screenplays.** A screenplay document in 12-point Courier with standard margins: scene heading, action, character, parenthetical, dialogue, transition and shot. Tab changes the element, Enter moves to the next one, typing INT. or EXT. starts a scene. Exports set capitals, and Word gets the standard indents. Fountain (`.fountain`) files import and export.
- **Script cues** in Insert for video and podcast scripts: VO, SOT, B-roll, graphic, lower third, on-screen text, music, sound effect, and more in the command search.
- **New kinds of project**: journal article or paper, thesis chapter, grant proposal, book review, memoir or personal essay, how-to guide, podcast script and screenplay, each with an outline to start the plan.
- **Note text before or after the citation.** In the citation dialog, your own words in a note can go after the citation, as before, or before it: “On the route to the sea, see Xenophon, *Anabasis*, IV.7.” Chicago and the other note styles, and OSINT.
- **The research station** (Research tab): six stages, question, find, read, note, argue and draft, with what each holds from the project, where the gaps are, and the next step, each a click from the tool for it.
- **Connections** (Research tab): notes linked by `[[titles]]`, by the source they came from and, if you like, by shared tags, drawn as a graph; click a note to open it. It names the most connected notes and counts the ones that connect to nothing.
- **A key to research abbreviations** (Research tab): forty abbreviations from c. and cf. to s.v., fl. and fol., with what each means, how styles treat it, and Insert.
- **Comments and changes from Word and PDF.** Export → Import a review takes a co-author’s Word document or annotated PDF as well as an Anabasis review. Word comments land on the words they were made on and tracked changes become suggestions; PDF highlights and notes become comments, strike-throughs suggested deletions, and a sticky note goes beside its line. Each goes in under its author’s name, on your original chapter, even after you’ve kept writing; a draft is saved first, and anything whose words have gone is listed. Both kinds of file are read as untrusted: only the parts needed are unpacked, sizes are capped, and everything taken from them is plain text.
- **Known and unknown** (research journal): a running record of what you know and how, what you only think you know, what you don’t know yet, and what turned out wrong. Each change of state is dated and kept; learning something, confirming an assumption or finding it wrong goes in the log and the week’s summary. As a document, it becomes a “what we know, and what we don’t” page for a memo or brief.
- **Quick print** (Export menu, or ⌘/Ctrl Alt P): anything in the project to paper or PDF. The selection, this document’s margin notes with their passages, an earlier draft, notes (all, or by tag, pile or source) as a list or as index cards, sources as a reading list or annotated bibliography, the plan, the research log, known and unknown, or the scratch pad. Ctrl/Cmd+P still prints the document.
- **Walkthroughs** (Help, and the command search): six short guided tours on the real buttons. Start a project, cite a source, check your claims, work with a co-author, finish a manuscript, keep your work safe.
- **More versatile tables.** More in the table bar: align a column left, center or right; merge cells right or down and split them again; sort by a column (numbers, percentages and negatives in parentheses as numbers, names alphabetically, the header kept); choose a look (grid, lines above, below and under the header, plain, or striped rows); add a note under the table. All of it carries into Word, PDF and HTML.
- **More versatile captions.** Label a figure Figure, Map, Chart, Diagram, Photo, Plate, Illustration or Exhibit, and a table Table or Exhibit, each label numbered in its own sequence (Exhibits shared by tables and figures). Put a caption above or below. Number figures and tables by chapter (Figure 2.3) for the whole project. Cross-references, lists of figures, the permissions log and every export follow.
- **Writing patterns** (Writing record): when in the day you write most, by hour and by day of the week; how many sessions you've had, how long they run and how many words they add; your pace while typing; and when you'd reach the project's target at your last two weeks' pace. Recorded from this version on, as dates and numbers only.

## [3.0.0-alpha.1] — test build

The first test build of Anabasis 3.0, at alpha.zerohistory.net and as a download. Not for your only copy of anything.

### Added
- **The .anabasis project file.** One file per project: the project as a SQLite database inside a zip, with a manifest and checksum, and a plain Markdown copy of every document so the writing can be read without Anabasis. Pictures are stored as pictures. 2.x `.json` projects open as before.
- **Merge another copy of this project.** Edits from another device or a co-author merge by themselves, down to the word. If both copies rewrote the same sentence, both versions are kept, outlined, so you choose; a paragraph deleted in one copy but edited in the other comes back.
- **The Alpha button.** What this build is, what to try, how much of the browser's storage it's using, and Report a problem, which fills in the version, browser, device, storage and recent error messages, and nothing from your project.
- **A warning before the browser's space runs out**, at four-fifths full.

## [2.12.0] — 2026-11-28

The list gathered in the first week of public use, released before a 30-day pause for feedback.

### Added
- **Themes.** Map sheet, Night march, Parchment and High contrast, or your own: start from light or dark and choose the background, page, text and accent. Your own colors are checked for contrast as you choose them, and text that would be hard to read is shown darkened or lightened until it reads (Settings → Themes). Kept in this browser.
- **Workspaces.** Any part of Anabasis full screen (the writing, notes, sources, the research desk, the Oracle, another document) with another beside it, smaller: notes large and sources small, sources large and the writing small. Swap trades them; Exit or Esc puts every pane back.
- **Tasks for any part of the work.** The Tasks button in the document bar attaches a list to the whole document, or to the section you're in, under its heading. Tasks can have due dates; what's due shows on Project home and in the command search, and you're reminded once a day when you open the document. A heading shows its count, and its list follows it if the section moves.
- **Drafting colors.** Color a passage blue, green, amber, red, purple or gray, and write what each color means; a count beside each finds the next passage. Each color has its own underline style too. Exports leave colors out unless you keep them.
- **Code snippets.** Insert → Code snippet keeps code exactly as typed, for documentation: fixed-width, never run. Markdown gets a fenced block, Word a fixed-width font.
- **Sketches with Excalidraw.** Insert → Sketch opens Excalidraw for a diagram; saving puts it in the document as a figure and keeps the drawing, which opens again from the figure. Excalidraw (0.17.6, with React 18.3.1 and its fonts) comes with Anabasis and never goes online.
- **The notecard converter.** Notes → Cards… brings in index cards written by hand: photographs read by the offline text recognition, or cards typed with `---` between them. A card can name its source, page and tags, and every card is shown for checking before it becomes a note.
- **Project home you arrange.** Move, hide or widen its cards, and add new ones: tasks, pinned notes, a question from Socrates, a quick note.

### Changed
- **Socrates fits its questions to your words.** The verb agrees with a plural, "a" becomes "an" before a vowel sound, a question that opens with the blank starts with a capital, possessives after names in *s* and quotations within quotations are written properly.
- **The Oracle talks more like a person.** A short pause before it answers (none with reduced motion), an "I see" or "go on" now and then, no three replies opening the same way, "it" and "that" heard as what you were just talking about, and it comes back to a problem or plan you mentioned a few turns earlier. Its script knows more: motivation, feeling like an impostor, a dull draft, messy notes, checking facts, writing about real people, transitions, weak sections, finishing, breaks, and whether it's an AI. Still a script, still no AI.
- The size budget is now 50 MB; Anabasis 2.12 is about 27 MB.

### Fixed
- In the dark theme, text found with Find and names flagged in the draft sat light on a light highlight; both now read at better than 4.5:1. The reader's colored highlights are dimmed on the night page for the same reason.
- A picture in a project file must now be a well-formed PNG, JPEG, GIF or WebP; a damaged or crafted one is left out instead of stopping Word export.

### Security
- **Excalidraw runs in a sandboxed frame** with no origin of its own: it can't reach the project, the page or this browser's storage, and the page can't reach into it. The frame runs only Anabasis's own scripts, matched by hash, and the two sides exchange only plain data, checked on arrival.
- **Every drawing is cleaned before Excalidraw sees it**: links, embedded web pages, AI frames and custom data are removed, and pictures inside a drawing must be PNG, JPEG, GIF or WebP. This also closes the path of GHSA-v2vq-3h6w-9r3c (script in a drawing's AI-frame data), which affects every Excalidraw release so far; it’s recorded in `vendor/advisories-accepted.json` with a review date, and Excalidraw will be updated when a fixed release is published.
- New project data (task lists, drawings, the color key) is checked field by field when a file opens: ids in a safe set of characters, dates as dates, sizes capped. Drafting colors are classes from a fixed set, never styles; a snippet's language label is plain text; custom theme colors must be `#rrggbb`.
- The vendored Excalidraw bundle shipped with excalidraw.com's own Firebase settings, a Google API key among them. They're emptied in Anabasis's copy (there’s no collaboration server here), and the build now refuses any vendored file that carries an API key. No release ever contained it.
- The weekly advisory check now knows about accepted advisories: listed with the reason and a review date, reported every time, and failing again once the review date passes.

### Tests
- New suite `t61` for every 2.12 feature, including hostile values for each new field, contrast of emphasized text (painted highlights, drafting colors, snippets, task badges) in every theme, and the sandboxed sketch frame.
- New suite `t62`, a load test: 300,000 words in 60 chapters, 1,500 sources, 3,000 notes, colors throughout, about 780 task lists and 25 drawings of 400 shapes each. Opening, switching chapters, Project home, saving and typing stay within budget.
- The accessibility audit (`t25`) now runs in all four built-in themes and covers the new dialogs; the fuzzed hostile project (`t58`) carries a poisoned drawing, task lists and color key through every new view.

## [2.11.0] — 2026-11-27

### Added
- **The Quartermaster**: an honest account of how a document is written, for writers who want to show their process. Off until you turn it on for a document (the ledger button in the document bar). While it’s on, it keeps a ledger in the document: a snapshot of the text every couple of minutes of writing, and for each paste whether it came from outside Anabasis, your notes, a quotation with its source, or elsewhere in the project. It records no keystrokes and nothing outside Anabasis. A badge shows while it’s keeping the ledger; pause, resume or delete it at any time.
- **The Quartermaster report**: one self-contained web page with the account (when, how many sessions, how long, words now, what was pasted from where), a chart of words over time, the text marked by where it came from, a replay of the writing, and whether the ledger is intact. Every report says plainly that it shows a process and doesn't prove who wrote anything. Your name, the replay and the titles of notes you used go in only if you choose.
- **Tamper evidence.** Each entry carries the SHA-256 of the entry before it, so an entry changed, dropped or reordered later breaks the chain; the report checks it again in the reader's browser. A ledger moved to another document or project shows that too. With GitHub backup on, each backup commit names each ledger's latest link and is recorded in the ledger, so the backups show when it existed.
- Changes made while the ledger was paused, or in another browser or an older version, are caught when the document opens or the ledger resumes, and shown as such.

### Security
- A ledger in a project file is checked entry by entry when the file opens: known kinds of entry only, numbers as numbers, dates as dates, ids in a safe set of characters, and caps on size. Anything malformed is dropped (and the chain shows it); a ledger too large to read is set aside and the rest of the project opens. The report holds the ledger as escaped data, draws everything as text, runs only its own script under its own content security policy, and loads nothing.
- A copy sent to a collaborator leaves the ledgers out. Saving a report from a locked project asks first, because the report isn't locked.

### Tests
- New suite `t60`: recording, pastes told apart, pause and changes made elsewhere, every kind of tampering, reopening, anchors, a hostile ledger, the report and its replay, an edited report, locked projects, and snapshot speed on a 180,000-word document.

## [2.10.2] — 2026-11-27

A security release: more layers between anything hostile and your work, and less of your work leaving with what you send.

### Security
- **Only Anabasis’s own scripts can run.** The content security policy no longer allows inline script: each of the page’s scripts is pinned by its SHA-256 hash when Anabasis is built, inline event handlers and `javascript:` links are refused, and the print frames load their scripts from addresses the app makes itself.
- **Trusted Types** (Chrome and Edge): the browser refuses any HTML written into the page that hasn’t passed through Anabasis’s policy, which cleans with DOMPurify anything that could carry script, and refuses to turn any string into script.
- **Saved web pages lock themselves down too.** A web page, reviewer’s page, dashboard, comparison of drafts or fact-check sheet carries its own content security policy: it runs only the scripts written into it and loads nothing from the internet (a dashboard’s YouTube and Vimeo tiles excepted, now sandboxed).
- **Locking covers everything the project keeps in this browser.** PDFs, ePubs and archive photos added to a locked project are encrypted with its password as well, and a GitHub token remembered while it’s open is too.
- **A locked project hides itself when you step away** (after 15 minutes unless you choose otherwise), and **Lock now** hides it at once. Passwords need at least 10 characters, and the commonest are refused.
- **Pictures lose their location and camera details** (EXIF, GPS, XMP, comments) when you add them, so they don’t travel with your project or exports. A photo the camera marked as turned is redrawn upright.
- **Work offline** (Settings) turns off every feature that goes online.
- **GitHub backups:** Anabasis won’t back up to a public repository without asking, and automatic backups never do; it warns about classic tokens, and the dialog explains how to make a fine-grained, single-repository, expiring token.
- **Releases are signed.** Each release has a build-provenance attestation: `gh attestation verify anabasis.html -R gmichaelrapp/anabasis` confirms the file was built by this repository’s workflow from the tagged commit.
- **Supply chain:** the workflows pin every action to an exact commit, keep their permissions to what each job needs, and don’t leave credentials on disk; Dependabot proposes action updates; a weekly check looks up every vendored library in the OSV advisory database and opens an issue if one is affected. The OCR engine and its model are now verified against the manifest like every other library.
- **zerohistory.net** sends a content security policy, HSTS, a permissions policy and a cross-origin opener policy with its pages.
- New test suite `t58`: a project with script payloads in every field, every part of the interface visited and every saved page opened; nothing may run and nothing may be fetched.

### Changed
- A Word file that includes your comments says that whoever you send it to can read them.
- `SECURITY.md` sets out what Anabasis defends against, what it can’t, and how to check a download.

## [2.10.1] — 2026-11-27

### Security
- **A crafted project file could run script.** Ids, the references to them, colors, kinds and statuses in a project file were written into the interface without being checked, so a file made to attack Anabasis (sent as a co-author’s copy, say) could run code when opened. Opening a project now holds those values to a safe shape; ids Anabasis makes are never changed. Found while reviewing GitHub’s CodeQL scan.
- A footnote number read back from a page is treated as text, and HTML is read as text in an inert template, so nothing in it loads.
- Messages between the main window and a pop-out window go only to Anabasis’s own origin when it’s served from a website, and each side checks where a message came from.

### Changed
- The reader’s side panel keeps its tabs in a grid instead of letting them wrap.
- README, wiki, quick-start and screenshots brought up to date; US spelling throughout.

### Fixed
- LaTeX export: a backslash in the text became `\textbackslash\{\}` instead of `\textbackslash{}`.
- Markdown from précis and MathJax error messages decoded `&amp;lt;` twice.

## [2.10.0] — 2026-11-27

### Added
- **ePubs in the reader.** DRM-free ePubs (Project Gutenberg, Standard Ebooks, publishers that sell without DRM) open like PDFs: from **Read PDF / ePub**, by dropping the file, or from their source. Each chapter is a sheet, with the book’s italics, headings, lists, tables and pictures, and type that **− +** make larger or smaller. Nothing in the book runs or loads from the web. A quote gets the printed page when the book marks its pages (its page list or page-break marks), otherwise its chapter and paragraph (*ch. 3, para. 12*), or the section’s title when it has no number. A new source takes the book’s title, author, publisher, date, language and ISBN, and a book with the ISBN or title of a source already in the project links to it. A locked book says so.
- **A side panel in the reader (☰)**: **Contents** (the PDF’s outline or the book’s table of contents, with where you are marked), **Pages** (thumbnails of a PDF’s pages), **Highlights**, **Found** and **Reading list**. On a narrow reader it opens over the page.
- **Where you left off.** A PDF or book reopens at the page you stopped on, kept in this browser. Opening a source marked *To read* moves it to *Reading*, and reaching the end offers **Mark as read**. The **Reading list** tab shows what you’re reading and want to read, with how far you’ve got and when you last read it, and changes their status. An empty reader lists them too.
- **Highlights without notes**, in yellow, green, blue and pink, from the selection bar. Click one to change its color, make it a quote note, put it in the draft or remove it. The **Highlights** tab lists them in reading order, all or one color at a time, to copy, download as Markdown, or turn into quote notes at once. They’re kept with the source in the project file.
- **Insert in draft**: the selected passage goes in at the draft’s cursor with its citation and page, and is kept as a quote note. A short quotation runs into your sentence; a long one becomes a block quotation.
- **Read aloud in the reader**, from the top of the view or a selected passage, a sentence at a time with the sentence shaded, on to the next page or chapter, with pause, a sentence back or on, and speed.
- **Find lists every match** under **Found**, with its page or chapter and the words around it. Enter goes to the next, Shift+Enter back, Esc clears; in an ePub every match is shaded.
- **View (Aa)**: **Paper**, **Sepia** or **Night** (a PDF’s pages turn dark, its text light); **One page** or **Two pages** side by side for a PDF, the first page alone as in a book; **Book** or **Plain** type for an ePub.
- **Search inside sources** reads ePubs too, by chapter.

### Changed
- The reader’s toolbar: read aloud and the view are icons; Find is a little narrower.
- The reader renders pages a little further ahead of where you are.

## [2.9.0] — 2026-11-26

### Added
- **Socrates: Question the draft.** Reads the document, or every chapter, for places worth a question: claims of cause (*led to*, *caused*, *because of*), sweeping words (*always*, *never*, *everyone*), certainty (*clearly*, *obviously*, *proves*), unnamed authorities (*some historians say*, *studies show*), facts in a paragraph with no citation, hedged claims and round numbers. One finding a sentence, with the others noted, shaded in the page while the list is open. **Questions about it** deals questions of the kind that suits the finding; **Examine it** starts Examine a claim; **Go to it** selects the sentence.
- **Four more walks with Socrates**, each ending in a summary for the journal:
  - **Steelman the other side**: your position, who disagrees most seriously, their case at its strongest, a passage from your project that bears on it, what you concede, your answer and your position now. Their case can be kept as a note tagged *counterargument*.
  - **Pre-mortem**: imagine the piece failed and say why, three ways, then see the warnings your project already shows (claims without sources, contested claims, TKs, unanswered queries, weak sources, falling behind) and choose a first step, which can go on your next steps.
  - **Competing explanations**: Heuer’s analysis of competing hypotheses. Explanations and evidence, a grid of consistent and inconsistent, weighed so the explanation with the least evidence against it leads; evidence that fits everything is pointed out. The explanations can become hypotheses in the journal.
  - **Define your terms**: a definition, an example that counts and one that doesn’t, then every place you already use the word, and a final definition kept as a note.
- **111 new questions in five new kinds**: ethics, harm and responsibility; method and research design; policy and recommendations; the scholarly conversation; and scene, character and story. 475 questions in 24 kinds. White papers and briefs lean toward policy, narratives toward scene, investigations toward ethics, theses toward method and the scholarly conversation.
- **Socrates remembers** the questions you take (kept in the project file), doesn’t deal them again, and brings an old one still open back under *From before*, with **Answer it**, **Examine it** and **Not now**.
- **The Oracle knows the project as it stands**: “what should I work on next?” (overdue chapters, follow-ups, an editor’s queries, review keys, your next steps, claims without sources, TKs, the least revised chapter, most pressing first), “which chapter is weakest?”, “any queries from my editor?”, “what’s out on submission?” and “what’s coming up?”.
- **Starting and ending the day**: the check-in starts from what you logged last time and meant to do first, and adds what’s coming up, open editing marks and an old question from Socrates. **Wrap up** asks what you got done, what’s left and the first thing next time, and files them in the journal.
- **The Oracle’s manner**: gentle, plain or blunt, in Settings or by telling it (“be blunt”). Gentle and blunt replies come first in that manner.
- **A bigger script**: 30 new subjects (openings, endings, cutting, length, structure, rejection, publishing, feedback, the reader, voice, titles, perfectionism, procrastination, reading too long, interviews, archives, quotations, translation, data, theory, money, deadlines, submissions, editors and more), and the Oracle hands **steelman:**, **pre-mortem**, **competing explanations:** and **define:** to Socrates.

- **Install as an app** from inside Anabasis: in the hosted copy, Settings → This browser → **Install Anabasis** (Chrome and Edge), or the steps for Safari and iPhone. It opens in its own window with a Dock or Start menu icon, and works offline. The downloaded file explains that browsers install apps only from a website, and links to the hosted copy.

### Changed
- A design pass: the Revision table scrolls sideways on a phone instead of breaking into unlabelled numbers; line and paragraph numbers step aside on a phone, where there’s no margin for them (they still go into every export); the special-characters palette fits a phone screen; the Oracle’s message box sits clear of the Writing button on a phone; weighed evidence in Competing explanations is shown as C and I rather than menus; Settings’ tick boxes wrap their notes neatly.
- The Oracle’s quick buttons are **Check in**, **What next?**, **Coming up**, **Argue the other side**, **Wrap up** and **Help**.
- “Done for today” is now the three-question wrap-up.

### Fixed
- The Oracle could mistake a short word for a longer one with the same stem (“like” for “likely”, “shower” corrected to “showed”), and answered “my title is boring” as a mood rather than a writing problem.
## [2.8.0] — 2026-11-26

### Added
- **The revision pass.** The revision lens also shades clichés, runs of four or more sentences of about the same length, pet words the document leans on, *-ly* adverbs and buried verbs (“the implementation of”); the quieter checks start hidden. **Research desk → Revision** sets every chapter side by side (words, sentence length and variety, long sentences, passive voice and hedges per thousand words, clichés, adverbs, buried verbs, grade level), with a nine-item revision checklist for each chapter whose ticks are dated and kept with the project. Open a chapter with the lens on, or take the table out as CSV.
- **Editing marks** (⌘/Ctrl Alt M, or Mark → Editing mark…): the copyeditor’s set of query to author, verify, stet, delete, replace with, transpose, close up, add space, capitalize, lowercase, italic, roman, bold, spell out, new paragraph and run in. Each mark is signed with your name and dated, tagged in the text and listed in the Outline tab. Accept makes the change; reject clears the mark; **Make every change** does all that can be done automatically and leaves queries and checks. An answered query is kept as a margin comment. The page made for a reviewer has an Editing mark menu, and imported reviews bring the marks in. Exports leave marks out.
- **Contents and lists.** Insert → Lists adds a contents, a list of figures, a list of tables or a list of equations that fills itself in as you write; a click goes to the entry. Exports make them links, PDFs add page numbers, and Word gets a Contents field that fills in when the file opens.
- **Paragraph and line numbers** (Page setup): paragraph numbers in the page and in every export ([12] in Word and Markdown); line numbers in the page, in PDF and in Word.
- **Book for print** (Export): a print-ready PDF at one of ten trim sizes, with mirrored margins and a gutter, optional bleed, chapters on right-hand pages under “Chapter 1”, running heads with the book’s and the chapter’s titles, roman page numbers through the front matter and arabic from the first chapter, and no stranded lines. The half title, title page, copyright page (publisher, ISBN, edition) and a contents page with page numbers are made for you; front and back matter go in their places. Settings are kept with the project.
- **Submission package** (Export, or Submissions → Build a package…): one .zip with the piece as Word (anonymized for blind review if you like: your name becomes [Author], and comments, suggestions and the title block are left out), a separate title page with your affiliation and the word count without notes and references, and a cover letter, pitch, query, synopsis or proposal from a template with the title, word count and outlet filled in. It goes on the Submissions list as planned.
- **Précis** (a source’s Précis…): a rhetorical précis in Woodworth’s four sentences, built a part at a time with a choice of exact verbs, saved as a summary note tagged précis (so it feeds the annotated bibliography), inserted with a citation, or gathered with every other précis into one document under the bibliography entries.
- **Follow a Zotero library** (Sources → Tools → Zotero library file): link the file Better BibTeX keeps up to date (CSL JSON or BibTeX) and new and changed references come in, matched by citation key, DOI, or title and year, keeping your own notes on a source. Chrome and Edge re-read the file when you come back to the window. Zotero doesn’t let web pages connect to it, so nothing goes online.
- **Special characters for scientific and academic writing**: new tabs for math, logic and sets, superscripts and subscripts, units and science, and scholarly marks (with thin, hair and figure spaces shown visibly), and a search by name; Enter inserts the first match.
- The e-book’s package now carries the document’s language, the publisher and ISBN from Book for print, and accessibility metadata.

### Changed
- **Faster start.** The citation engine is built after the window first appears instead of before, and builds in about half the time (Chicago: about 0.8 s down to 0.45 s on a desktop; four times that on a slow laptop), with exactly the same citations.

## [2.7.3] — 2026-11-26

### Changed
- A tidying pass over the look of the app, checked screen by screen in light, dark and on a phone:
  - **Settings** is grouped into sections (the writing page on screen; starting and saving; this browser), one option to a line.
  - The **source** and **note** panels keep their main actions as buttons and move the rest (Save to library, Transcript, PDF, Photos, Split, Save as template, Delete) to a quieter row beneath.
  - The **research desk** keeps its tabs on one line and the view’s tools on the next.
  - Each thread in the Research tab has an eye to show or hide its highlight, in place of a dot.
  - The project name in the top bar and the chapter title take the room they need before toolbar buttons do; on a phone the save state is one word.
  - The Docs tab’s tools sit in a tidy two-column grid; Help’s links are buttons like the rest.
  - Menus never draw their arrow over their words; time fields match the others.
  - Claims that need a source or are contested don’t repeat it under the chip.
  - Empty states: the trash’s Empty button and Submissions’ CSV only show when there’s something to act on; an empty Submissions window is narrower.

### Fixed
- **One word count everywhere.** The document bar, the binder and Drafts could each give a different count, and words at the end of one paragraph and the start of the next were sometimes counted as one. All three now use the same count.
- Words per minute in Page setup only shows for a video script.
- What’s new after an update always reaches back to the feature release it patches, so updating to a patch doesn’t hide what the release brought.

## [2.7.2] — 2026-11-26

### Added
- **Slush pile**: select a passage and press ⌘/Ctrl Alt J (or Mark → Move to the slush pile) to cut it from the draft into the pile, with Undo; *Copy the selection to the slush pile* keeps it in the draft too. Deleted documents go to the pile with their title, style and language. Open it from the Docs tab or the command search to search it, add a note to a piece, filter by document, and put a piece back at the cursor or make it a document or a note. Kept in the project file; never exported.

### Fixed
- A message with an Undo button shown while a window was open sat behind the window’s backdrop, where it couldn’t be clicked. It now shows over the window.

## [2.7.1] — 2026-11-26

### Fixed
- Search inside sources: a long place, such as an archive photo’s box, folder and item, ran over the words found; places now wrap in their own column, and a PDF hit always shows its page.

## [2.7.0] — 2026-11-26

### Added
- **Writing in other languages.** Page setup → Language sets a document’s language from 27: spell-checking, quotation marks („ “, « », 「 」), Proofread, smart quotes, word counts (characters for Chinese and Japanese), reading aloud and citation terms (CSL locales: “Hrsg.”, “trad.”) follow it; Arabic, Hebrew, Persian and Urdu run right to left. Word, web and e-book exports carry the language and direction. **Mark → Language of this passage** marks a quotation or name in another language.
- **Transliteration** (Mark → Transliterate…): Russian (ALA-LC, BGN/PCGN, simple), Ukrainian (national, ALA-LC), Bulgarian, Serbian, modern Greek (ELOT 743), ancient Greek and Arabic (ALA-LC).
- **Special characters** (⌘/Ctrl Alt O): a palette that stays open, with accented letters, polytonic Greek, Cyrillic, transliteration marks, punctuation and symbols.
- **Translation notes**: a note kind holding the original, its language and transliteration, and the translator; inserted with the original in the note, in brackets, in the text, or not at all, with “My translation.” or “Trans. X.” added.
- **Translation in the research journal**: languages, transliteration system, how notes are inserted, and a **glossary** of terms and renderings, with renderings decided against flagged in the draft (Outline → Glossary, with Replace). **Note on translation** writes the front-matter note; the glossary exports as a document or CSV.
- **Translation workspace** (Research desk → Translate): the original split into paragraph or sentence segments, translated beside it with transliteration and glossary checks as you type; ⌘/Ctrl Enter marks a segment done; join segments, filter to what’s left, make a note from a segment, and finish as a document, side by side, or CSV.
- **Search inside sources** (Sources → Search inside sources): the full text of linked PDFs, archive photo transcriptions, transcripts and abstracts, ignoring case and accents; a hit opens the PDF at its page, the photo or the transcript. PDF text is kept in the browser, not the project file.
- **Offline OCR**: **Read the text** on an archive photo fills its transcription, and **Read text** in the PDF reader reads a scanned PDF’s pages so they can be searched and quoted. Tesseract runs in the browser; nothing is sent anywhere.
- **My library** (Sources → My library): sources and their notes kept in this browser for use in every project, matched by DOI, ISBN or title, year and author; export and import the shelf as a file.
- **Submissions** (Project home, or the command search): outlet, editor, pitch or piece, date sent, status, fee, follow-up and notes; follow-ups go on the calendar and in the .ics export; CSV export.
- **Review round-trip**: Export → For a reviewer makes one web page anyone can comment on and suggest changes to in a browser; Export → Import a review puts their comments in the margin and their changes in as suggestions under their name, located by context so they land correctly after further edits, with a draft saved first and unplaced notes listed.

### Changed
- The page’s content security policy allows WebAssembly (`'wasm-unsafe-eval'`), which the offline text reader needs. The addresses it may connect to are unchanged.
- The file is larger (about 22 MB) because it carries the text reader and its English model, and 24 citation locales.
- Margin comments show their author when it isn’t you.

## [2.6.3] — 2026-11-26

### Fixed
- The Notes tab’s new row of buttons (Scratch pad, Templates…, Trash) overflowed the sidebar, cutting off Trash. **From a template…** is now **Templates…**, and the row wraps if it has to.

## [2.6.2] — 2026-11-25

### Added
- **Calendar** on Project home: each day shaded by the words written (darkest when the daily goal is met), with marks for calendar items, deadlines (documents, the project, review keys) and journal entries. Choose a day for its details; arrow keys move between days. **+ Add to the calendar** records archive or library visits, interviews, meetings, deadlines and other items, with an optional time and notes. **Export .ics** saves them with document and project deadlines for Google Calendar, Apple Calendar or Outlook.
- **Scratch pad** (⌘/Ctrl Alt N, or Notes → Scratch pad), kept with the project. **Make a note** from the passage at the cursor or the selection, **Split into notes** at blank lines or `---`, or send a passage **to the journal**; `#tags` become note tags and `>` passages become quotation notes. Converted text leaves the pad, with Undo. The pad can be dragged and remembers where.
- **Note trash**: deleting a note (or cards on the board) moves it to the trash, with Undo; Notes → Trash restores notes for 30 days.
- **Copy citation** on a source: its citation and bibliography entry in any style, with an optional page, copied with italics.
- **Note templates** (Notes → From a template…): interview log, archive visit, source summary, field notes, meeting notes; **Save as template** on any note adds your own, in every project.
- **Recent items** (⌘/Ctrl E): the documents, notes and sources opened most recently, filterable.
- **From your notes** on Project home: a note untouched for a month, a different one each day.

### Changed
- Deleting a note no longer asks first: it goes to the trash, with Undo.
- The shortcut sheet has a Notes group.

## [2.6.1] — 2026-11-25

### Added
- **Draft a literature review** from the literature grid (research desk, Templates, Export → Other formats, or the command search): a new document with an introduction, a section for each theme or research question holding every source’s summary as a cited sentence, a prompt to compare them, the sources with notes but no summary and those silent on the theme, then *Gaps and open questions* and *What this review sets up* (where the *How I’ll use it* column goes). Citations sit after the full stop in notes styles and before it in author-date styles; the prompts are highlighted.
- **Literature review** in Plan → Templates: question and scope, themes with agreements, disagreements and key studies, gaps, and what the review sets up.

### Changed
- The literature grid’s **Make a document** is now **Grid as a document**, beside **Draft a literature review**.

## [2.6.0] — 2026-11-25

### Added
- **Research guide** in the journal, for newcomers finding their way and for anyone who doesn’t want to skip a step. **Stages**: for each of the twelve research-process stages, what to do, an example, what to watch for and when it’s done, with **Write about this**. **Checklists** (ticks saved with the project): verifying sources; quotes, numbers and names; ethics, consent and safety; data, files and backups; before you submit; open-source verification. **Methods**: short practical guides to the eight methods in Start from a method. **Glossary**: about sixty research terms, cross-referenced. Text in `data/guide.txt`, embedded and read when first opened.
- **Close to your notes** (Outline): sentences that repeat seven or more words of a quote note (nine of a paraphrase or summary note) without quotation marks. **Add quotation marks** quotes the passage and cites the note’s source; **Compare** shows both with the shared words marked. Idea notes are never flagged.
- **Highlights in the PDF.** Quote and paraphrase notes made in the reader (and in Take notes) keep where they were on the page, and show as highlights with a margin marker that opens the note.
- **Literature grid** (research desk): sources against questions and themes, with your summary in each cell and the notes tagged with the column (or linked to its research question) beneath. Make a document (each source cited) or download CSV.
- **Codes** for qualitative coding: a codebook with definitions; **Mark → Code passage…** (K) on documents; codes on notes. The research desk lists everything under a code, counts codes by document and source, shows codes that turn up together, and exports the codebook (Markdown), coded excerpts (CSV) or a document.
- **Archive photos**: photos from an archive visit, filed by box, folder and item, transcribed beside the image, with quote notes that cite the box and folder. Images stay in the browser, resized to 2,400 pixels; transcriptions and a SHA-256 fingerprint of each original are in the project.
- **Sources**: a reading list (To read, Reading, Read, and Read this first) with filters and a place on Project home; **Check for retractions** through Crossref (retractions, withdrawals, expressions of concern, corrections; only DOIs are sent); **Find duplicates** and merge, moving every citation, note, photo and grid cell; **Evidence files**, SHA-256 fingerprints with capture details and a check of any copy against them (PDFs linked to a source are fingerprinted automatically).
- **Pseudonyms and consent** in Names & spellings: a pseudonym and other forms of the name, replaced in every export while the project keeps the real names; and each person’s consent, with people named in the draft whose consent is pending, declined or withdrawn flagged in the Outline.
- A polish pass on the interface: sidebar tabs with their counts on the icon, research desk tabs in one scrolling row, roomier goal fields on Project home, the same header, body and footer in every dialog, and one focus ring. New features use the theme’s colors, in light and dark.

### Also added
- **A wiki** with in-depth pages on getting started, saving and privacy, citations, sources, notes and the board, reading PDFs, the research journal, Socrates, the Oracle, checking the draft and exporting. The pages live in `docs/wiki/` and a workflow (`wiki.yml`) publishes them to the GitHub wiki on every push. `tools/guide/wiki_shots.py` remakes their screenshots from the thesis example, and a new test suite (t45) checks the links, the pictures, the sidebar and that every section of Help has a page or is on the list still to write.
- **Proofread in the toolbar’s ⋯ menu**, as well as F7 and the command search.

### Fixed
- Help said Proofread was under “Tools” and the abstract under “Document setup”; they’re in the toolbar’s ⋯ menu and Page setup.
- The lock dialog shared its ids with Check links, so **Lock project** on a locked project opened Check links instead.

## [2.5.1] — 2026-11-25

### Added
- **Research process prompts in the journal.** Above the log, twelve stages of the research process, after a research-process worksheet used in teaching: topic, first results, narrowed topic, research question, keywords and search phrases, leads and trends, notes on a source, working title, thesis, outline (introduction, three or four points with evidence, conclusion), Draft 0 (the skeleton draft) and peer feedback (peer, feedback, what I’ll change). Each starts the entry with its question, sets the kind of entry (idea, found, decided, question, did) and tags it with its stage; a tick marks the stages with an entry. **Notes on a source** asks which source, puts in its full citation in the document’s style (APA if the document uses APA) and links the entry to the source.

## [2.5.0] — 2026-11-25

### Added
- **Proofread** (F7, or Tools): the errors a browser’s spell checker misses or doesn’t explain, in the document you’re in. About 400 common misspellings (data/proofread.txt, including the military and political vocabulary of this kind of writing: *battalion*, *bureaucracy*, *lieutenant*, *maneuver*, *sovereignty*, *surveillance*); mixed-up words only in the places they’re almost always wrong (“would of”, “more then”, “its not”, “your welcome”, “their is”, “to loose”, “an affect on”, “who’s own”; *calvary* when horse soldiers are nearby); twenty garbled stock phrases (“for all intensive purposes”, “free reign”, “tow the line”); *a* and *an* by the sound of the next word (an honest, a unit, a European, an FBI); doubled words; spaces before punctuation and missing after; two spaces; doubled punctuation; a lower-case letter after a full stop (but not after e.g., i.e., et al., p. and other abbreviations); a lone “i”; brackets and quotation marks that never close. Each finding shows its sentence, with **Fix**, **Show** and **Ignore** (kept in the project, as `proofIgnore`); **Fix all spellings** does the spellings at once. Fixes keep the formatting around them. Citations, notes and maths are skipped. No grammar engine and nothing online.
- **Abstract and keywords** (Export menu, Document setup, or Tools): a form that builds the abstract a part at a time, with parts for a research article (background, aim, method, findings, conclusion), an essay or chapter (context, question, argument, evidence, contribution) or a report (purpose, scope, findings, recommendations), or written whole. **Suggest from the draft** fills empty parts with the draft’s own sentences that sound like each part; the parts join into the abstract until you edit it; the count turns red over the word limit. **Suggest keywords** offers the names and terms this document uses more than the rest of the project (words and two-word phrases weighted against the project, recorded names, your sources’ authors, threads used in the document), never everyday words. Kept with the document (`meta.abstract`). With **Include** on, it goes under the title in Word (set apart and justified), PDF, the web page, ePub, Markdown, the Pandoc package (`abstract:` and `keywords:` in the front matter), the archive and LaTeX (an `abstract` environment).
- **Read and take notes**: **Take notes** in the PDF reader sets the writing aside and puts a note pad beside the PDF. Notes save with Ctrl+Enter to the PDF’s source (one is made from the PDF if it isn’t linked yet), with the printed page filled in from where you are in the PDF, the kind of note and tags (which stay for the next note). A passage selected in the PDF goes into the pad as a quote, with its page, to comment on before saving. The pad lists the source’s notes in page order; click one to edit it in place, or its page to go there. On a narrow screen the PDF sits above the pad.

## [2.4.0] — 2026-11-25

### Added
- **Examine a claim** (Socrates): the Socratic method as a short dialogue. Socrates finds the phrase your claim turns on (one your project uses, or what the claim says after its verb) and asks what you mean by it; sets a passage from your own drafts or notes against it (one close in words with a turn of contrast in it, found by the project search below); asks you to mend the claim; asks one last question that suits a claim; and shows the before and after, with **Save to the journal** (an idea entry tagged socrates, linked to the note it was tested against), **Copy the claim** and **Examine another**. Say **examine:** and a claim to the Oracle to start one there.
- **A search of your project by weight of words** (BM25), used by both: paragraphs, notes and sources, words weighted by how rare they are in the project, with word endings removed. It is built in the browser when needed and thrown away; nothing is saved.
- The Oracle points out a note or source close to what you’re saying, at most every few turns, and when you name a topic says how many paragraphs about it have no citation yet, with a button to the first.
- **Picking up where you left off.** If you saved a conversation with the Oracle to the journal on an earlier day, it opens with what you were deciding, stuck on or meaning to do (“You said: ‘I can’t decide how to open the chapter.’ Have you decided?”), or the topic. It reads only saved journal entries.

### Changed
- The Oracle understands more phrasing: word endings (contradiction, contradicting, contradicts), one-letter typos in the words it knows (“frustated”), unless your own project uses the word as typed; “not”, “never” and “don’t” before a feeling or before agreeing; and long messages, answered at their most telling sentence, with the next most telling kept to come back to.
- Both speak with more variety: a line in the Oracle’s script can offer choices as {one|two|three}, and Socrates now says a line of his own above the questions, ironic and suited to what you selected, and speaks in his own voice in the dialogue.

## [2.3.0] — 2026-11-25

### Changed
- **The Oracle talks more like a person and less like a form.** Still no AI and nothing online: the additions are about 9 KB of patterns and replies.
  - It remembers what it just asked, so a short answer (“yes”, “no”, “maybe”, “hmm”, “fair enough”) is answered against that question, and an either-or question answered “yes” gets “Yes to which?”.
  - It answers when you talk about the talk: thanks, praise, “what do you think?” (it reads back what you’ve said and asks which you’d put your name to), “why do you keep asking questions?”, “are you an AI?”, and “you’re useless” (with a way out to the check-in, open questions or Socrates).
  - It acknowledges how you say you feel (tired, frustrated, worried, overwhelmed, discouraged, excited, bored) before asking anything, and knows when it’s late.
  - It notices when you repeat yourself, and asks what won’t let go.
  - It knows your sources’ authors by name: “Lee says the army was a moving city” gets “Does Lee say that in so many words? If so, note the page,” with a button to open the source; “I agree with Lee” asks who would push back.
  - Once in a long talk, or when you say “recap”, it reads back the claims you’ve made; after a long session it offers to save the conversation to the journal.
  - New script groups for advisers, editors and reviewers, things you found, distrust, sources that contradict each other, and what you’re working on; “maybe” no longer gets a lecture on probability (that’s kept for “reportedly”, “allegedly” and the like).
  - It no longer drops a passing word into a question (“Could don’t be deliberately misleading?”): a topic has to be a quotation, a name, or something your project treats as a subject. It no longer repeats a reply it gave in the last few turns.
- **Socrates fits the question to the selection and the project.**
  - It tells a person from a place or an event by how you write about the name (“Xenophon says…”, “at Cunaxa”) and by your sources’ authors, and 42 stems that suit only a person, only a non-person or only a claim are now tagged, so a battle no longer gets “What did ___ want?” and a person no longer gets “What if ___ had not happened?”.
  - 22 new stems name parts of your project: one of your sources’ authors (one who writes about the selection, when one does), the document you’re in, or a thread (“How would Lee explain ___? Where would we part ways?”). 364 stems in all.
  - A long claim is quoted by its opening words, so the question still reads as one. With nothing selected, it deals questions that stand on their own instead of ones with empty blanks.
  - The kinds of question you use come up a little more often.
- Names & spellings: an entry marked as an organization now counts as a person or group for Socrates, and a place as a place.

## [2.2.0] — 2026-11-24

### Added
- **The Oracle**: a conversation partner beside the writing, in the manner of Joseph Weizenbaum’s ELIZA (MIT, 1964–66). No AI and nothing online: a script of ranked keywords and sentence patterns (`data/oracle.txt`, 9 KB) turns what you say into questions, with contractions rewritten, your words turned around (*my* → *your*), replies used in turn so it doesn’t repeat itself, and a short memory of what you said to raise later. Plain words with a Delphic touch. It opens from the Research tab, the split view’s new **The Oracle** tab, or the command palette.
  - **Answers from your project**: “what have I written about…” counts and quotes your paragraphs, notes and sources, with buttons to open them and **Everything about**; when you mention something you have notes on, it says so.
  - **Counts and status**: claims that need a source, contested claims, sources rated D–F, the word goal and pace, open questions, review keys due, TKs and flags, next steps, and plain counts.
  - **Acts on the conversation**: “note: …”, “question: …”, “hypothesis: …”, “log: …”, “next step: …”, “note that …”, or “save that as a question”, each with **Undo**.
  - **Argues the other side** of a claim, with Socrates’ counter-questions and any notes, contested claims and evidence you filed against it, until you say “stop”.
  - **Daily check-in**: the first visit each day (or “check in”) lists review keys due, next steps, open questions, TKs and the word pace; “done for today” asks what you did, logs it, and signs off with one of the maxims carved at Delphi, chosen to fit the conversation.
  - **Consult on a passage**: select text and choose **Mark → Consult the Oracle** (Ctrl/Cmd+Alt+G, then O). It reads the passage back with questions about missing citations, numbers, hedges, absolutes, causal claims, unexplained acronyms and claims you marked.
  - **Nudges**: after three “not sure”s it points to something concrete (a TK, a review key, a next step, an unused note); when you keep circling a subject it offers everything you have on it.
  - Conversations are forgotten unless you press **Save to journal**, which files the exchange as a dated entry.

## [2.1.0] — 2026-11-24

### Added
- **Socrates**, beside **+ Question** in the Research tab (and **Mark → Ask Socrates**, Ctrl/Cmd+Alt+G then S, the question dialog, the research desk and the command palette): questions to start from when you’re working alone and not sure what to ask. It deals three at a time from 342 question stems in 19 kinds: meaning, evidence, assumptions, alternatives, implications, perspectives, sources and provenance, causation, time, numbers, comparison, counterfactuals, intelligence analysis, journalism, the argument, the reader, your own blind spots, questions about the question, and being stuck. Select a word, a claim, a name, a number or a citation first and the questions are about it, with a claim set in quotation marks; the kind of writing chosen for the project leans the deal (an intelligence brief toward analysis, an investigation toward journalism). **Shuffle**, **Another like this** and a picker for one kind; **Use this question** opens it in the question dialog, linked to the passage, with any remaining blank selected to type over. No AI and nothing online: the stems are 23 KB of text in the file.
- **Export → Archive**: the whole project as plain files in one zip, readable decades from now without Anabasis. Every document as Markdown in its own folder with its figures, Pandoc-style citations and footnotes; every note as its own Markdown file with its title, kind, tags and source key at the top; the sources as BibTeX and CSL-JSON with the same keys; the research memo; the project file; and a README saying what is where and how to turn a document into Word with Pandoc.

### Changed
- The README and quick start point to the hosted copy at zerohistory.net/anabasis. The old address keeps working.

## [2.0.0] — 2026-11-24

The release to hand to people who have never heard of Anabasis: co-writing without a server, an interface organized around what it has become, and a promise that the file format holds.

### Added
- **Co-writing and review without a server.** Export → **Send a copy** saves a copy of the project for a collaborator, with a note they see when they open it, and keeps a record of what was sent. Export → **Take changes back** compares their returned file with what you sent and with what you’ve written since (a three-way merge). Their edits arrive as suggestions under their name, word by word inside paragraphs, with paragraphs they added or cut marked whole; their margin notes, notes, sources, images and new documents are added; where you both changed the same paragraph you see the two side by side and choose to keep yours, take theirs as suggestions, or keep both. A safety copy of each changed document goes into Drafts first, and the next exchange compares from what came back. A file that wasn’t sent from the project can still be compared, every difference shown as a suggestion.
- **Help → Where things are**: a map of the interface at the top of Help, and a section on co-writing.

### Changed
- **One Insert menu** (the plus in the toolbar) for everything that goes into the page: image, chart, map, timeline, relationship map, table, equation, cross-reference, index entry, list of figures and tables, list of abbreviations. The toolbar keeps what you do while writing.
- **Export is grouped** by purpose: share and print; review, co-write and submit; other formats; the project file.
- **Sources → Tools** holds the source audit, link check and permissions log.
- **Sidebar tabs have icons**, each in its tab’s color, as signposts.
- The tour and the sample document point to the new places.
- Comparing two versions of a collection ignores the order of fields, so pop-out windows and co-writing only see real changes.

### File format
- Format 2 is frozen for 2.x, with a written compatibility promise (docs/file-format.md). New optional fields: `collab` and `copyOf`, and the `sgb` class on wholly added or removed paragraphs.

## [1.9.0] — 2026-11-24

### Added
- **Cross-references.** A toolbar button (and Ctrl+Alt+R) inserts a reference to a figure, table, numbered equation, heading or another document, as “Figure 3”, “figure 3” or “3” (“Chapter 4” or its title for a document). References renumber as you write, turn red if their target is deleted, and show where they point when clicked, with Go there. Every export numbers for itself, so references in a compiled manuscript follow the book’s numbering. Word gets links to bookmarks on the caption, equation number or heading; PDF, web pages and EPUB get links (across EPUB sections too); LaTeX gets `\ref`/`\eqref` with `\label`s; Markdown and Pandoc get the words.
- **Credits and permissions.** Figures (Credit & permission… when you click one) and tables (Credit… on the table toolbar) take a credit line, a permission status, whom to ask and private notes. The credit line ends the caption in every export and shows after it on screen; status and notes never leave the project. The **Permissions log** (Sources tab) lists every figure and table with what’s still to clear, plus quotations by source, as a spreadsheet (CSV) or a document.
- **Check links** (Sources tab) asks the Internet Archive’s Wayback Machine about each web source: its latest saved copy and whether the page was there, moved or gone at that visit. Keep the saved copies with their sources, cite the archived address for pages that are gone, ask the Wayback Machine to save a page now, and fill in missing accessed dates from the day each source was added. Only the addresses are sent, and only when asked (archive.org is added to the allowed connections).
- **PDF for reviewers**: every line numbered, restarting on each page; a wide outer margin; “Review copy” and the date at the top.
- **Word in manuscript format**: Times New Roman 12, double-spaced, one-inch margins, indented paragraphs, # section breaks, “Surname / Short title / page” on every page after the first, and a first page with name, contact details, rounded word count, title and byline. Your details are kept in this browser, not the project. Also a Compile manuscript output.

### Fixed
- LaTeX and Pandoc packages no longer make the browser try to load their renamed image files while building.

## [1.8.0] — 2026-11-24

### Added
- **Equations.** Σ in the toolbar (also Ctrl+Alt+E, or Alt+= as in Word) opens an equation box: type TeX, add common pieces with a click, and see a live preview that points out a missing brace or an unknown command. An equation goes in the sentence or on its own line, centred, and numbered (1), (2)… at the right margin if you like; numbers follow the order as you edit. Click an equation to change it, switch it between the two, or remove it. Selected TeX, with or without its dollars, fills the box, and **Turn TeX in $…$ and $$…$$ into equations** converts a whole document (amounts like “$5 and $10” are left alone).
- **Word equations, both ways.** Word export writes real Office Math (fractions, roots, sums and integrals with limits, brackets, matrices, aligned rows, accents, functions and limits), editable in Word’s equation editor, with numbered equations numbered at the right margin. Word import turns Word equations back into TeX, so a document can make the round trip; a paragraph holding just an equation (and its number) comes back as a display equation.
- **Every other export.** PDF, web page and EPUB draw equations as SVG, labelled for screen readers; LaTeX gets `\( \)`, `equation` and `\[ \]` with amsmath; Markdown and Pandoc get `$…$` and `$$…$$`; Substack gets the TeX in dollars for its own equation block.
- MathJax 3.2.2 (Apache-2.0) is built in and loads only when a document has an equation; nothing is fetched. Its link and file-loading commands are turned off.

### Changed
- Display equations don’t count toward the word count, and Listen says “equation” rather than reading TeX aloud.

## [1.7.1] — 2026-11-24

### Added
- **Data in the writing.** On a dashboard, **Insert** on a table tile puts it in the document as a real table (sorted and with the columns the tile shows), titled and with a source line, numbered with the other tables and exported to Word and PDF like any table. **Insert as table** in the Data view does the same for a whole dataset (up to 300 rows). **Insert** on a number tile drops its value into the sentence at the caret, as one piece, with **Cite the source** a click away.
- **Kept in step with the data.** Figures, tables and numbers taken from a dataset remember it. **Update from data** (command palette; **Update the writing** in the Data view; the table toolbar for one table) redraws them in every document, open or not, and updates their source lines; a caption you rewrote is left alone. Replacing a dataset’s data offers to update the writing straight away, and deleting one says how much of the writing will keep its last values.
- Linked tables and figures are marked on screen (never in print or exports). Click a linked number to see where it comes from; **Unlink** on a number or table keeps it as it is and stops it following the data. Editing a linked figure by hand unlinks it, and says so.

### Changed
- Inserting a chart, map or timeline tile now puts it at the caret rather than at the end of the document.


### Added
- **Beside the writing**: notes, sources, the research desk or another document (read only) in a panel next to the page. ⌘/Ctrl \ opens and closes it; drag to resize, swap sides (⌘/Ctrl Shift \), widen it for a while, and F6 moves between it and the writing. On phones it fills the screen with a switch back to the writing.
- **Pop-out windows**: any of those panels in a window of its own, for a second screen. Edits in either window reach the other within a moment, including changes made in both at once; actions that change the draft are done by the main window, which is the one that saves.
- **Data and dashboards** (research desk → Data): datasets from CSV or TSV files, pasted tables or document tables, each with a source; dashboards of number, chart, map, timeline, table, text, image and video tiles, with a tile editor and live preview, sizes, drag to reorder, preview mode, insert as figure, and export as one standalone web page with sources and CSV downloads.
- **Charts**: scatter and bubble, histogram (with the median marked), heatmap, and shaded maps of countries (world or a region), US states (names or postal codes) and the regions of about 25 countries. Diverging colors when values cross zero.
- **Source types**: primary, secondary or tertiary on each source, inherited by its notes (which can override it), with badges and filters, a bibliography grouped by type (Page setup), and a claims-register flag for claims cited only to tertiary sources.

## [1.6.0] — 2026-11-23

### Added
- **What’s new**: a short list of changes after each update, shown once, and any time from Help.
- **Send feedback** (Help and the command palette): a report with the version, browser, device and window size filled in, never anything from the project. Open it as a GitHub issue, or copy it into an email.
- **Check for a newer version**: from Help any time, or once a week if you switch it on in Settings (downloaded copies; off by default). It asks GitHub for the latest release number and nothing else.
- **The writing page on this screen** (Settings): text size, typeface (book serif, easy-reading sans, typewriter) and line spacing. Screen only: PDF, Word and print follow Page setup.

### Changed
- A lighter look: hairlines in place of heavy rules and frames, soft shadows, rounder cards and dialogs, plain-text New, Open and Export in the top bar, and a quiet row of sidebar tools (Plan, Compile, Templates, Import Word, Relationships) in place of six boxed buttons.
- Line spacing on screen is comfortable (at most 1.7) unless you choose As in Page setup; a double-spaced manuscript still exports double-spaced.
- The tour is up to date: 55 citation styles, marks, the research desk and journal, and working with editors.

## [1.5.0] — 2026-11-23

### Added
- **Pick up on another device.** The GitHub dialog’s **Open a project…** (and **From GitHub…** on Project home) lists every project backed up to the repository and opens the newest backup. When a newer backup of the open project turns up from another device, a notice offers to open it, checked when the app starts, when a project opens and when you come back to the tab.
- **This week**, a weekly review in the Journal: words written each day, log entries, searches, sources, notes and checked claims, hypothesis changes, questions answered, review keys coming due. Step back through earlier weeks; **Week summary** makes a document.
- **Next steps**: a new kind of log entry with a box to tick. Open ones show in This week, the Research tab and the research memo.
- **Research design templates**: prompts for eight methods (archival, interviews, open-source investigation, document analysis, case studies, data analysis, literature review, investigative reporting), filled into empty fields or added below.
- **Getting-started tips**: a short card on an empty document for the kind of writing, eleven kinds in all, also listed in Help. Off in Settings.

### Changed
- The fact-check sheet records who checked each claim and when, lists the page or other location of each citation, and can be made as a document in the project. The claims CSV includes the checker.
- Backing up to GitHub over a newer backup from another device now asks first; automatic backups skip it and show the notice instead.
- The thesis and investigation examples include a next step.
- Build and publishing workflows moved to current GitHub Actions (Node 24), and publishing to GitHub Pages retries once if GitHub can’t find the upload.

## [1.4.0] — 2026-11-23

### Added
- **Research journal**, a new Journal view on the research desk (and **＋ Today’s entry** in the Research tab):
  - **Research design**: purpose, research questions (shared with Plan and the Questions tab), methods, sources and data, scope and limitations, ethics and milestones.
  - **Hypotheses**: each with a status (untested, supported, mixed evidence, weakened, refuted), the question it answers, your reasoning, and the claims, notes and sources that support or challenge it. Every change of status asks what changed and is dated in the hypothesis’s history.
  - **Research log**: dated entries (did, found, decided, dead end, idea, question) with tags and links to claims, notes, sources and questions; filter by kind or tag, or search. Status changes and answered questions are recorded on their own.
  - **Search log**: where you searched, the terms and filters, results and how many you kept, with CSV download.
  - **Research memo** and **Methods appendix**: documents made from the journal, the appendix as back matter.
- The thesis and investigation examples include a filled-in journal.
- Everything about… searches the journal; journal deletions can be undone; new palette commands for each part.

## [1.3.0] — 2026-11-23

### Added
- **55 citation styles**, grouped by field in the style menu: Chicago 17th and 18th (with ibid., archives cited place first, or an annotated bibliography), MLA with notes, MHRA, New Hart’s Rules, Oxford, SBL, APA 6th and annotated, APSA, AJPS, ISA, ASA, AAA, four Harvard variants, OSCOLA, Bluebook, AMA, NLM/Vancouver, CSE, Nature, Science, Cell, The Lancet, BMJ, ACS, RSC, APS, AIP, AGU, Springer, Elsevier, IEEE, ASCE and ISO 690.
- **Export references** (Sources → Export…) as BibTeX/BibLaTeX, RIS or CSL-JSON, for all sources or only those cited in the open document. Each source gets a stable, readable key (`tuchman1962guns`).
- **Pandoc / Quarto package** and **LaTeX package** exports: the document with citations as keys (`[@key, p. 12]` or `\autocite`), its bibliography, the citation style and its images, zipped with a README.
- **Suggest mode**: typing and deleting become suggestions signed with your name, to accept or reject one at a time or all at once, with undo. Word exports keep them as tracked changes; **Word import** brings tracked changes back as suggestions and Word comments as margin notes on the same words.
- **Example projects**: a thesis chapter, a long-form article, a white paper, a book proposal and an investigative piece, each with sources, notes, a plan, threads, claims, review keys and questions (New → Or open a finished example).
- **Listen**: read the draft aloud from the cursor with the system’s voices, highlighting each sentence; pause, skip, speed and voice; note numbers and citations read only if you want them.
- **Your name** in Settings, used on suggestions and new margin notes.

### Changed
- The size budget is now 25 MB (the app is about 10 MB).
- Sources as CSL-JSON now use the same readable keys as the BibTeX export.

## [1.2.0] — 2026-11-23

### Added
- **Works on any screen.** The top bar, the document bar and the toolbar now adapt to the window: buttons that don’t fit move into a **⋯** menu at the end of their bar, in order of how often they’re needed, so every tool stays one tap away. Drafts, Record and Page setup, which were hidden on small screens before, are now always reachable.
- **Phones and tablets.** The sidebar is a drawer that a tap beside it closes, the page fills the screen, dialogs open full screen, touch targets are larger, and text fields no longer make iPhone zoom in.
- **Install on iPhone, iPad and Android.** The hosted copy on GitHub Pages can be added to the Home Screen (or installed from the browser menu). It opens full screen and works offline. The downloaded file is unchanged and still needs nothing.
- **Customize the toolbar.** Hide the buttons you don’t use (they wait in the ⋯ menu, and their shortcuts keep working), or keep **Essentials only**.
- **Keyboard shortcuts sheet.** Press **?** when you’re not typing, or Ctrl/⌘+/.
- **Undo for research marks.** Marking, unmarking and deleting a thread or question can be undone with Ctrl/⌘+Z, Redo with Ctrl/⌘+Shift+Z, or **Undo** in the message that appears.
- **Typewriter scrolling and paragraph dimming outside focus mode.** Turn them on from the toolbar’s ⋯ menu, or choose in Settings whether they apply in focus mode only or always. Research marks can be hidden in focus mode.
- **☰ puts the sidebar away** on a wide screen too, for more room on the page.

### Changed
- **A refined map-sheet look.** One set of line icons replaces the mixed text symbols and emoji in the toolbar, document bar and sidebar; menus and popovers are framed like a map legend; the contour backdrop is quieter; empty lists and views show a small map vignette with what to do next; messages look like map labels and can carry an action.
- The document bar shows icons alone when space is short, with the names in tooltips and the ⋯ menu.
- Claim and question marks are drawn as lines under the text rather than as underlining, so the Underline and Strikethrough buttons no longer light up inside a marked claim.

## [1.1.0] — 2026-11-23

### Added
- **Research marks.** Select a passage and use **Mark** in the toolbar (or Ctrl/Cmd+Alt+G, then a letter). Marks can run across paragraphs and around citations, overlap, and travel with the text when you cut and paste. Click a marked passage to see and change its marks. They are saved with the draft and left out of every export.
  - **Threads** (T): named, colored highlights that follow a theme, argument or person through the whole piece. Step through a thread from the Research tab, read it straight through in manuscript order, or turn it into a working document.
  - **Claims** (C): a claims register. Anabasis finds the citations inside a claim or right after it and flags claims with no source, claims resting only on sources rated D–E or 4–5, and supported claims edited since they were checked. Statuses: not checked, supported, needs a source, contested, cut. Export a printable **fact-check sheet** with full citations, or a CSV.
  - **Review keys** (R): a passage to come back to, with a reason and a due date. Due keys appear in the Research tab and on Project home; mark them done or snooze them a week.
  - **Questions** (Q): link passages to open research questions (shared with Plan), and record what you’ve found.
- A **Research** tab in the sidebar: threads, the current document’s claims, what’s due for review, and open questions.
- The **research desk**: threads read through, the claims register, an **evidence grid** of claims against sources with each source’s rating, review keys by due date, questions, and **Everything about…**, which gathers every paragraph, note, source and marked passage that mentions a name or term, including its other spellings from Names & spellings, and can make a dossier document from the results.
- Project home lists claims that need checking among the loose ends, and a **Due for review** card.
- File format: new top-level `threads`, `claims` and `reviewKeys`, and `span.rm` marks in document HTML (see docs/file-format.md). Older versions of Anabasis open these files and keep the marks as plain text spans.

## [1.0.4] — 2026-11-23

### Fixed
- Typing in the source form no longer freezes the page. Each pause used to rebuild the citation formatter, redraw every source and reformat the whole document (about two seconds on a large project). Now the formatter is reused, only the edited row and the preview are redrawn, and the document’s notes update a moment after you stop typing, and only if it cites that source.
- Searching sources and notes, and find-in-all-documents, stay responsive on large projects (one pass to count citations, documents read once per search session, debounced lists).
- Returning to a chapter, or exporting it, reuses its formatted citations when nothing has changed.

### Added
- A typing-latency test (t28) that types in every field of a 120,000-word project and fails if the page freezes for more than a quarter of a second.

## [1.0.3] — 2026-11-23

### Added
- **Note text** in the citation window: your own words after a citation, in the same footnote or endnote. In author-date styles (APA, MLA, Chicago author-date) the parenthetical stays in the text and the note text becomes a numbered footnote. Carried through PDF, Word, ePub, HTML, Markdown and Substack exports, and the OSINT Style Guide.

## [1.0.2] — 2026-11-23

### Added
- An illustrated quick start, docs/quick-start.md, linked from the README and from Help. Its screenshots are regenerated by tools/guide/quickstart.py.

### Fixed
- The Outline checks now refresh after Anabasis itself changes the text (inserting a note or a citation), not only after typing.
- House style now checks paragraphs inside block quotes.
- Inserting a quotation that contains quotation marks no longer drops the last one; inner marks become single quotes.

## [1.0.1] — 2026-11-22

### Added
- An epigraph from Xenophon’s *Anabasis* at the top of Help.

## [1.0.0] — 2026-11-22

The first public release.

### Look
- The map-sheet design: the workspace is framed like a printed survey map, with neatlines around the desk, a legend of colored keys for Docs, Notes, Sources and Outline, and Alegreya for project names, headings and dialog titles.

### Writing and citing
- Word processor with headings, lists, tables, footnotes, figures, margin notes, focus mode, freewriting sprints and a revision lens.
- Citations in Chicago 18th (notes and bibliography, shortened notes, author-date), APA 7, MLA 9 and the OSINT Style Guide, through citeproc-js. Notes, *Ibid.* and the bibliography rebuild as you write.
- Sources by DOI, ISBN or web address, from BibTeX and RIS, or by hand, with Admiralty reliability ratings.
- Binder of documents and parts, manuscript compile, index, front and back matter templates, chronology and annotated bibliography.
- Drafts you name and compare side by side, and checkpoints of the whole project.
- Project home with goals, pace and loose ends, and a planning board for outlining before drafting.

### Research
- Notes board with piles, tags, pins and a timeline view; drag notes into a draft as quotes or paraphrases.
- PDF reader beside the draft, web clipper, Markdown import (Obsidian and similar), Word import with footnotes.
- Interview transcripts from .srt, .vtt, text or Word, turned into timed quote notes.

### Figures
- Charts: columns, bars, stacked, lines, areas, dot plots and small multiples, with event lines and shaded periods.
- Offline maps: countries, provinces for selected countries, rivers and lakes, markers, routes, arrows, hatched areas, scale bar and locator inset.
- Timelines from dated notes and relationship maps from your Names list. Every figure stays editable.

### Checks
- Acronyms, estimative language (ICD 203), corroboration, house style, accessibility, names and spellings, quotes against their notes, and paragraphs without a citation.
- Find and replace across all documents and notes, with a safety copy of each changed document.

### Publishing
- PDF with footnotes (Paged.js), Word (.docx) with real footnotes, ePub, HTML, Markdown and Substack.
- Promo kit: social threads with character counts, Substack subtitle and description, quote cards.
- Video-script mode with run time, A/V tables and a teleprompter.

### Safety and privacy
- One offline HTML file; no account, server or tracking.
- Optional password lock (AES-256-GCM, PBKDF2 600,000 iterations), checked by reading back before every locked save.
- Optional autosave to the project file (Chromium browsers) and backup to a private GitHub repository.
- Project files are versioned (format 2) and migrated on opening. Damaged files are repaired where possible, with a fallback to the browser’s copy. Files from newer versions open as a copy.
- Everything in an opened file is sanitized with DOMPurify, and a content security policy limits network access to citation lookups and GitHub.
- First-run tour and sample project.

[Unreleased]: https://github.com/gmichaelrapp/anabasis/compare/v3.2.1...HEAD
[3.2.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v3.2.1
[3.2.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v3.2.0
[3.1.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v3.1.0
[3.0.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v3.0.1
[3.0.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v3.0.0
[2.12.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.12.0
[2.11.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.11.0
[2.10.2]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.10.2
[2.10.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.10.1
[2.10.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.10.0
[2.9.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.9.0
[2.8.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.8.0
[2.7.3]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.7.3
[2.7.2]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.7.2
[2.7.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.7.1
[2.7.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.7.0
[2.6.3]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.6.3
[2.6.2]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.6.2
[2.6.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.6.1
[2.6.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.6.0
[2.5.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.5.1
[2.5.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.5.0
[2.4.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.4.0
[2.3.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.3.0
[2.2.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.2.0
[2.1.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.1.0
[2.0.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v2.0.0
[1.9.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.9.0
[1.8.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.8.0
[1.7.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.7.1
[1.7.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.7.0
[1.6.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.6.0
[1.5.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.5.0
[1.4.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.4.0
[1.3.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.3.0
[1.2.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.2.0
[1.1.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.1.0
[1.0.4]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.0.4
[1.0.3]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.0.3
[1.0.2]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.0.2
[1.0.1]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.0.1
[1.0.0]: https://github.com/gmichaelrapp/anabasis/releases/tag/v1.0.0
