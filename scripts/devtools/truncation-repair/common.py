"""Shared helpers for the 2026-10-18 truncation repair (see README.md in this folder)."""
import json, os, re, collections, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
WORK = os.environ.get('TRUNC_WORK', '/tmp/lds-truncation-work')
BASE = os.environ.get('TRUNC_BASE', 'origin/main')
os.makedirs(WORK, exist_ok=True)
SUBJECTS = ['subjects/%s.json' % s for s in 'civpro crimpro evidence family mpt pr wte'.split()]
ASCII_JSON = {'subjects/family.json'}  # family.json is stored with \\u escapes

def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True, cwd=ROOT).stdout

def save_json(rel, data):
    with open(os.path.join(ROOT, rel), 'w') as fh:
        fh.write(json.dumps(data, indent=2, ensure_ascii=(rel in ASCII_JSON)) + '\n')

def keys(db):
    """Same entry keys as scripts/check-truncated-text.mjs."""
    for p in db.get('personas') or []:
        if p.get('bio'): yield f"personas/{p['id']}/bio", p['bio']
    for p in db.get('posts') or []:
        for f in ('body', 'hook'):
            if isinstance(p.get(f), str): yield f"posts/{p['id']}/{f}", p[f]
        for i, c in enumerate(p.get('cards') or []):
            if isinstance(c, dict) and isinstance(c.get('body'), str): yield f"posts/{p['id']}/cards/{i}/body", c['body']
        for i, s in enumerate(((p.get('media') or {}).get('steps')) or []):
            if isinstance(s, dict) and isinstance(s.get('body'), str): yield f"posts/{p['id']}/media/steps/{i}/body", s['body']
        for c in p.get('comments') or []:
            if isinstance(c, dict) and isinstance(c.get('body'), str): yield f"posts/{p['id']}/comments/{c.get('id')}/body", c['body']
    for q in db.get('quiz') or []:
        for f in ('stem', 'explanation', 'distractorNote', 'facts', 'model', 'prompt'):
            if isinstance(q.get(f), str): yield f"quiz/{q['id']}/{f}", q[f]
        for i, o in enumerate(q.get('options') or []):
            if isinstance(o, str): yield f"quiz/{q['id']}/options/{i}", o
        for i, o in enumerate(q.get('wrongExplanations') or []):
            if isinstance(o, str): yield f"quiz/{q['id']}/wrongExplanations/{i}", o

# ---- sentence logic
ABBR = set("v vs u.s fed r civ p evid crim e.g i.e cf no inc corp co ltd mr ms dr st cir ct supp f s stat art const am jur rev app cal n.y ill tex pa mass u ann gen bus prof rptr rep ed al et sec para cl ch pt cmt cmts n nn id seq approx misc tit j jj c.j dept govt intl natl prob fam proc s.a l.l.c l.p n.a".split())
END = re.compile(r'[.!?](?=["\'”’)\]]*(?:\s|$|\x00))')
def sentence_end(s, start):
    """Index just past the first real sentence end at/after start (stops at \\x00); abbreviation-aware."""
    stop = s.find('\x00', start); stop = len(s) if stop < 0 else stop
    for m in END.finditer(s, start, stop):
        i = m.start()
        if s[i] == '.' and (s[i+1:i+2] == '.' or s[i-1:i] == '.'): continue
        tok = re.search(r"([A-Za-z.'&]+)$", s[max(0, i-14):i]); t = (tok.group(1) if tok else '').lower().strip('.')
        if s[i] == '.' and (t in ABBR or re.fullmatch(r'[a-z]', t) or re.fullmatch(r'(?:[a-z]\.)+[a-z]', t)): continue
        if s[i] == '.' and re.match(r'\s+\d', s[i+1:i+4]) and re.search(r'[A-Z]$', s[:i]): continue
        j = i + 1
        while j < stop and s[j] in '"\'”’)]': j += 1
        return j
    return stop

# Stock option pads that an earlier pass (3a42718) already treated as artifacts.
FILLER = re.compile(r'(?:\s*(?<![A-Za-z])(?:on this record|on these facts|in this posture|under this standard|under these(?: facts)?|for this dispute|as presented here|considering the concrete requested remedy|considering preserved objections(?: carefully)?|based on the chronological docket history|in light of the preserved objections|given the timeline|despite contrary argument|on the facts presented|on the facts as preserved in the trial record|in this procedural(?: posture)?|in this|on the concr|on the|under|in|on|her)\b[.…]*)+\s*$', re.I)
MARK = re.compile(r'(?:\s*(?:…|\.\.\.)[.…]*|\.{4,}|…+)')
DANG = set('the a an and or nor of its their my your our whether because than from between including per via versus unless whereas although though is are was were be been being would could should shall will may must if while such each with despite at to in on by for once'.split())
TERM = re.compile(r'[.!?]["\'”’)\]]*$')
STUB_END = re.compile(r'(?:\bv\.|\bvs\.|\bCo\.|\bS\.A\.|\bInc\.|\bU\.S\.|\bF\.\dd\.|,\s*\d+\s*U\.S\.)$')
# Never let a completion re-introduce copy that tests/validate-quiz-padding.mjs and earlier cleanups removed.
BANNED = re.compile(r"on these record facts|given the briefing on these issues|as framed by the parties|under the governing procedural standard|on the concrete procedural record|considering preserved objections carefully|in light of docket chronology shown|on the complete record described|as though a minority abandonment|under an older dower|as though later medical decline|as though reliability and privilege|that theory would decide the case without|without regard to the testator's documented|This choice would have a different party|This choice skips an element|because a nearby contests or tax doctrine|as if that neighboring path decided|let \w+ skip the elements|letting \w+ treat|mixing that miss with|as if \w+ could keep \w+ from enforcing|as though '|The parties preserved every objection|\u00a0")

def is_filler_continuation(c):
    c = c.strip()
    return bool(re.fullmatch(r'(?:(?:on|in|under|for|as|given|considering|based|despite)\b[^.]*)\.?', c)) and bool(FILLER.search(' ' + c.rstrip('.')))

def corpus_complete(seg, pool):
    cands = collections.Counter(); pos = pool.find(seg); n = 0
    while pos >= 0 and n < 500:
        n += 1; a = pos + len(seg)
        if a < len(pool) and pool[a] != '\x00' and not pool[a:a+3] == '...' and pool[a] != '…' and not re.match(r'\.(\x00|$)', pool[a:a+2]):
            e = sentence_end(pool, a); c = pool[a:e]
            if c.strip() and not MARK.search(c) and len(c) < 700 and not is_filler_continuation(c) and not BANNED.search(c): cands[c] += 1
        pos = pool.find(seg, pos + 1)
    return cands

def pick(cands, anchor=''):
    cands = collections.Counter({c: n for c, n in cands.items() if (anchor + c).count(')') <= (anchor + c).count('(')})
    if not cands: return None
    term = [c for c in cands if TERM.search(c)]
    pool = collections.Counter({c: cands[c] for c in term}) if term else cands
    best = pool.most_common(1)[0][0]
    if not TERM.search(best): best = best.rstrip(' ,;:—–-') + '.'
    return best

def tidy(s):
    s = re.sub(r'[ \t]{2,}', ' ', s).strip()
    s = re.sub(r'(?<!\.)([.!?])\s*\.(?!\.)(?=\s|$)', r'\1', s)
    return s
