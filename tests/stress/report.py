"""After a stress test in CI: its result as one line in the job's annotations (readable without downloading
anything) and a table in the job summary. python tests/stress/report.py <test> <browser>"""
import json, os, sys
from pathlib import Path
name, browser = sys.argv[1], sys.argv[2]
f = Path(os.environ.get('ANABASIS_OUT', Path(__file__).resolve().parents[2] / 'tests' / 'out')) / f'stress-{browser}.json'
data = json.loads(f.read_text()) if f.exists() else {}
r = next((v for k, v in data.items() if k.startswith(name)), None)
if not r:
    print(f'::error title={name} ({browser})::no result written'); sys.exit(0)
m = '; '.join(f'{k} {v}' for k, v in r['metrics'].items())
bad = [c['check'] + (f' ({c["detail"]})' if c['detail'] else '') for c in r['checks'] if not c['pass']]
level = 'notice' if r['pass'] else 'warning'
print(f'::{level} title={name} ({browser}) {"passed" if r["pass"] else "FAILED"}::' + (m or 'no metrics') + ('' if r['pass'] else ' | failed: ' + ' | '.join(bad))[:3500])
s = os.environ.get('GITHUB_STEP_SUMMARY')
if s:
    with open(s, 'a') as o:
        o.write(f'### {name}, {browser}: {"passed" if r["pass"] else "failed"}\n\n| Check | |\n|---|---|\n')
        for c in r['checks']: o.write(f'| {c["check"]} | {"✓" if c["pass"] else "✗ " + c["detail"][:200]} |\n')
        o.write('\n' + '\n'.join(f'- {k}: {v}' for k, v in r['metrics'].items()) + '\n\n')
