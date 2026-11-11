"""Final pass for still-flagged quiz options: options were reworded/reshuffled between commits, so match a
normalized prefix against every historical string of the same question."""
import json, re, sys, os, pickle, collections
from common import *
KH = pickle.load(open(os.path.join(WORK, 'keyhist.pkl'), 'rb'))
scan = json.load(open(os.path.join(WORK, 'scan.json')))['findings']
def norm(s):
    out = []; idx = []
    for i, ch in enumerate(s):
        if ch.isalnum(): out.append(ch.lower()); idx.append(i)
    return ''.join(out), idx
DBS = {}; plan = []
for f in scan:
    file, key = f['id'].split('#', 1)
    if not key.startswith('quiz/') or f.get('excepted'): continue
    if not any(r.split(':')[0] in ('dangling-word', 'mid-word') for r in f['reasons']): continue
    _, qid, field, *rest = key.split('/')
    if field != 'options': continue
    db = DBS.setdefault(file, json.load(open(os.path.join(ROOT, file))))
    q = [x for x in db['quiz'] if x['id'] == qid][0]
    k = int(rest[0]); T = q['options'][k]
    stem = T.rstrip(' .…'); ns, _ = norm(stem)
    cands = collections.Counter()
    for kk, v in KH[file].items():
        if not kk.startswith(f'quiz/{qid}/'): continue
        for H in v:
            nh, ix = norm(H)
            if nh.startswith(ns) and len(nh) > len(ns):
                pos = ix[len(ns) - 1] + 1; e = sentence_end(H, pos); add = H[pos:e]
                if not add.strip() or MARK.search(add) or BANNED.search(add) or is_filler_continuation(add): continue
                cands[add] += 1
    best = pick(cands); new = tidy(stem + best) if best else None
    if new and not TERM.search(new): new += '.'
    if new == T: new = None
    plan.append({'id': f['id'], 'old': T, 'new': new, 'method': 'history-same-question' if new else 'unrecovered'})
    if new: q['options'][k] = new
json.dump(plan, open(os.path.join(WORK, 'plan-pass4.json'), 'w'), indent=1, ensure_ascii=False)
print(dict(collections.Counter(p['method'] for p in plan)))
if '--apply' in sys.argv:
    for file, db in DBS.items(): save_json(file, db)
