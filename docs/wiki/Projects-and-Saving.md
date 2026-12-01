Everything in Anabasis belongs to a **project**: its documents, notes, sources, images, plan, research records and settings. This page explains where a project is kept, how saving works in each browser, and the ways to keep a second copy safe.

## One project, two copies

A project lives in two places:

1. **The project file**, a single `.anabasis` file you save wherever you like. This is the real copy. It holds everything, including images and figures, so one file is all you need to move, send or back up. (Projects saved by Anabasis 2.x are `.json` files; they open as before. See [The project file](#the-project-file).)
2. **A working copy in your browser** (IndexedDB). Anabasis writes to it as you type, so closing the tab, a crash or a flat battery doesn’t lose anything. It stays on your computer, and clearing the browser’s site data removes it.

Because the working copy can be lost with the browser’s data, treat the file as the copy that counts. Keep it somewhere that’s backed up: a synced folder (iCloud Drive, OneDrive, Dropbox, Google Drive) or a private GitHub repository.

Anabasis works on one project at a time. To switch, save the one that’s open, then open or start another.

## Saving

Press **Ctrl+S** (**⌘S** on a Mac) or choose **Save** in the top bar.

- **In Chrome, Edge and other Chromium browsers**, the first save asks where to put the file. Later saves write straight back to the same file, and **Recent files** on Project home reopen it in one click.
- **In Firefox and Safari**, each save downloads a fresh copy of the file. Your browser decides where it goes (usually Downloads). Keep the newest one and open that next time.
- **On a phone or tablet**, saving puts the file in Files (or Downloads) each time.

**Save project as…** (Export menu, under *The project file*) saves a copy under a new name, which then becomes the file Anabasis saves to.

### The reminder bar

If you haven’t saved the file for a while (15 minutes by default; change it in Settings), a bar appears at the top to remind you. Your work is already in the browser’s working copy; the reminder is about the file.

### Autosave to the file

In Chrome and Edge you can turn on **Autosave to file** in Settings. After you’ve saved the project once, Anabasis writes to the same file a few seconds after you stop typing. After the browser restarts, it may need one click (**Resume autosave**, in the top bar) before it’s allowed to write again. That’s the browser’s rule, not Anabasis’s.

Keep the file in a synced folder and Autosave to file also merges work from your other devices. See [Working on more than one device](#working-on-more-than-one-device).

### When the file and the browser disagree

If you open a project file and this browser holds newer unsaved work on the same project, Anabasis asks which to use, so you never silently lose the more recent version.

### Two tabs at once

Keep Anabasis open in one tab. If you open it in a second tab, you’ll get a warning, so the two don’t overwrite each other’s working copy.

## Opening a project

Choose **Open** in the top bar and pick a `.anabasis` file (or a `.json` from Anabasis 2.x). In Chrome and Edge, **Recent files** on Project home reopen recent projects without the file picker.

A project file is data, but a file someone sends you could be crafted to smuggle in code. Anabasis cleans every document, draft and note when it opens a file: scripts, event handlers, `javascript:` links, frames, forms and remote images are removed before anything reaches the page. A file from a collaborator is safe to open.

### Every project in this browser

**Projects** (on Project home, or in the command search) shows every project you’ve opened in this browser, with its kind and how many documents, notes and sources it has. Type in its search box to search all of them at once, their documents, notes and sources, with the results grouped by project; a result opens that project at the match. Each project’s index is kept in this browser and nowhere else, and a locked project is never indexed or searched.

## Working on more than one device

### Sync folders

Keep the project file in a folder that Google Drive, iCloud Drive or OneDrive syncs, and turn on **Autosave to file** (Chrome and Edge). Work on the laptop, then on the desktop: when the other device’s save arrives, Anabasis merges it in by itself.

- Both sets of edits are kept, down to the word. If both devices rewrote the same sentence, both versions are kept, outlined, so you choose. A paragraph deleted on one device but edited on the other comes back.
- Anabasis checks for the other device’s save every 15 seconds while the window is in front of you, and again just before every save, so it never writes over work it hasn’t merged.
- **Locked projects merge too.** Every copy of a locked project shares the project’s key, so no password is asked for. A new password, recovery key or passkey set on one device comes along with its save.
- Some files can’t merge this way: a 2.x `.json` file, or a copy that was locked again with a new key. Anabasis then asks what to do instead of saving over the file.

Save on one device and wait for the sync service to bring the file across before you start on the other. Merging handles the overlap if you don’t, but the less there is to merge, the less there is to read over.

### Merge another copy

In Safari and Firefox, or for a copy someone else has been working on, choose **Merge another copy of this project…** in the Export menu (or search for it with Ctrl+K, ⌘K on a Mac), then pick the other `.anabasis` file. It merges the same way: edits from both copies are kept, and sentences both of you rewrote are outlined for you to choose between.

To send a co-writer a copy and take their work back, see **Send a copy for review or co-writing** in [Exporting](Exporting).

### Compact merge records

Each document keeps a record of its edits so copies can merge. Over a long project it grows. **Compact merge records** (command search) starts each document’s record again from the text as it is now, after checking that the text is unchanged to the character. Copies made before compacting can still be opened, but they can’t be merged with this one afterward, so bring any copies from elsewhere in first.

## Keeping more than one copy

### Automatic backups

While you work, Anabasis keeps a copy of the whole project when you start and every half hour after: the last 12, and the first of each day for a week. They stay in this browser, locked if the project is. Find them under **Project checkpoints → Automatic backups** (Export menu), where you can restore or download one. Turn them off there if you don’t want them.

![Project checkpoints, with the automatic backups and the backup folder below them](images/backups.png)

### A backup folder

In Chrome and Edge, **Project checkpoints → Backup folder** sends a dated copy of the project to a folder you pick each time you choose **Save**: a USB drive, an external disk, or a folder another cloud service syncs. The last 10 are kept there. After the browser restarts it may ask permission again the first time.

### Project checkpoints

**Project checkpoints** (Export menu) save a copy of the whole project inside this browser. Use one before a big reorganization or before taking changes back from a co-writer.

- **Compare** a checkpoint with now to see which documents were added, removed or changed, then open any changed document side by side in Drafts.
- **Restore** brings the whole project back to the checkpoint. It saves the current state as a checkpoint first, so restoring can be undone.
- **Download** keeps a checkpoint as a file somewhere else. Checkpoints otherwise live only in this browser.

Checkpoints are for the whole project. For one document, use **Drafts** in the document bar, which saves numbered drafts you can compare paragraph by paragraph.

### GitHub backup

**Back up to GitHub…** (Export menu) commits the project file to a private repository you choose, either when you ask or every time you save. Every backup stays in the repository’s history, and Anabasis can reopen any earlier one.

To set it up you need a GitHub account, a private repository, and a **fine-grained personal access token** limited to that one repository with **Contents: Read and write** permission. Make it on GitHub under Settings → Developer settings.

- Give the token **Only select repositories** with just the backup repository, **Contents: Read and write** and nothing else, and an expiration date (90 days is sensible). If it ever leaks, it reaches only those backups, and only until it expires. Anabasis warns if you use a classic token, which can reach all your repositories.
- The token is kept in memory for the session. If you tick **Remember** while a locked project is open, it’s stored encrypted with that project’s password. Otherwise it’s stored in this browser’s localStorage unencrypted, so anyone who can use your browser profile could read it.
- Anabasis won’t back up to a public repository without asking, and automatic backups never do.
- **Picking up on another device:** enter the same repository and token there, then choose **Open a project…** in the GitHub dialog (or **From GitHub…** on Project home). When a newer backup of the open project turns up from another device, a notice offers to open it.
- Backing up over a newer backup asks first, and automatic backups never do it. Nothing is lost either way, because every backup stays in the history.

### The archive: plain files for the long term

**Archive: everything as plain files (.zip)** (Export menu) saves the whole project as files that don’t need Anabasis to read:

- every document as Markdown, with its figures and Pandoc-style citations;
- every note as its own Markdown file;
- the sources as BibTeX and CSL-JSON;
- the research memo;
- the project file itself;
- and a README explaining what’s where.

It’s the copy to keep for years, or to hand to someone who doesn’t use Anabasis.

## Locking a project

**Lock project with a password…** (Export menu) encrypts the project file and this browser’s working copy. A locked project shows a lock badge in the top bar and asks for the password when it opens.

- Encryption is AES-256-GCM, with a random key of the project’s own. Your password opens that key (it’s stretched with Argon2id, so each guess takes memory and time).
- **Make a recovery key** (lock settings, from the lock badge): 32 letters and digits, shown once, that open the project if you forget the password. Print it or keep it in a password manager. After unlocking with it, Anabasis asks you for a new password.
- **Add a passkey** (lock settings) to unlock with Touch ID, Face ID, Windows Hello or a security key. It works in the installed app or at anabasis.zerohistory.net, where it was added; not in a downloaded copy. It needs a passkey that supports the PRF extension (recent Chrome, Edge and Safari do).
- The password is never stored. **Without the password, the recovery key or a passkey, nobody can open a locked project**, including the author.
- Changing the password keeps the recovery key and passkeys working. To shut out an old password or passkey from copies saved from now on, remove the lock and lock the project again: that makes a new key.
- Projects locked by Anabasis 2.x open with their password and move to the new lock the first time; save to update the file. After that, 2.x can’t open it.
- A locked project is backed up to GitHub locked.
- The PDFs, ePubs and archive photos the project keeps in this browser are encrypted with the project’s key, and open only while the project is unlocked. So are the text read from them for **Search inside sources**, and the project’s checkpoints and backups.
- **What you make from it isn’t locked.** A Word file, a PDF, a web page, Markdown, a copy for a collaborator, a printout, or its sources saved to your library can be read by anyone who has them. Anabasis asks once each session before the first of these. Saving the project itself, its backups and its recovery key never asks: those stay locked.
- Passwords need at least 10 characters, and the commonest ones are refused. A phrase of three or four unrelated words is strong and easy to remember.
- **Stepping away:** after 15 minutes with no typing or clicking, a locked project hides itself and asks for the password again. Choose the time (or never) in the lock settings, or press **Lock now** there to hide it at once.

## Privacy

Anabasis has no account, no server, no analytics and no advertising. Nobody can see what you write in it. It goes online only when you ask it to, and only to these places:

| You choose | Anabasis contacts | What it sends |
|---|---|---|
| Add a source by DOI | doi.org (which may hand off to Crossref or DataCite) | the DOI |
| Add a source by ISBN | openlibrary.org | the ISBN |
| Add a source by web address | Wikipedia’s citation service | the address |
| Check links | the Internet Archive’s Wayback Machine | your web sources’ addresses, one at a time |
| Check for retractions | Crossref (api.crossref.org) | your sources’ DOIs, one at a time |
| Back up to GitHub, or open a backup | api.github.com | your project file and token, to the repository you chose |
| Check for a newer version | api.github.com | only the request for the latest version number |
| Check a copy (Help → About this copy) | api.github.com | only the request for the list of releases; the file you check is fingerprinted on your computer and never sent |

**Work offline** (Settings) turns all of these off at once.

The page’s content security policy blocks every other connection. Images in your documents are stored inside the project, never loaded from the web, and pictures lose their location (GPS) and camera details when you add them. Every web page Anabasis saves carries its own content security policy, so it can’t load anything from the internet either. Socrates, the Oracle, Proofread, Close to your notes, coding and the research guide run entirely in the page. Evidence fingerprints are worked out in the browser; the files are never stored or sent. The full details are in [docs/privacy.md](https://github.com/gmichaelrapp/anabasis/blob/main/docs/privacy.md).

## The project file

A `.anabasis` file is a zip. Inside are:

- the project as a SQLite database, including each document’s merge record;
- every picture as a file of its own, in a `pictures` folder;
- a manifest naming what’s in the package, with a checksum so a damaged file is noticed instead of half-opened;
- and a plain Markdown copy of every document, so the writing can be read without Anabasis: rename the file to `.zip` and open it (pictures there are marked by their alt text).

Documents are stored as HTML, notes as Markdown, and sources as CSL-JSON, the format Zotero and most citation tools use, so your work is never locked in. A locked project keeps its database sealed inside the package, and leaves out the Markdown copies and its title.

Projects from Anabasis 2.x are a single `.json` file. They open as before. Use **Save project as…** to save one as `.anabasis` and get merging and sync folders. Once a project is saved as `.anabasis`, Anabasis 2.x can’t open it. The full format is in [docs/file-format.md](https://github.com/gmichaelrapp/anabasis/blob/main/docs/file-format.md).

## Your copy of Anabasis

### Staying on a version

The hosted copy and the installed app update themselves: a new version arrives the next time you reload. To keep the one you have, tick **Stay on this version until I choose to update** in Settings → Starting and saving. Anabasis tells you when there’s a newer one, and updating is one click. The downloaded `anabasis.html` never changes unless you download a new one.

### Is my copy official?

**Help → About this copy** says where the copy you’re using comes from. **Check a file…** there takes any `anabasis.html` (one someone sent you, or one you downloaded), works out its fingerprint (SHA-256) on your computer and compares it with every release on GitHub. Only the list of releases is fetched; the file never leaves your computer. A file that matches no release isn’t one this project published.

The same check is on the website, with nothing to install: [Check your copy](https://anabasis.zerohistory.net/check/). The [release ledger](https://anabasis.zerohistory.net/releases/) lists every release with its fingerprint, and how to work one out yourself.

## Your settings in another browser

Settings belong to the browser they’re made in. To take them to another browser or computer, open **Settings → This browser → Your settings**:

- **Export settings…** saves them to a file, `Anabasis settings` and the date.
- **Import settings…** in the other browser reads that file, lists the areas it holds, and replaces the ones you choose. They take effect at once, and your work isn’t touched. Side-by-side panes and workspaces follow the next time you open them.
- **Reset…** puts the areas you choose back as they were when you first opened Anabasis.

The areas are **Writing** (your name, word goals, the save reminder, the page on screen, typewriter scrolling and dimming, spellcheck, freewriting, manuscript format), **Look and layout** (theme and your own colors, the toolbar, Project home’s cards, the sidebar, side-by-side panes and workspaces), **Reading and the prompter**, **Starting and saving** (opening to Project home, autosave to the file, automatic backups, update checks, working offline, the idle lock), **Research tools** (your note templates, the Oracle’s manner, special characters, transliteration, the review message, board and plan views) and **GitHub backup** (repository, branch, folder, automatic backups).

A settings file never holds your GitHub token, any project, or this browser’s counts of what you’ve used. After importing GitHub settings, enter the token again in the new browser.

## Starting fresh

**Start fresh** (Settings, or search for it with Ctrl+K) offers two choices:

- **Blank project** clears the current project from this browser and starts empty. Your settings are kept.
- **Erase everything** removes every trace Anabasis keeps in this browser: the working copy, stored PDFs, settings and autosaves. Then it reloads, empty.

Both offer to download a backup of the current project first, and that box is ticked unless you untick it. Project files you’ve saved to your computer aren’t touched.

## Big projects

A book of a million words, with thousands of sources and notes, opens and saves in a few seconds. Pictures are what make a project heavy: up to 500 MB of them works on a computer, but a phone or tablet’s browser runs out of memory past about 150 MB, and Anabasis says so when a project is past that. Insert already makes pictures smaller (1800 pixels across); for the rest, a smaller copy of the biggest pictures helps.

## Troubleshooting

- **“My work is gone after I cleared my browser.”** Clearing site data removes the working copy. Open your last saved project file. If you used GitHub backup, open the latest backup from the GitHub dialog.
- **“Saving downloads a new file every time.”** That’s how Firefox and Safari work. Use Chrome or Edge to save back to the same file, or keep the newest download.
- **“Autosave stopped.”** After a browser restart, click **Resume autosave** in the top bar.
- **“Anabasis asked before saving over my project file.”** The file in the folder changed, and it can’t be merged in: it may be a 2.x `.json` file or a copy locked again with a new key. Choose **Open that version** (a backup of yours is kept first), or keep yours and save over it.
- **“This browser has no room left to keep your work as you type.”** The browser’s space for Anabasis is full. Nothing is lost while the tab is open: choose **Save now** to keep your work in the project file, then make room (remove saved pages or PDFs you don’t need, or old projects in this browser).
- **“A picture in this file is damaged and was left out.”** The picture didn’t match the checksum the file was saved with, so it wasn’t used; everything else opened. Open a backup or an earlier copy for the picture.
- **“I opened the hosted copy and my project isn’t there.”** Each address keeps its own working copy. Save the file where you were working and open it at the new address.

## Related pages

- [Getting started](Getting-Started)
- [Exporting](Exporting)
