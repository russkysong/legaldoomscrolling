"""Every distinct text string ever shipped on the base branch: all revisions of subjects/*.json plus
string literals in every revision of scripts/ (bundles, generators). Written to $TRUNC_WORK/corpus.txt."""
import json, re, os, pickle, collections
from common import ROOT, WORK, BASE, SUBJECTS, git, keys
seen = set(); idx = {}
def walk(o):
    if isinstance(o, dict):
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
    elif isinstance(o, str) and len(o) >= 20: yield o
for f in SUBJECTS:
    idx[f] = collections.defaultdict(list)
    for r in git('log', '--reverse', '--format=%h', BASE, '--', f).split():
        try: db = json.loads(git('show', f'{r}:{f}'))
        except Exception: continue
        for s in walk(db): seen.add(s)
        for k, t in keys(db):
            if t not in idx[f][k]: idx[f][k].append(t)
blobs = set()
for r in git('log', '--format=%h', BASE, '--', 'scripts').split():
    for line in git('ls-tree', '-r', r, 'scripts').splitlines():
        meta, path = line.split('\t', 1)
        if path.endswith(('.mjs', '.json', '.md', '.js')): blobs.add(meta.split()[2])
for b in blobs:
    t = git('cat-file', '-p', b)
    for m in re.finditer(r'"((?:[^"\\\n]|\\.)*)"', t):
        try: v = json.loads('"' + m.group(1) + '"')
        except Exception: continue
        if len(v) >= 20: seen.add(v)
    for m in re.finditer(r'`([^`]*)`', t):
        v = m.group(1)
        if len(v) >= 20 and '${' not in v: seen.add(v)
open(os.path.join(WORK, 'corpus.txt'), 'w').write('\x00'.join(sorted(seen)))
pickle.dump({f: dict(v) for f, v in idx.items()}, open(os.path.join(WORK, 'keyhist.pkl'), 'wb'))
print(f'corpus: {len(seen)} strings from {len(blobs)} script blobs + subject history')
