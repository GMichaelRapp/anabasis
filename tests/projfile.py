"""Read a saved Anabasis project in Python, whichever form it's in: a 2.x .json file, or a 3.0 .anabasis package
(a zip holding project.sqlite, or project.sealed.json when locked). Reading the package with nothing but Python's
own zipfile and sqlite3 is also a check that the format stays open: no Anabasis needed to get at the writing."""
import base64, io, json, sqlite3, zipfile


def load_project(path):
    data = open(path, 'rb').read()
    if data[:4] != b'PK\x03\x04':
        return json.loads(data.decode('utf-8'))
    z = zipfile.ZipFile(io.BytesIO(data))
    if 'project.sealed.json' in z.namelist():
        return json.loads(z.read('project.sealed.json'))
    db = sqlite3.connect(':memory:')
    db.deserialize(z.read('project.sqlite'))
    o = {k: json.loads(v) for k, v in db.execute('SELECT key, value FROM meta')}
    o['docs'] = [dict(json.loads(r), id=i, title=t, html=h) for i, t, h, r in db.execute('SELECT id, title, html, rest FROM docs ORDER BY ord')]
    for c, d in db.execute('SELECT coll, data FROM items ORDER BY coll, ord'):
        if not isinstance(o.get(c), list): o[c] = []
        o[c].append(json.loads(d))
    o['assets'] = {}
    for i, m, b, r in db.execute('SELECT id, mime, bytes, rest FROM assets'):
        a = json.loads(r)
        f = a.pop('file', None)  # package 2 (3.0): a picture kept as a file of its own in the zip
        if b is None and f and f in z.namelist(): b = z.read(f)
        if b is not None and m: a['data'] = f'data:{m};base64,' + base64.b64encode(b).decode()
        o['assets'][i] = a
    db.close()
    return o
