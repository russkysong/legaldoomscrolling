"""Mirror every repaired string into scripts/data/**/*.mjs (bundle sources for evidence/wte/crimpro/family)
so `npm run build:subjects` cannot bring the cut text back. Exact JSON-literal replacement only."""
import json, glob, os, collections
from common import *
pairs = {}
for f in SUBJECTS:
    old = dict(keys(json.loads(git('show', f'{BASE}:{f}'))))
    new = dict(keys(json.load(open(os.path.join(ROOT, f)))))
    for k, v in old.items():
        if k in new and new[k] != v and '/media/steps/' not in k: pairs.setdefault(v, set()).add(new[k])
pairs = {o: next(iter(n)) for o, n in pairs.items() if len(n) == 1}
tot = collections.Counter()
for p in sorted(glob.glob(os.path.join(ROOT, 'scripts/data/**/*.mjs'), recursive=True)):
    rel = os.path.relpath(p, ROOT)
    t = git('show', f'{BASE}:{rel}') or open(p).read(); t0 = open(p).read()
    for o, n in pairs.items():
        for enc, dec in ((json.dumps(o, ensure_ascii=False), json.dumps(n, ensure_ascii=False)), (json.dumps(o), json.dumps(n))):
            if enc in t: t = t.replace(enc, dec); tot[rel] += 1
    if t != t0: open(p, 'w').write(t)
print(f'bundle sources: {sum(tot.values())} literals updated in {len(tot)} files')
