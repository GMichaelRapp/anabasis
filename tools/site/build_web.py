"""Build the product site for Netlify: the front page, with the app behind it.

    python tools/site/build_web.py           # needs dist/anabasis.html (python build.py, or a release download)
    python tools/site/build_web.py --out DIR --base /anabasis/
                                             # for a site that serves Anabasis under a path
    python tools/site/build_web.py --out DIR/_anabasis --host anabasis.zerohistory.net --dir /_anabasis/
                                             # for an address of its own on a shared Netlify site

site/
  index.html                 the front page (web/index.html, with version and size filled in)
  story/index.html           how Anabasis was built, in the author's words (web/story/index.html)
  anabasis.html              the app as a download (served with Content-Disposition: attachment)
  app/                       the hosted, installable app (tools/site/build_site.py)
  fonts/, img/               the page's own fonts and images: it loads nothing from elsewhere
  _headers, _redirects       Netlify settings

zerohistory.net builds this into its own site (see build-anabasis.sh in the zerohistory repo): it
downloads this repo and the latest release, then runs this script.

--base serves Anabasis under a path: it adds a <base> to the page and prefixes the Netlify headers and
redirects. --host gives it an address of its own instead (anabasis.zerohistory.net): the files go in a
folder (--dir) that Netlify serves at that address, so the page's links stay at /, the headers cover
both the address people see and the folder behind it, and the redirects name the host. The last line
of _redirects then sends everything else at that host to the folder; it must stay last.
"""
import argparse, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site  # noqa: E402

SITE = ROOT / 'site'
FONTS = ['alegreya-latin-500-normal', 'alegreya-latin-700-normal', 'alegreya-latin-500-italic',
         'atkinson-hyperlegible-next-latin-400-normal', 'atkinson-hyperlegible-next-latin-400-italic',
         'atkinson-hyperlegible-next-latin-700-normal']
SHOTS = ['editor-light', 'editor-dark', 'phone']  # the detail crops live in web/img

CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; font-src 'self'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'"

HEADERS = """{P}/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin

{P}/
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/index.html
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/story/
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/story/index.html
  Content-Security-Policy: {CSP}
  X-Frame-Options: DENY

{P}/anabasis.html
  Content-Disposition: attachment; filename="anabasis.html"
  Cache-Control: public, max-age=0, must-revalidate

{P}/app/*
  Content-Security-Policy: frame-ancestors 'none'; object-src 'none'; base-uri 'none'

{P}/app/sw.js
  Cache-Control: no-cache

{P}/fonts/*
  Cache-Control: public, max-age=31536000, immutable
"""

REDIRECTS = """{P}/download        {P}/anabasis.html                                        302
{P}/source          https://github.com/gmichaelrapp/anabasis              302
{P}/changelog       https://github.com/gmichaelrapp/anabasis/blob/main/CHANGELOG.md   302
{P}/quick-start     https://github.com/gmichaelrapp/anabasis/blob/main/docs/quick-start.md   302
{P}/privacy         https://github.com/gmichaelrapp/anabasis/blob/main/docs/privacy.md   302
{P}/file-format     https://github.com/gmichaelrapp/anabasis/blob/main/docs/file-format.md   302
"""


def main(out=SITE, base='/', host=None, folder=None):
    app = ROOT / 'dist' / 'anabasis.html'
    if not app.exists(): sys.exit('Build first (python build.py), or download a release into dist/anabasis.html')
    html = app.read_text(encoding='utf-8')
    m = re.search(r"const APP_VERSION = '([^']+)'", html)
    version = m.group(1) if m else 'dev'
    size = f'{app.stat().st_size / 1e6:.1f} MB'
    if out.exists(): shutil.rmtree(out)
    build_site.main(out / 'app', app=app, version=version)
    shutil.copy(app, out / 'anabasis.html')
    page = (ROOT / 'web' / 'index.html').read_text(encoding='utf-8')
    page = page.replace('{{VERSION}}', version).replace('{{SIZE}}', size)
    assert '{{' not in page, 'unfilled placeholder in web/index.html'
    if base != '/':  # relative links resolve under the path, with or without a trailing slash in the address
        page = page.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<base href="{base}">', 1)
    (out / 'index.html').write_text(page, encoding='utf-8')
    # The story sits one level down, so it always gets a <base>: its links are written relative to the front page.
    story = (ROOT / 'web' / 'story' / 'index.html').read_text(encoding='utf-8').replace('{{VERSION}}', version)
    assert '{{' not in story, 'unfilled placeholder in web/story/index.html'
    story = story.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<base href="{base}">', 1)
    (out / 'story').mkdir()
    (out / 'story' / 'index.html').write_text(story, encoding='utf-8')
    (out / 'fonts').mkdir()
    for f in FONTS: shutil.copy(ROOT / 'assets' / 'fonts' / f'{f}.woff2', out / 'fonts')
    (out / 'img').mkdir()
    for s in SHOTS: shutil.copy(ROOT / 'docs' / 'screenshots' / f'{s}.png', out / 'img')
    for f in (ROOT / 'web' / 'img').glob('*.png'): shutil.copy(f, out / 'img')
    for f in ('contour-light.svg', 'contour-dark.svg', 'icon.svg'): shutil.copy(ROOT / 'assets' / f, out / 'img')
    pre = base.rstrip('/')
    headers = HEADERS.replace('{CSP}', CSP).replace('{P}', pre)
    redirects = REDIRECTS.replace('{P}', pre)
    if host:
        folder = '/' + folder.strip('/')
        # Netlify may match headers on the address asked for or on the file served, so cover both. The
        # bare / and /index.html are the host site's own home page, so those two stay with the folder.
        bare = '\n\n'.join(b for b in HEADERS.replace('{CSP}', CSP).replace('{P}', '').split('\n\n')
                            if b.split('\n', 1)[0].strip() not in ('/', '/index.html'))
        headers = HEADERS.replace('{CSP}', CSP).replace('{P}', folder) + '\n' + bare
        redirects = ''.join(f'https://{host}{f}  {t}  {c}\n'
                            for f, t, c in (l.split() for l in REDIRECTS.replace('{P}', '').strip().split('\n')))
        redirects += f'https://{host}/*  {folder}/:splat  200!\n'
    (out / '_headers').write_text(headers, encoding='utf-8')
    (out / '_redirects').write_text(redirects, encoding='utf-8')
    print(f'site/ for Anabasis {version} ({size}): front page, app/, download, {len(FONTS)} fonts, {len(SHOTS)} screenshots')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=SITE)
    ap.add_argument('--base', default='/')
    ap.add_argument('--host', help='serve at an address of its own, such as anabasis.zerohistory.net')
    ap.add_argument('--dir', default='/_anabasis/', help='with --host: the folder Netlify serves at that address')
    a = ap.parse_args()
    if a.host and a.base != '/': ap.error('--host serves from /; leave out --base')
    main(a.out.resolve(), a.base if a.base.endswith('/') else a.base + '/', a.host, a.dir)
