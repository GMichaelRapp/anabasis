"""A pretend GitHub for the backup tests (3.1): one repository with real git-like behaviour. Blobs, flat trees,
commits with parents, a branch that only moves forward unless forced, the contents API for files (raw bytes) and
folders, the commits list filtered by path, and an empty repository that refuses the Git Data API until something
is committed. Every request is logged, so a test can count what was sent."""
import base64, hashlib, json, re
from datetime import datetime, timedelta, timezone

T0 = datetime(2026, 12, 1, 9, 0, 0, tzinfo=timezone.utc)


class Repo:
    def __init__(self, full='me/backups', private=True):
        self.before_patch = None  # a test's hook: runs just before a branch update is answered
        self.full, self.private = full, private
        self.blobs, self.trees, self.commits = {}, {}, {}
        self.head = None
        self.log = []
        self.n = 0
        self.posted = []      # every blob sent, as bytes
        self.changed = []     # the paths each new tree added or changed, one list per tree

    # ---- helpers a test can use directly
    def _blob(self, data):
        sha = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest(); self.blobs[sha] = data; return sha

    def _tree(self, files):
        sha = hashlib.sha1(json.dumps(sorted(files.items())).encode()).hexdigest(); self.trees[sha] = dict(files); return sha

    def _commit(self, tree, parents, message):
        self.n += 1
        sha = hashlib.sha1(f'{tree}{parents}{message}{self.n}'.encode()).hexdigest()
        self.commits[sha] = {'tree': tree, 'parents': parents, 'message': message, 'date': (T0 + timedelta(minutes=self.n)).strftime('%Y-%m-%dT%H:%M:%SZ')}
        return sha

    def files(self, ref=None):
        sha = ref or self.head
        return {} if not sha else dict(self.trees[self.commits[sha]['tree']])

    def read(self, path, ref=None):
        f = self.files(ref); return self.blobs[f[path]] if path in f else None

    def write(self, changes, message='edit on github.com'):
        """Commit straight to the branch, as another device or a person on github.com would. changes: path -> bytes or None."""
        f = self.files()
        for p, d in changes.items():
            if d is None: f.pop(p, None)
            else: f[p] = self._blob(d if isinstance(d, bytes) else d.encode())
        self.head = self._commit(self._tree(f), [self.head] if self.head else [], message); return self.head

    def count(self, method, pat):
        return sum(1 for m, u in self.log if m == method and re.search(pat, u))

    def _ancestor(self, a, b):  # is a an ancestor of (or equal to) b?
        seen, todo = set(), [b]
        while todo:
            x = todo.pop()
            if x == a: return True
            if x in seen or x not in self.commits: continue
            seen.add(x); todo += self.commits[x]['parents']
        return False

    def _resolve(self, ref):
        if ref in (None, '', 'main'): return self.head
        return ref if ref in self.commits else None

    # ---- the API
    async def route(self, r):
        u, m, body = r.request.url, r.request.method, r.request.post_data
        self.log.append((m, u))
        j = lambda o, s=200: r.fulfill(status=s, content_type='application/json', body=json.dumps(o))
        base = f'https://api.github.com/repos/{self.full}'
        if not u.startswith(base): return await j({'message': 'Not Found'}, 404)
        rest = u[len(base):]
        path, _, query = rest.partition('?')
        q = dict(x.split('=', 1) for x in query.split('&') if '=' in x)
        unq = lambda s: re.sub(r'%([0-9A-Fa-f]{2})', lambda mm: chr(int(mm.group(1), 16)), s)
        if path == '' and m == 'GET':
            return await j({'full_name': self.full, 'private': self.private, 'permissions': {'push': True}})
        if path == '/git/ref/heads/main' and m == 'GET':
            return await (j({'object': {'sha': self.head}}) if self.head else j({'message': 'Git Repository is empty.'}, 409))
        if path.startswith('/git/commits/') and m == 'GET':
            c = self.commits.get(path.rsplit('/', 1)[1]); return await (j({'tree': {'sha': c['tree']}, 'parents': [{'sha': p} for p in c['parents']]}) if c else j({'message': 'Not Found'}, 404))
        if path == '/git/blobs' and m == 'POST':
            if not self.head: return await j({'message': 'Git Repository is empty.'}, 409)
            b = json.loads(body); data = base64.b64decode(b['content']) if b.get('encoding') == 'base64' else b['content'].encode()
            self.posted.append(data); return await j({'sha': self._blob(data)}, 201)
        if path == '/git/trees' and m == 'POST':
            b = json.loads(body); f = dict(self.trees.get(b.get('base_tree'), {})); self.changed.append(sorted(e['path'] for e in b['tree'] if e.get('sha')))
            for e in b['tree']:
                if e.get('sha') is None: f.pop(e['path'], None)
                else:
                    if e['sha'] not in self.blobs: return await j({'message': 'tree.sha not found'}, 422)
                    f[e['path']] = e['sha']
            return await j({'sha': self._tree(f)}, 201)
        if path == '/git/commits' and m == 'POST':
            b = json.loads(body)
            if b['tree'] not in self.trees: return await j({'message': 'tree not found'}, 422)
            return await j({'sha': self._commit(b['tree'], b['parents'], b['message'])}, 201)
        if path == '/git/refs/heads/main' and m == 'PATCH':
            if self.before_patch: hook, self.before_patch = self.before_patch, None; hook()
            b = json.loads(body); new = b['sha']
            if new not in self.commits: return await j({'message': 'Object does not exist'}, 422)
            if self.head and not b.get('force') and not self._ancestor(self.head, new): return await j({'message': 'Update is not a fast forward'}, 422)
            self.head = new; return await j({'object': {'sha': new}})
        if path == '/commits' and m == 'GET':
            p = unq(q.get('path', '')); out, sha = [], self._resolve(unq(q.get('sha', 'main')))
            while sha and len(out) < int(q.get('per_page', 30)):
                c = self.commits[sha]; par = c['parents'][0] if c['parents'] else None
                now = self.trees[c['tree']].get(p); before = self.trees[self.commits[par]['tree']].get(p) if par else None
                if now != before and (now or before): out.append({'sha': sha, 'commit': {'message': c['message'], 'author': {'date': c['date'], 'name': c.get('who', 'Dana Whitfield')}}})
                sha = par
            return await j(out)
        if path.startswith('/contents/'):
            p = unq(path[len('/contents/'):])
            if m == 'PUT':
                b = json.loads(body); f = self.files(); f[p] = self._blob(base64.b64decode(b['content']))
                self.head = self._commit(self._tree(f), [self.head] if self.head else [], b['message'])
                return await j({'commit': {'sha': self.head}}, 201)
            sha = self._resolve(unq(q.get('ref', 'main')))
            if not sha: return await j({'message': 'This repository is empty.'}, 404)
            f = self.files(sha)
            if p in f: return await r.fulfill(status=200, content_type='application/octet-stream', body=self.blobs[f[p]])
            items, pre = {}, p.rstrip('/') + '/'
            for k, v in f.items():
                if k.startswith(pre):
                    name = k[len(pre):].split('/')[0]; is_dir = '/' in k[len(pre):]
                    items[name] = {'type': 'dir' if is_dir else 'file', 'name': name, 'path': pre + name, 'size': 0 if is_dir else len(self.blobs[v]), 'sha': None if is_dir else v}
            return await (j(list(items.values())) if items else j({'message': 'Not Found'}, 404))
        return await j({'message': 'Not Found'}, 404)
