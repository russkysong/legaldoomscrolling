"""One repair pass over subjects/*.json. Reads the current scan ($TRUNC_WORK/scan.json from
check-truncated-text.mjs --json) and writes the plan to $TRUNC_WORK/plan.json; --apply writes the JSON.
--pass2: only entries the scanner still flags (no blanket history pass)."""
import json, re, sys, os, collections, pickle
from common import *
corpus = open(os.path.join(WORK, 'corpus.txt')).read()
KH = pickle.load(open(os.path.join(WORK, 'keyhist.pkl'), 'rb'))
scan = {f['id']: f for f in json.load(open(os.path.join(WORK, 'scan.json')))['findings'] if not f.get('excepted')}
PASS2 = '--pass2' in sys.argv
DB = {f: json.load(open(os.path.join(ROOT, f))) for f in SUBJECTS}

def objects(db):
    for p in db['posts']: yield 'posts', p
    for q in db['quiz']: yield 'quiz', q
    for p in db['personas']: yield 'personas', p

def entries_of(kind, o):
    if kind == 'personas':
        if o.get('bio'): yield f"personas/{o['id']}/bio", 'personas.bio', (o, 'bio')
        return
    if kind == 'posts':
        for f in ('body', 'hook'):
            if isinstance(o.get(f), str): yield f"posts/{o['id']}/{f}", f'posts.{f}', (o, f)
        for i, c in enumerate(o.get('cards') or []):
            if c.get('body'): yield f"posts/{o['id']}/cards/{i}/body", 'posts.cards.body', (c, 'body')
        for i, s in enumerate(((o.get('media') or {}).get('steps')) or []):
            if s.get('body'): yield f"posts/{o['id']}/media/steps/{i}/body", 'posts.media.steps.body', (s, 'body')
        for c in o.get('comments') or []:
            if c.get('body'): yield f"posts/{o['id']}/comments/{c['id']}/body", 'posts.comments.body', (c, 'body')
        return
    for f in ('stem', 'explanation', 'distractorNote', 'facts', 'model', 'prompt'):
        if isinstance(o.get(f), str): yield f"quiz/{o['id']}/{f}", f'quiz.{f}', (o, f)
    for i, _ in enumerate(o.get('options') or []):
        if isinstance(o['options'][i], str): yield f"quiz/{o['id']}/options/{i}", 'quiz.options', (o['options'], i)
    for i, _ in enumerate(o.get('wrongExplanations') or []):
        if isinstance(o['wrongExplanations'][i], str): yield f"quiz/{o['id']}/wrongExplanations/{i}", 'quiz.wrongExplanations', (o['wrongExplanations'], i)

plan = []
def record(fid, field, old, new, method):
    plan.append({'id': fid, 'field': field, 'old': old, 'new': new, 'method': method})

# 1. Step media (generator deleted in ead3c64; sentence splitter broke citations at "v." and fell back to rule.short)
for f in SUBJECTS:
    db = DB[f]; R = {r['id']: r for r in db['rules']}
    for p in db['posts']:
        st = ((p.get('media') or {}).get('steps')) or []
        if not st: continue
        orig = [dict(s) for s in st]; changed = False; i = 0
        while i < len(st) - 1:
            a, b = st[i]['body'].strip(), st[i+1]['body'].strip()
            if STUB_END.search(a) and (b[:1].islower() or re.match(r"[A-Z][\w.&'’ ]*?(?:,|\s—|\s\(|\s\d)", b) or b == 'v.' or re.match(r'\d', b)):
                st[i]['body'] = a + ' ' + b; del st[i+1]; changed = True; continue
            i += 1
        short = R.get(p['ruleId'], {}).get('short', '').strip()
        keep = [s for s in st if s['body'].strip() != short]
        if len(keep) != len(st) and keep: st[:] = keep; changed = True
        if changed:
            for n, s in enumerate(st, 1): s['heading'] = re.sub(r'^\d+', str(n), s['heading'])
            p['media']['steps'] = st
            record(f'{f}#posts/{p["id"]}/media/steps', 'posts.media.steps', [o['heading'] + ' | ' + o['body'] for o in orig], [s['heading'] + ' | ' + s['body'] for s in st], 'steps-merge-or-drop-filler')

# 2. Entries
for f in SUBJECTS:
    db = DB[f]; kh = KH[f]
    for kind, o in objects(db):
        localpool = '\x00'.join(c[k] for key, field, (c, k) in entries_of(kind, o))
        for key, field, (c, k) in list(entries_of(kind, o)):
            fid = f'{f}#{key}'; T = c[k]; new = T; method = None
            # 2a. option dot padding + stock pad tails
            if field == 'quiz.options' and MARK.search(T):
                m = MARK.search(T); head = T[:m.start()]
                head2 = FILLER.sub('', head).rstrip()
                if TERM.search(head2): new = head2; method = 'strip-pad'
                else: new = head2.rstrip(' .,;:'); method = 'strip-pad-then-complete'
            elif field == 'quiz.options':
                m = re.search(r'([.!?])\s+((?:on|in|under|for|as|given|considering|based|despite)\b.*)$', T)
                if m and FILLER.fullmatch(' ' + m.group(2)): new = T[:m.start()+1]; method = 'strip-pad'
            # 2b. provenance: an earlier revision of the same entry (hooks: of the post body) continues past the cut
            stem = re.sub(r'(?:\s*(?:…|\.\.\.)[.…]*|\.{4,}|…+)$', '', new).rstrip()
            stem_nodot = stem[:-1] if stem.endswith('.') and not stem.endswith('..') and not STUB_END.search(stem) else stem
            hist = list(kh.get(key, []))
            if field == 'posts.hook': hist += kh.get(key.rsplit('/', 1)[0] + '/body', []) + [o.get('body') or '']
            prov_ok = ((field.startswith('posts.') or field == 'personas.bio') and not PASS2) or fid in scan or (method or '').startswith('strip-pad')
            if re.search(r'[!?]["\'”’)\]]*$', stem) or re.search(r'\.["\'”’)\]]+$', stem): prov_ok = False
            done = False
            if len(stem_nodot) >= 6 and prov_ok:
                for H in hist:
                    if H != T and H.startswith(stem_nodot) and len(H) > len(stem_nodot):
                        nx = H[len(stem_nodot)]
                        if nx in '.!?' and not STUB_END.search(stem_nodot + '.'): continue
                        e = sentence_end(H, len(stem_nodot)); add = H[len(stem_nodot):e]
                        if not add.strip() or MARK.search(add) or is_filler_continuation(add) or add.strip() == '.' or BANNED.search(add): continue
                        cand = tidy(stem_nodot + add)
                        if not TERM.search(cand): cand = cand.rstrip(' ,;:—–-') + '.'
                        if cand != T and len(cand) > len(stem_nodot) + 1:
                            new = cand; method = (method + '+' if method else '') + 'history-same-key'; done = True; break
            # 2c. scanner-flagged: complete each cut from the same post/question, then from the corpus
            if not done and (fid in scan or method == 'strip-pad-then-complete'):
                reasons = scan.get(fid, {}).get('reasons', [])
                cur = new; out = []; prev = 0; ok = True
                pts = [(m.start(), m.end()) for m in MARK.finditer(cur)]
                endcut = method == 'strip-pad-then-complete' or any(r.split(':')[0] in ('dangling-word', 'citation-stub', 'mid-word', 'no-terminal-punctuation', 'ellipsis-end', 'dangling-punct') for r in reasons)
                if endcut and not (pts and pts[-1][1] >= len(cur.rstrip())):
                    e = len(cur.rstrip()); b = e - 1 if cur.rstrip().endswith('.') and not STUB_END.search(cur.rstrip()) else e; pts.append((b, e))
                for a, b in pts:
                    seg = cur[prev:a]
                    s0 = max(seg.rfind('. '), seg.rfind(': '), seg.rfind('; '), seg.rfind('? '))
                    anchor = (seg[s0+2:] if s0 >= 0 else seg).lstrip()
                    if len(anchor) < 20 and not (STUB_END.search(anchor) and len(anchor) >= 8): anchor = seg[-60:].lstrip()
                    anchor = anchor.rstrip(' ,;:—–-') if not STUB_END.search(anchor) else anchor
                    best = None
                    if len(anchor) >= 3: best = pick(corpus_complete(anchor, localpool), anchor)
                    if not best and len(anchor) >= 14: best = pick(corpus_complete(anchor, corpus), anchor)
                    if not best and STUB_END.search(anchor) and len(anchor) >= 8:
                        cc = corpus_complete(anchor, corpus)
                        cc = collections.Counter({x: n for x, n in cc.items() if (anchor + x).count(')') <= (anchor + x).count('(')})
                        if len(cc) == 1: best = pick(cc, anchor)
                    if not best: ok = False; out.append(cur[prev:b]); prev = b; continue
                    base = seg.rstrip(' ,;:—–-') if seg.rstrip(' ,;:—–-').endswith(anchor) else seg
                    out.append(base); out.append(best); prev = b
                out.append(cur[prev:])
                cand = tidy(''.join(out))
                if not ok and field != 'quiz.options' and len(MARK.findall(cand)) >= len(MARK.findall(T)) and cand.count(' ') <= T.count(' '):
                    cand = T if not method else new
                if not ok and field == 'quiz.options':
                    lw = (re.findall(r'[A-Za-z]+', new) or [''])[-1].lower()
                    cand = new
                    if cand != T and not TERM.search(cand) and lw not in DANG: cand = cand + '.'
                if cand != T: new = cand; method = (method + '+' if method else '') + ('corpus' if ok else 'corpus-partial')
                elif not method: method = 'unrecovered'
            if new != T or fid in scan:
                record(fid, field, T, new if new != T else None, method or 'flag-only')
                if new != T: c[k] = new

json.dump(plan, open(os.path.join(WORK, 'plan.json'), 'w'), indent=1, ensure_ascii=False)
print(dict(collections.Counter(p['method'] for p in plan)))
if '--apply' in sys.argv:
    for f in SUBJECTS: save_json(f, DB[f])
