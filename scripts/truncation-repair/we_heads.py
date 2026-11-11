"""Wrong-answer explanations that echo their option but cut it short ("... as a matter of constitut fails on these
facts."). The full wording is the question's own option, so restore it from there. Mirrors optionEchoCut() in
scripts/check-truncated-text.mjs."""
import json, glob, re, sys
from common import ROOT, save_json, BANNED

PREFIXES = ("", "This option fails: ")
# Stock padding the WTE option generator appended to wrong options; an echo of the option in its explanation stops
# before it (same treatment as the earlier pad cleanup in commit 3a42718).
PAD = re.compile(r",? which skips an element the governing statute actually requires|,? under the competing doctrinal path the bar sometimes confuses|,? under the doctrine actually tested by this call|,? which misstates the governing elements on these facts|,? which is not how this doctrine works on these parties' facts|,? which overstates a nearby doctrine|,? as if a neighboring doctrine controlled without the elements|,? under the facts preserved for review|,? which is not how the governing probate or trust rule resolves|,? rather than substituting a lookalike doctrine|,? a path that skips the required doctrinal showing")
AFTER = re.compile(r'^\s*(?:\.{3}|…)?\s*(?:\.\s|\.$|fails on these facts|is not the governing)')

def lcp(a, b):
    n = 0
    while n < len(a) and n < len(b) and a[n] == b[n]: n += 1
    return n

def echo_cut(text, options):
    best = None
    for o in options:
        if not isinstance(o, str): continue
        full = o.strip().rstrip('.')
        m = BANNED.search(full)
        if m: full = full[:m.start()].rstrip(' ,;—–-')
        m = PAD.search(full)
        if m and m.start() >= 15: full = full[:m.start()].rstrip(' ,;—–-')
        for pre in PREFIXES:
            if not text.startswith(pre): continue
            p = len(pre)
            k = lcp(text[p:], o.strip())
            while k and text[p + k - 1] == ' ': k -= 1
            rest_o, rest_t = o.strip()[k:], text[p + k:]
            if k < 15 or not rest_o.strip().rstrip('.') or rest_o[0] in ',;:': continue
            if full == text[p:p + k]: continue
            if not AFTER.match(rest_t): continue
            if best is None or k > best[1]: best = (p, k, full)
    return best

def fix(text, options):
    hit = echo_cut(text, options)
    if not hit: return None
    p, k, full = hit
    rest = re.sub(r'^\s*(?:\.{3}|…)\s*', '', text[p + k:])
    if not rest.startswith(('.', ' ')): rest = ' ' + rest
    return text[:p] + full + rest

if __name__ == '__main__':
    n = 0
    for f in sorted(glob.glob(f'{ROOT}/subjects/*.json')):
        d = json.load(open(f)); ch = 0
        for q in d.get('quiz', []):
            we = q.get('wrongExplanations') or []
            for i, w in enumerate(we):
                if isinstance(w, str):
                    new = fix(w, q.get('options') or [])
                    if new and new != w: we[i] = new; ch += 1
        if ch and '--apply' in sys.argv: save_json(f, d)
        n += ch; print(f.split('/')[-1], ch)
    print('wrong-explanation echo cuts restored from own option:', n)
