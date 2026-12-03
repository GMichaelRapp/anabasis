#!/usr/bin/env python3
"""Run the browser test suite against dist/anabasis.html.

    python tests/run_tests.py                 every suite, in Chromium
    python tests/run_tests.py t20 t23         just these
    python tests/run_tests.py --degraded      as a browser without the File System Access and
                                              CSS Custom Highlight APIs (older Firefox and Safari) would see it

Build first (python build.py). Each suite is a Playwright script; a suite passes when it exits 0,
prints no FAIL lines and records no page errors.
"""
import argparse, functools, http.server, os, pathlib, re, shutil, subprocess, sys, threading, time

T = pathlib.Path(__file__).resolve().parent
ROOT = T.parent
SUITES = {
    't1': 'core editing, citations, saving and reopening, Markdown and HTML export',
    't6': 'OSINT Style Guide citations and the generator list format',
    't8': 'save reminders and the newer-browser-copy prompt',
    't10': 'web clipper hand-off between tabs',
    't11': 'binder, parts and manuscript compile',
    't12': 'BibTeX/RIS import, comments, drafts, paged PDF layout',
    't14': 'PDF reader and index',
    't15': 'PDF reader from a file:// page',
    't17': 'planning board and outline',
    't19': 'project home and goals',
    't20': 'figures, tables, margin notes, Word import, Markdown import, lock, autosave to file',
    't21': 'drafts: save, compare side by side, take changes',
    't22': 'charts, maps, timelines, relationships, acronyms, estimative language, script mode, GitHub backup (mocked)',
    't23': 'map layers, chart events, corroboration, house style, find in all documents, transcripts, promo kit, checkpoints, accessibility check',
    't24': 'hostile and damaged project files, file-format versions, locked-file read-back',
    't25': 'axe-core accessibility audit of the app (WCAG 2.1 A/AA), light and dark',
    't26': 'performance with a 120,000-word project',
    't27': 'note text on citations: note styles, author-date, OSINT, and every export',
    't28': 'typing latency in every field, and one-off actions, on a 120,000-word project',
    't29': 'research marks: threads, claims, review keys, questions, the research desk, clean exports',
    't31': 'citation styles, reference export, Pandoc and LaTeX packages, suggest mode and Word round-trips, starter projects, reading aloud',
    't30': 'adaptive bars at every width, toolbar trimming, shortcut sheet, writing view, undo for marks, phone layouts, installable hosted copy',
    't32': 'research journal: design, hypotheses and evidence, the dated log, the search log, memo and appendix',
    't33': 'picking up on another device from GitHub, weekly review and next steps, design templates, fact-check sheet, getting-started tips',
    't34': 'what’s new, send feedback, the opt-in update check, screen-only text size and typeface, the refreshed tour',
    't35': 'source types on sources and notes, the grouped bibliography, scatter, histogram, heatmap and shaded-map charts',
    't36': 'datasets and the data dashboard: tiles, the tile editor, layout, insert as figure, the exported page',
    't37': 'split view beside the writing, and pop-out windows kept in step with the main window',
    't38': 'data in the writing: tables, numbers and figures that follow their dataset, Update from data',
    't39': 'equations: the equation box, numbering, TeX as text, pasting, Word equations out and back in, every export',
    't40': 'cross-references, credits and the permissions log, link check (archive mocked), the reviewer PDF, Word manuscript format',
    't41': 'co-writing: send a copy, a collaborator edits it, take changes back as suggestions, conflicts, a second round',
    't42': 'Socrates: question stems for the selection and the kind of writing, into the question dialog; the archive export of the whole project as plain files',
    't43': 'the Oracle: an ELIZA-style script, answers from the project, counts, saving, arguing the other side, check-in, consulting on a passage, nudges, no network',
    't44': 'Proofread (misspellings, mixed-up words, a and an, spacing), the abstract and keywords in every export, reading a PDF with a note pad beside it',
    't45': 'the wiki: links between pages, pictures, the sidebar, and a page for every section of Help',
    't46': 'close to your notes, PDF highlights, the literature grid, codes, archive photos, pseudonyms and consent, retractions, duplicates, the reading list, evidence fingerprints, the research guide',
    't47': 'a literature review drafted from the literature grid, and the Literature review plan template',
    't48': 'the calendar and .ics export, the scratch pad, the note trash, copy citation, note templates, recent items and a resurfaced note',
    't49': 'writing in other languages, transliteration, special characters, translation notes and the translation journal',
    't50': 'the translation workspace, search inside sources, my library, submissions, the review round-trip and offline OCR',
    't51': 'the slush pile: cutting passages to it, deleted documents, searching it and putting pieces back',
    't52': 'special characters by name, contents and lists, paragraph and line numbers, the précis, editing marks',
    't53': 'the revision desk, a book for print, submission packages, a Zotero library file, reviewer marks, the faster citation engine',
    't54': 'Socrates questions the draft, four more walks, new kinds of question, and remembers the questions you take',
    't55': 'the Oracle on revision, editing marks, submissions and the calendar; check-in, wrap-up and what next; its manner; a script lint and a long conversation',
    't56': 'the reader: ePubs, contents and thumbnails, where you left off and the reading list, paper, sepia and night, two pages, highlights without notes, quoting into the draft, reading aloud, the list of find results',
    't57': 'hardening against crafted project files: ids, references, colors and kinds without markup; footnote numbers as text; HTML read without loading; LaTeX and Markdown escaping; messages between windows',
    't58': 'a fuzzed hostile project: script payloads in every field, every view visited, every saved web page opened; nothing runs, nothing is fetched',
    't59': '2.10.2 security: Trusted Types and the hashed script policy, password checks, the idle lock, encrypted PDFs and token in a locked project, Work offline, the public-repository guard, photo metadata, saved pages, framing',
    't60': 'the Quartermaster: recording, pastes told apart, pause and changes it didn’t see, tamper checks, reopening, anchors, a hostile ledger, the report and its replay, locked projects, speed',
    't61': '2.12: themes and contrast, drafting colors, code snippets, task lists for any part of the work, the notecard converter, Excalidraw sketches, Project home you arrange, workspaces, Socrates’ grammar, the Oracle’s manners',
    't62': '2.12 load test: 300,000 words, 1,500 sources, 3,000 notes, colors throughout, 780 task lists, 25 large sketches; open, switch, home, save and typing within budget',
    't64': '3.0 alpha project package: SQLite inside a zip, round trip, readable copy, search, tampering and hostile packages refused, locked packages',
    't65': '3.0 alpha merging copies: CRDT record fidelity, edits in different paragraphs and sentences, same-sentence collisions kept side by side, delete-vs-edit rescue, unrelated copies refused, end to end through a package, 300k-word timing',
    't66': '3.0 alpha tester build: the Alpha button, Report a problem with storage and recent errors, the low-space warning, test-build version order and update check, the hosted alpha copy',
    't67': '3.0 alpha templates and matter: paper details in every export, the parts library, screenplays with Tab and Enter, Fountain out and in, script cues, new kinds of project, hostile input',
    't68': '3.0 alpha research tools: note text before or after the citation, the key to research abbreviations, the research station, connections (the notes graph)',
    't69': '3.0 alpha co-author input: Word comments and tracked changes, PDF highlights, notes and strike-throughs, onto the original chapter; a Word round trip; damaged and hostile files',
    't70': '3.0 alpha research journal, known and unknown: know, think, don’t know yet, turned out wrong; changes dated and logged; the week; a document; crafted files',
    't71': '3.0 alpha ease of use: quick print of the selection, margin notes, drafts, notes and cards, sources, the plan, the log, known and unknown, the scratch pad; walkthroughs',
    't72': '3.0 alpha ease of use: tables (align, merge and split, sort, looks, notes), captions (labels, above or below, by chapter) everywhere they appear, writing patterns',
    't73': '3.0 at its own address: the website built for anabasis.zerohistory.net (front page, app, headers for the address and the folder, host redirects), the path build unchanged, the one-time notice about projects at the old address',
    't74': '3.0 usage summary: tools counted on this device, the whole summary shown first, counts only (nothing you wrote, even from a hostile project), GitHub or copy, clear, turn off',
    't75': '3.0 matter, second round: the annotated bibliography option (current as annotations change, grouped, in Word), half title, copyright page, note on usage, pull quote, section break, colophon',
    't76': '3.0 Explain it plainly (the Feynman test): the plain-language check, gaps into Known and unknown, dated attempts, the document, saved with the project, hostile values',
    't77': '3.0 About this copy and Check a copy: official addresses and look-alikes, the badge, a file checked against the releases on GitHub (match, changed, older, unreachable, offline, hostile answers)',
    't78': '3.0 script tools: scenes with length and cast, scene numbers on the page and in exports, clean copy, sides, shot list, a rundown with cue times, the interview rundown and short video templates',
    't79': '3.0 the one-click install notice: only where the browser installs in one click, not on a first day or over a dialog, Install, Not now, Don’t ask again',
    't80': '3.0 updates you control, on a real local web address: per-folder caches side by side, Stay on this version through a new release, Update now, an earlier version warning before newer work, the earlier-versions page',
    't81': 'citations and sentence punctuation: author-date citations inside the sentence, note numbers after the punctuation and the closing quote, abbreviations and quoted questions left alone, switching style both ways, exports and Word',
    't82': '3.0 backups: automatic copies (first change, every half hour, newest 12 plus a week of days), apart from the project, sealed when locked, restore and download, off; before opening another project; the backup folder on each Save',
    't83': 'arranging Project home: a bar with Done arranging that stays through every change and in view, Escape, leaving ends it, desktop and phone',
    't84': '3.0 Projects: every project opened in this browser, search across them through each project’s index, none for locked projects, results open the right project and place, removing a project, hostile titles',
    't85': '3.0 sync folders: another device’s save merged in before autosave writes (both kept), an idle check without marking unsaved, the cursor kept, a file that can’t merge never written over',
    't86': '3.0 locking: a project key wrapped by Argon2id, a recovery key and a passkey; 2.x locks moved over, crafted files refused, password changes, the idle lock',
    't87': '3.0 phones and tablets: a held board card moves and a swipe scrolls, outline buttons for Tab and Alt+arrows, details that don’t cover the outline, hover-only controls shown, bars and typewriter scrolling above the on-screen keyboard, Connections and Project home on a phone',
    't88': '3.0 your settings: export, import into another browser (all areas or some), reset one area, unsaved work kept across the restart, the token never in the file, a hostile settings file',
    't89': '3.0 review copies for comments only: the choice in Send for review, a reviewer page with only Comment, a review file of comments, and only comments taken back even from an edited file',
    't90': '3.0 merging locked copies: the sealed database and merge record, another device’s save merged with no password, a new password carried along, a copy locked again asks, merging by hand asks its password, older locked packages',
    't91': '3.0 a lighter Quartermaster ledger: in-paragraph edits, no cached text in files, the replay; compacting merge records with a receipt in the ledger, and older copies refused',
    't98': '3.0 website: the release ledger and Check your copy, built from a release list with hostile entries; a published, changed, unknown and foreign copy; no connections, a pinned script under Trusted Types, phones, accessibility, no list',
    't100': '3.1 the GitHub token’s own password: session-only tokens, remembering it encrypted (never plain text), asking once a session and not mid-typing, Show and Copy asking every time, forgetting it, 3.0 tokens moved over, tampered records',
    't101': '3.1 GitHub backups keep pictures beside the project: a folder per project, each picture sent once and checked by its fingerprint, a locked project’s pictures sealed and named by an HMAC, another device, History across 3.0 files, hostile backups',
    't102': '3.1 passing drafts through GitHub: merge records in each backup, Get latest, Back up now merging first, the notice’s Merge it in, a paragraph both changed, a new session, a backup race, locked projects, hostile records',
    't103': '3.1 a readable copy of each chapter on GitHub: chapters/NN Title.md and a README, only changed chapters sent, what changed said in each backup, renames tidied, locked projects keeping words and titles off GitHub',
    't104': '3.2 how a citation reads: in parentheses, in your sentence, name only, page only; APA, Chicago author-date and MLA; several sources in a sentence; named sections and as cited in; punctuation; footnote styles; saving, pasting, merging; Pandoc and LaTeX',
    't99': '3.0 long books and big pictures: the working copy in pieces (only what changed written, whole in a new tab, removed when locked), backups keeping each picture once, pictures as files in the package (read by Python), a damaged picture reported, readable copies kept per chapter, lookups that give up plainly, checks that keep what they found',
    't97': '3.0 looks and load: Word libraries and the citation engine wait until needed, a budget on a slower computer, the embedded reading serif, distinct icons hidden from screen readers',
    't96': '3.0 QA pass: every command on a phone in the dark theme, every tab and desk view at three sizes, the top bar at every width, and the page’s ids, labels and names',
    't95': '3.0 security pass: hostile files through every importer, hostile answers from every service, clip links, a locked project’s index and exports, CSV formulas, tidy citation data, locked-down pages',
    't94': '3.0 the Oracle follows the thread (subjects, he and it, motives, real lengths, uncited claims, yes and no, next steps) and Socrates listens (definitions, counter-passages, concessions, hedges, open questions)',
    't93': '3.0 visuals: slope charts, datasets and a dashboard from the project, timeline groups and eras (BCE ranges), map text, moved labels, north arrow, hostile figure settings',
    't92': '3.0 structure tools: the manuscript map (moving sections and chapters, comments kept, safety drafts), the mind map and question grid into the plan, WordStar blocks, markers and keys',

}
DEGRADED = ['t1', 't10', 't20', 't23', 't24']
# How long each suite took on a recent full run, in seconds: --shard uses these to split the suites into groups of
# about equal length, so CI can run the groups side by side. A suite missing here counts as 15 s.
TIMES = {'t1': 12, 't6': 10, 't8': 15, 't10': 12, 't11': 11, 't12': 23, 't14': 12, 't15': 2, 't17': 11, 't19': 13, 't20': 35, 't21': 10, 't22': 34, 't23': 26, 't24': 23, 't25': 240, 't26': 5, 't27': 14, 't28': 164, 't29': 15, 't31': 22, 't30': 36, 't32': 13, 't33': 17, 't34': 16, 't35': 13, 't36': 30, 't37': 24, 't38': 30, 't39': 19, 't40': 20, 't41': 10, 't42': 10, 't43': 14, 't44': 13, 't45': 0, 't46': 34, 't47': 7, 't48': 24, 't49': 17, 't50': 29, 't51': 13, 't52': 11, 't53': 9, 't54': 9, 't55': 8, 't56': 30, 't57': 6, 't58': 27, 't59': 11, 't60': 18, 't61': 15, 't62': 22, 't64': 9, 't65': 16, 't66': 5, 't67': 9, 't68': 9, 't69': 7, 't70': 5, 't71': 12, 't72': 5, 't73': 5, 't74': 4, 't75': 6, 't76': 5, 't77': 6, 't78': 6, 't79': 32, 't80': 30, 't81': 5, 't86': 40, 't87': 20, 't88': 25, 't89': 15, 't90': 45, 't91': 20, 't92': 20, 't93': 20, 't94': 20, 't95': 120, 't96': 240, 't97': 40, 't98': 15, 't99': 15, 't100': 40, 't101': 60, 't102': 70, 't103': 30, 't104': 25}


def shard(names, k, n):
    """The k-th of n groups (1-based), balanced by TIMES: the longest suite goes to the group with the least so far."""
    groups = [[0, []] for _ in range(n)]
    for name in sorted(names, key=lambda x: -TIMES.get(x, 15)):
        g = min(groups, key=lambda g: g[0]); g[0] += TIMES.get(name, 15); g[1].append(name)
    keep = set(groups[k - 1][1])
    return [x for x in names if x in keep]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve(folder, port):
    h = functools.partial(Quiet, directory=str(folder))
    s = http.server.ThreadingHTTPServer(('127.0.0.1', port), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def verdict(out, code):
    if code != 0: return False, f'exit {code}'
    if re.search(r'^FAIL', out, re.M): return False, 'FAIL lines'
    errs = re.findall(r'ERRS (\[.*\])\s*$', out, re.M)
    last = [l for l in out.strip().split('\n') if l.strip()][-1:] or ['']
    if errs and errs[-1] != '[]': return False, 'page errors ' + errs[-1][:160]
    if not errs and last[0].strip().startswith('[') and last[0].strip() != '[]': return False, 'page errors ' + last[0][:160]
    return True, ''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('only', nargs='*'); ap.add_argument('--degraded', action='store_true'); ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--shard', help='run one of N groups of suites of about equal length, as K/N (CI runs them side by side)')
    a = ap.parse_args()
    dist = ROOT / 'dist' / 'anabasis.html'
    if not dist.exists(): sys.exit('Build first: python build.py')
    out = T / 'out'; shutil.rmtree(out, ignore_errors=True); out.mkdir()
    shutil.copy(dist, out / 'anabasis.html')
    for f in (T / 'fixtures').iterdir():
        if f.is_file(): shutil.copy(f, out / f.name)
    srv = serve(out, a.port)
    env = dict(os.environ, ANABASIS_OUT=str(out), ANABASIS_URL=(out / 'anabasis.html').as_uri(), ANABASIS_HTTP=f'http://localhost:{a.port}/', PYTHONUNBUFFERED='1')
    names = a.only or (DEGRADED if a.degraded else list(SUITES))
    if a.shard:
        k, n = (int(x) for x in a.shard.split('/')); assert 1 <= k <= n, '--shard K/N with 1 ≤ K ≤ N'
        names = shard(names, k, n); print(f'group {k} of {n}: {len(names)} suites, about {sum(TIMES.get(x, 15) for x in names) // 60} min')
    failed = []
    for n in names:
        cmd = [sys.executable, str(T / 'degraded.py'), str(T / f'{n}.py')] if a.degraded else [sys.executable, str(T / f'{n}.py')]
        t0 = time.time()
        try: p = subprocess.run(cmd, cwd=out, env=env, capture_output=True, text=True, timeout=600); text, code = p.stdout + p.stderr, p.returncode
        except subprocess.TimeoutExpired: text, code = 'timed out', -1
        ok, why = verdict(text, code)
        (out / f'{n}{"-degraded" if a.degraded else ""}.log').write_text(text)
        print(f'{"PASS" if ok else "FAIL"}  {n:4} {time.time() - t0:5.1f}s  {SUITES.get(n, "")}' + ('' if ok else f'\n      {why}; see tests/out/{n}.log'))
        if not ok:
            failed.append(n)
            for line in [l for l in text.splitlines() if l.startswith(('FAIL', 'ERRS', 'Traceback', 'OVER BUDGET', 'STATE')) or 'Error' in l][:14]: print('      | ' + line[:300])
            # where it stopped: the end of a traceback (the line of the test and Playwright's call log) and the checks just before
            tb = text[text.find('Traceback'):] if 'Traceback' in text else ''
            if tb:
                last = [l for l in text[:text.find('Traceback')].splitlines() if l.startswith(('PASS', 'FAIL'))][-2:]
                for line in last + tb.splitlines()[-24:]: print('      : ' + line[:300])
    srv.shutdown()
    print(f'\n{len(names) - len(failed)} of {len(names)} suites passed' + (f'; failed: {", ".join(failed)}' if failed else ''))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
