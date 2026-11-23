"""Round 3 (QA HR19 round 2 follow-up). The WTE generator pad ", so X could use that theory against Y to control '...' on this
record" balances distractor length; stripping it from options (round2 step A) made the correct answer >=50 chars longer than
every distractor in 118 questions, which tests/validate-quiz-padding.mjs rejects as a length tell. So:
  1. options: put the origin/main text back wherever the strip opened a length tell (distractors only; answer keys untouched);
  2. options: a word cut inside the pad's quoted stem chunk ("... a spe on this record") is completed from the same
     question's stem/options (repo text only; skipped when no exact context match);
  3. wrong-answer explanations: the pad is removed ("<option core> fails on these facts. ..."), so no explanation carries it.
Run after round2_hist.py, from scripts/devtools/truncation-repair/."""
import json, re, subprocess, os
from common import save_json, ROOT, BASE
THEORY = re.compile(r",? so [A-Z][\w'’.]*(?: [A-Z][\w'’.]*)* could use that theory against [A-Z][\w'’.]*(?: [A-Z][\w'’.]*)* to control ")
P = os.path.join(ROOT, "subjects/wte.json")
def length_tell(q):
    L = [len(o) if isinstance(o, str) else 0 for o in q["options"]]; c = q["correct"]
    return L[c] - max(l for i, l in enumerate(L) if i != c) >= 50
def run():
    main = {q["id"]: q for q in json.loads(subprocess.check_output(["git", "show", f"{BASE}:subjects/wte.json"], cwd=ROOT))["quiz"]}
    D = json.load(open(P)); n = {"restored": 0, "completed": 0, "we": 0}
    for q in D["quiz"]:
        m = main.get(q["id"])
        if m and len(m["options"]) == len(q["options"]) and length_tell(q):
            for i, (mo, ho) in enumerate(zip(m["options"], q["options"])):
                t = THEORY.search(mo) if i != q["correct"] and isinstance(mo, str) else None
                if t and mo[:t.start()].rstrip(" ,;:") == ho: q["options"][i] = mo; n["restored"] += 1
        src = " ".join([q.get("stem", "")] + [s for s in q["options"] if isinstance(s, str)])
        for i, o in enumerate(q["options"]):
            if not isinstance(o, str) or not THEORY.search(o): continue
            for f in re.finditer(r"(\w+)(?= on this record)", o):
                w = f.group(1); ctx = o[max(0, f.start() - 30):f.end()]; k = src.find(ctx)
                if k < 0: continue
                e = k + len(ctx)
                while e < len(src) and (src[e].isalnum() or src[e] in "-’'"): e += 1
                full = src[k + len(ctx) - len(w):e].rstrip("’'")
                if full != w and src[k + len(ctx):k + len(ctx) + 1].isalpha() and not re.search(r"\b" + re.escape(w) + r"\b", src.replace(o, "")):
                    q["options"][i] = o[:f.start()] + full + o[f.end():]; n["completed"] += 1
        for j, w in enumerate(q.get("wrongExplanations") or []):
            t = THEORY.search(w) if isinstance(w, str) else None
            if not t: continue
            e = w.find(" fails on these facts", t.end())
            if e < 0: e = w.find(" is not the governing", t.end())
            if e >= 0: q["wrongExplanations"][j] = w[:t.start()].rstrip(" ,;:") + w[e:]; n["we"] += 1
    save_json(P, D); print("round3_theory:", n)
if __name__ == "__main__": run()

# UNRECOVERABLE civpro options where an earlier pass left a period after the cut (and, for u4-06, borrowed "as" from a
# sibling question). Put them back to main's words with the dot padding removed and no period: the cut stays visible.
CUT_NO_PERIOD = {("q-cp-sj-timing-5", 3): "any time before", ("q-cp-supp-limits-u4-06", 1): "mandatory through judgment",
                 # main had a stock pad + period after these cuts; strip it so the cut is not dressed up as a sentence
                 ("q-cs-1", 0): "law warrants te", ("q-cp-supp-limits-u4-09", 3): "state claims con"}
def cut_no_period():
    P2 = os.path.join(ROOT, "subjects/civpro.json"); D = json.load(open(P2)); n = 0
    for q in D["quiz"]:
        for (qid, i), end in CUT_NO_PERIOD.items():
            if q["id"] == qid:
                o = q["options"][i]; k = o.rfind(end)
                if k >= 0 and o[k + len(end):] != "": q["options"][i] = o[:k + len(end)]; n += 1
    save_json(P2, D); print("cut_no_period:", n)
if __name__ == "__main__": cut_no_period()
