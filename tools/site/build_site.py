"""Build the hosted copy for GitHub Pages: the app, plus what lets it install as an app.

    python tools/site/build_site.py            # after python build.py; writes site/
    python tools/site/build_site.py --alpha --out DIR   # a test build, for alpha.zerohistory.net

site/
  index.html, anabasis.html   the app (the same single file you can download)
  manifest.webmanifest        name, icons, colors: "Add to Home Screen" / "Install"
  sw.js                       a small service worker so the installed app opens offline
  icon-*.png, apple-touch-icon.png

The hosted copies carry a <meta name="anabasis-installable"> marker; the app registers
sw.js only when it sees that marker and is served over HTTPS (or localhost), so the
downloaded file behaves exactly as before.
"""
import argparse, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / 'site'
ICONS = Path(__file__).resolve().parent / 'icons'


def main(out=SITE, app=None, version=None, alpha=False):
    app = app or ROOT / 'dist' / 'anabasis.html'
    if not app.exists(): sys.exit('Build first: python build.py')
    if not version:
        m = re.search(r"const APP_VERSION = '([^']+)'", (ROOT / 'src' / 'app.js').read_text(encoding='utf-8'))
        version = m.group(1) if m else 'dev'
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    html = app.read_text(encoding='utf-8')
    extra = '\n<meta name="robots" content="noindex, nofollow">' if alpha else ''  # test builds stay out of search results
    marked = html.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="anabasis-installable" content="1">' + extra, 1)
    assert marked != html, 'could not mark the hosted copy'
    # 3.2.1: the icon on a Mac. Safari's Add to Dock reads the page as it loads, so the hosted copy names its manifest
    # and its Home Screen icon as files beside it, not as a link added later or a picture written into the page, and
    # lets the page load pictures from its own site, where those icons are. A file copy keeps the picture in the page.
    marked, n = re.subn(r'<link rel="apple-touch-icon" href="data:[^"]*">',
                        '<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">\n<link rel="manifest" href="manifest.webmanifest">', marked, count=1)
    assert n == 1, 'could not point the hosted copy at its icon files'
    marked, n = re.subn(r"img-src data: blob:", "img-src 'self' data: blob:", marked, count=1)
    assert n == 1, 'could not let the hosted copy load its own icons'
    for name in ('index.html', 'anabasis.html'): (out / name).write_text(marked, encoding='utf-8')
    for f in ICONS.glob('*.png'): shutil.copy(f, out / f.name)
    (out / '.nojekyll').write_text('')
    manifest = {
        'name': 'Anabasis Alpha' if alpha else 'Anabasis', 'short_name': 'Anabasis α' if alpha else 'Anabasis',
        'description': 'A word processor, notebook and citation manager for nonfiction, in one offline file.',
        'id': './', 'start_url': './', 'scope': './', 'display': 'standalone', 'orientation': 'any',
        'background_color': '#E7EBE4', 'theme_color': '#24456E', 'lang': 'en',
        'icons': [
            {'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
            {'src': 'icon-maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
        'categories': ['productivity', 'education'],
    }
    (out / 'manifest.webmanifest').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    files = ['./', './index.html', './anabasis.html', './manifest.webmanifest'] + [f'./{f.name}' for f in sorted(ICONS.glob('*.png'))]
    sw = SW.replace('__VERSION__', version).replace('__FILES__', json.dumps(files))
    if alpha: sw = sw.replace("'anabasis-", "'anabasis-alpha-")  # its own caches, so it never clears another copy's
    (out / 'sw.js').write_text(sw, encoding='utf-8')
    print(f'site/ for Anabasis {version}: {", ".join(sorted(p.name for p in out.iterdir()))}')


# 3.0.1: the copy kept here first, so the app opens at once even on a weak signal (network first waited on the
# network, for as long as a poor connection took to fail). A new release still arrives on its own: the browser checks
# sw.js each time the app opens, and a new worker fetches the new release's files and takes over; the page then
# offers to reload, and the app opens as the new version from then on.
# Only this site's own files are cached: citation lookups and GitHub backups go to the network and are never stored.
#
# 3.0: updates you control. Caches are named for the folder the app is served from (its scope), so a copy at
# /app/ and an earlier version kept at /v/3.0.0/ on the same site never clear each other's. "Stay on this
# version" (Settings) writes the name of the current cache into <tag>-hold; while it's there, the app's files come
# from that cache first and it is never cleared, so the version you chose is the one that opens.
SW = """/* Anabasis __VERSION__ service worker: lets the installed app open offline, and stay on a version if you choose. */
const SCOPE = new URL(self.registration.scope).pathname;
const TAG = 'anabasis-' + SCOPE.replace(/[^A-Za-z0-9]+/g, '_'), CACHE = TAG + '-__VERSION__', HOLD = TAG + '-hold';
const FILES = __FILES__;
const held = () => caches.has(HOLD).then(y => y ? caches.open(HOLD).then(c => c.match('./hold')) : null).then(r => r ? r.text() : '').then(n => /^anabasis-[\\w.-]{1,120}$/.test(n) ? caches.has(n).then(y => y ? n : '') : '').catch(() => '');
self.addEventListener('install', e => {
  // straight from the site, never the browser's own cache (3.0.1): a new release's files, not an older copy of them
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(held().then(h => caches.keys().then(keys => Promise.all(keys.filter(k => (k.startsWith(TAG + '-') && k !== CACHE && k !== HOLD && k !== h) || /^anabasis-(alpha-)?\\d/.test(k)).map(k => caches.delete(k))))).then(() => self.clients.claim()));
});
// the page asks which version the worker serves (3.0.1), so it can say when a new release is ready to open
self.addEventListener('message', e => {
  if (!e.data || e.data.anabasis !== 'version' || !e.source) return;
  e.waitUntil(held().then(h => e.source.postMessage({ anabasis: 'version', version: '__VERSION__', held: !!h })));
});
// after you stop staying on a version, the page asks the worker to clear what it no longer needs
self.addEventListener('message', e => {
  if (!e.data || e.data.anabasis !== 'tidy') return;
  e.waitUntil(held().then(h => caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith(TAG + '-') && k !== CACHE && k !== HOLD && k !== h).map(k => caches.delete(k))))));
});
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  // only the app's own files: nothing from other sites, nothing elsewhere on this one
  if (req.method !== 'GET' || url.origin !== self.location.origin || !url.pathname.startsWith(SCOPE)) return;
  e.respondWith(held().then(h => {
    const cached = name => caches.open(name).then(c => c.match(req, { ignoreSearch: true }).then(hit => hit || (req.mode === 'navigate' ? c.match('./index.html') : null)));
    const net = () => fetch(req).then(res => {
      if (res.ok && res.type === 'basic' && !h) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    });
    if (h) return cached(h).then(hit => hit || net()); // staying on a version: its files first, the network only for anything it lacks
    // this version's own copy first; the network only for anything it lacks, and any older copy if that fails
    return cached(CACHE).then(hit => hit || net().catch(() => caches.match(req, { ignoreSearch: true }).then(hit => hit || Response.error())));
  }));
});
"""

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=SITE)
    ap.add_argument('--app', type=Path)
    ap.add_argument('--alpha', action='store_true', help='a test build: "Anabasis Alpha", not indexed, separate caches')
    a = ap.parse_args()
    main(out=a.out, app=a.app, alpha=a.alpha)
