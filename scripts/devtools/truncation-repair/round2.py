"""Second repair round (QA HR19, 2026-10-18): cuts the first scanner missed.
A  WTE generator pad ", so X could use that theory against Y to control <stem cut> on this record, which skips ..."
   is stripped from options and from the explanations that echo them (same treatment as 3a42718).
B  option pad salad after a finished sentence ("... clear error. in this considering preserved objections ca.")
   and a trailing "on these." pad remnant are stripped back to the sentence.
C  options still cut are completed from every revision of the same question on every ref, then from the
   all-refs corpus; anything else is left as-is (UNRECOVERABLE) without an added period.
D  wrong-answer explanations that echo a changed option are re-echoed.
Run: TRUNC_WORK=<dir built with TRUNC_BASE=--all> python3 round2.py [--apply]"""
import json, os, re, sys, pickle, subprocess, collections
from common import ROOT, WORK, save_json, sentence_end, BANNED, MARK, is_filler_continuation, corpus_complete, pick

THEORY = re.compile(r",? so [A-Z][\w'’.]*(?: [A-Z][\w'’.]*)* could use that theory against [A-Z][\w'’.]*(?: [A-Z][\w'’.]*)* to control ")
SALAD = set("""in this on the considering preserved objections objection as framed by parties party based chronological docket
history given briefing under governing procedural procedure standard light of concrete requested remedy timing and
prejudice facts these record posture for dispute presented here carefully issues t i a findings""".split())
SENT_THEN_LOWER = re.compile(r"(?<=[a-z0-9)’'\"])\.\s+(?=[a-z])")

def salad_tail(tail):
    toks = re.findall(r"[A-Za-z]+", tail)
    if not toks: return False
    for i, w in enumerate(toks):
        w = w.lower()
        if w in SALAD: continue
        if i == len(toks) - 1 or any(s.startswith(w) for s in SALAD if len(s) > len(w)): 
            if any(s.startswith(w) for s in SALAD): continue
        return False
    return True

def strip_salad(o):
    for m in SENT_THEN_LOWER.finditer(o):
        if salad_tail(o[m.end():]): return o[:m.start() + 1]
    m = re.search(r"\s+(?:under\s+)?on these\.?$", o)
    if m and len(o[:m.start()].split()) > 4: return o[:m.start()].rstrip(" ,;") + "."
    return o

def scan():
    p = os.path.join(WORK, "round2-scan.json")
    with open(p, "w") as fh: subprocess.run(["node", os.path.join(ROOT, "scripts/check-truncated-text.mjs"), "--json"], stdout=fh)
    return [f for f in json.load(open(p))["findings"] if not f["excepted"]]

def norm(s):
    o, ix = [], []
    for i, ch in enumerate(s):
        if ch.isalnum(): o.append(ch.lower()); ix.append(i)
    return "".join(o), ix

FILES = ["civpro", "crimpro", "evidence", "pr", "wte", "family", "mpt"]

if __name__ == "__main__":
    DB = {f: json.load(open(os.path.join(ROOT, f"subjects/{f}.json"))) for f in FILES}
    Q = {(f, q["id"]): q for f in FILES for q in DB[f].get("quiz", [])}
    log = collections.Counter(); changes = []

    def set_opt(f, q, i, new, how):
        old = q["options"][i]
        if new == old: return
        q["options"][i] = new; log[how] += 1; changes.append((f, q["id"], i, how, old, new))
        oh = old.rstrip(" .")
        for j, w in enumerate(q.get("wrongExplanations") or []):
            if isinstance(w, str):
                for pre in ("", "This option fails: "):
                    if w.startswith(pre + oh) and not w.startswith(pre + new.rstrip(" .") + new[len(new.rstrip(' .')):]) :
                        q["wrongExplanations"][j] = pre + new.rstrip(" .") + w[len(pre + oh):]; log["D re-echo"] += 1; break

    # A: WTE theory pad
    for (f, qid), q in Q.items():
        for i, o in enumerate(q.get("options") or []):
            if isinstance(o, str):
                m = THEORY.search(o)
                if m: 
                    q["options"][i] = o[:m.start()].rstrip(" ,;:"); log["A option theory pad"] += 1; changes.append((f, qid, i, "A", o, q["options"][i]))
        for j, w in enumerate(q.get("wrongExplanations") or []):
            if isinstance(w, str):
                m = THEORY.search(w)
                if m:
                    e = w.find(" fails on these facts", m.end())
                    if e < 0: e = w.find(" is not the governing", m.end())
                    if e >= 0: q["wrongExplanations"][j] = w[:m.start()].rstrip(" ,;:") + w[e:]; log["A explanation theory pad"] += 1
                    else: log["A explanation theory pad: shape not matched"] += 1

    # B: salad tails
    for (f, qid), q in Q.items():
        for i, o in enumerate(q.get("options") or []):
            if isinstance(o, str):
                n = strip_salad(o)
                if n != o: set_opt(f, q, i, n, "B salad tail")

    for f in FILES: save_json(f"subjects/{f}.json", DB[f])
    open(os.path.join(WORK, "round2-AB.json"), "w").write(json.dumps(changes, ensure_ascii=False, indent=1))

    # C: history / corpus completion for still-flagged options
    KH = pickle.load(open(os.path.join(WORK, "keyhist.pkl"), "rb"))
    POOL = open(os.path.join(WORK, "corpus.txt")).read()
    unrec = []
    for fd in scan():
        file, key = fd["id"].split("#", 1)
        parts = key.split("/")
        if parts[0] != "quiz" or parts[2] != "options": continue
        f = file.split("/")[-1][:-5]; q = Q[(f, parts[1])]; i = int(parts[3]); T = q["options"][i]
        frag = next((r.split(":")[1] for r in fd["reasons"] if r.startswith("fragment-before-pad")), None)
        if frag:
            k = [m for m in re.finditer(r"\b" + re.escape(frag) + r"\b", T)][-1].end(); anchor = T[:k]; need_letter = True
        else:
            anchor = re.sub(r"[\s.…]+$", "", T); need_letter = False
        na, _ = norm(anchor); cands = collections.Counter()
        for kk, vals in KH.get(file, {}).items():
            if not kk.startswith(f"quiz/{parts[1]}/"): continue
            for H in vals:
                nh, ix = norm(H)
                if nh.startswith(na) and len(nh) > len(na):
                    pos = ix[len(na) - 1] + 1
                    if need_letter and not H[pos:pos + 1].isalpha(): continue
                    if not need_letter and not H[pos:pos + 1].isspace(): continue
                    e = sentence_end(H, pos); add = H[pos:e]
                    add = THEORY.split(add)[0]
                    if not add.strip() or MARK.search(add) or BANNED.search(add) or is_filler_continuation(add): continue
                    cands[add] += 1
        how = "C same-question history"
        if not cands:
            seg = anchor[-60:] if len(anchor) > 60 else anchor
            for c, n in corpus_complete(seg, POOL).items():
                if need_letter and not c[:1].isalpha(): continue
                if not need_letter and not c[:1].isspace(): continue
                c = THEORY.split(c)[0]
                if c.strip() and not BANNED.search(c): cands[c] += n
            how = "C corpus"
        best = pick(cands, anchor) if cands else None
        if best:
            new = strip_salad(anchor + best)
            set_opt(f, q, i, new, how)
        else:
            unrec.append(fd["id"])
    for f in FILES: save_json(f"subjects/{f}.json", DB[f])
    json.dump({"changes": changes, "unrecovered": unrec}, open(os.path.join(WORK, "round2.json"), "w"), ensure_ascii=False, indent=1)
    print(dict(log)); print("still open options:", len(unrec))
