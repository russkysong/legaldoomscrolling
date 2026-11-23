"""Outcome A for QA HR19 r5 B1 (the owner's call): revert the 75 held round-6 cuts (round6-held.json) to main's text.
  - each option goes back to its text at main 09c194f (checked against round6_hist.py's "before": text or sha256);
  - each one that check-option-history then flags gets an OUT OF SCOPE entry in scripts/option-history-exceptions.json
    (moved to the owner's length-matched follow-up PR, like the WTE filler);
  - round6-held.json decision becomes "A", so round6_hist.py / run-all.sh no longer apply these 75.
Run from the repo root:  python3 scripts/devtools/truncation-repair/hold_a_revert.py   (idempotent; afterwards run npm test)."""
import hashlib, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import save_json, ROOT
import round6_hist
HELD = "scripts/devtools/truncation-repair/round6-held.json"; EXC = "scripts/option-history-exceptions.json"
REASON = ("OUT OF SCOPE (owner, outcome A of QA HR19 r5 B1): main's padded text kept; cutting the stock pad created a length tell, "
          "so this wrong answer moves to the length-matched rewrite in the follow-up PR")
sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
def main():
    h = json.load(open(os.path.join(ROOT, HELD)))
    keys = [tuple(k.split("/")[:2]) + (int(k.split("/")[2]),) for k in h["options"]]
    base = json.loads(subprocess.check_output(["git", "-C", ROOT, "show", f"{h['main']}:subjects/civpro.json"]))
    M = {q["id"]: q for q in base["quiz"]}
    P = "subjects/civpro.json"; D = json.load(open(os.path.join(ROOT, P))); Q = {q["id"]: q for q in D["quiz"]}
    n = 0
    for (f, qid, i) in keys:
        assert f == "civpro"
        mode, before, after, src = round6_hist.FIX[(f, qid, i)]
        main_text = M[qid]["options"][i]
        assert (sha(main_text) == before[7:]) if mode == "PREFIX" else (main_text == before), f"{qid}/{i}: main text differs from round6 'before'"
        o = Q[qid]["options"][i]
        if o == main_text: continue
        expect = (main_text[:after].rstrip() + ".") if mode == "PREFIX" else after
        if o != expect: sys.exit(f"hold_a_revert: {qid}/{i} changed since round 6; resolve by hand")
        Q[qid]["options"][i] = main_text; n += 1
    save_json(P, D)
    if not str(h["decision"]).startswith("A"): h["decision"] = "A"   # a recorded decision ("A (revert; …)") is left as written
    save_json(HELD, h)
    # OUT OF SCOPE exceptions for the ones the history check flags
    X = json.load(open(os.path.join(ROOT, EXC))); E = X["exceptions"]
    out = json.loads(subprocess.check_output(["node", os.path.join(ROOT, "scripts/check-option-history.mjs"), "--json"], cwd=ROOT))
    flagged = {f["id"] for f in out["findings"]}
    added = 0
    for (f, qid, i) in keys:
        k = f"subjects/{f}.json#quiz/{qid}/options/{i}"
        if k in flagged:
            E[k] = {"sha256": sha(Q[qid]["options"][i]), "correct": Q[qid]["correct"] == i, "reason": REASON}; added += 1
        else: E.pop(k, None)
    X["exceptions"] = dict(sorted(E.items())); save_json(EXC, X)
    print(f"hold_a_revert: {n} options reverted to main, {added} OUT OF SCOPE exceptions, round6-held decision {h['decision']}")
if __name__ == "__main__": main()
