"""Write an .anabasis package from Python, for fixtures too big to build in a page (hundreds of megabytes of
pictures). The same layout Anabasis writes: a zip holding manifest.json and project.sqlite, with the project's
tables, pictures as blobs, and the database's SHA-256 in the manifest."""
import hashlib, json, sqlite3, zipfile

SCHEMA = """CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE docs(id TEXT PRIMARY KEY, ord INTEGER NOT NULL, title TEXT, html TEXT, rest TEXT NOT NULL);
CREATE TABLE items(coll TEXT NOT NULL, ord INTEGER NOT NULL, id TEXT, data TEXT NOT NULL, PRIMARY KEY(coll, ord));
CREATE TABLE assets(id TEXT PRIMARY KEY, mime TEXT, bytes BLOB, rest TEXT NOT NULL);
CREATE VIRTUAL TABLE search USING fts5(kind, ref, title, body);
CREATE TABLE crdt(doc_id TEXT PRIMARY KEY, state BLOB NOT NULL);"""


def write(path, project, pictures):
    """project: the .json shape without assets; pictures: {id: (mime, bytes, {name, w, h})}"""
    db = sqlite3.connect(':memory:'); db.executescript(SCHEMA)
    for k, v in project.items():
        if k == 'docs':
            for i, d in enumerate(v):
                rest = {x: y for x, y in d.items() if x not in ('id', 'title', 'html')}
                db.execute('INSERT INTO docs VALUES (?,?,?,?,?)', (d['id'], i, d.get('title'), d.get('html'), json.dumps(rest)))
        elif isinstance(v, list):
            if not v: db.execute('INSERT INTO meta VALUES (?,?)', (k, '[]'))
            for i, x in enumerate(v): db.execute('INSERT INTO items VALUES (?,?,?,?)', (k, i, x.get('id') if isinstance(x, dict) else None, json.dumps(x)))
        else: db.execute('INSERT INTO meta VALUES (?,?)', (k, json.dumps(v)))
    for pid, (mime, data, rest) in pictures.items():
        db.execute('INSERT INTO assets VALUES (?,?,?,?)', (pid, mime, data, json.dumps(rest)))
    db.commit()
    blob = db.serialize(); db.close()
    man = {'app': 'Anabasis', 'package': 1, 'format': project.get('format', 2), 'appVersion': 'stress', 'saved': '2026-11-30T12:00:00Z', 'locked': False,
           'title': project.get('title', ''), 'files': {'project.sqlite': {'bytes': len(blob), 'sha256': hashlib.sha256(blob).hexdigest()}}}
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        z.writestr('manifest.json', json.dumps(man, indent=2))
        z.writestr('project.sqlite', blob)
    return len(blob)
