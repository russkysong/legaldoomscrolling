"""Round 2, history pass over the options round 1 had listed UNRECOVERABLE, searching every ref (TRUNC_BASE=--all
corpus): same-question history first, then a verbatim corpus continuation of the option's last 50 characters.
Stock pads in a continuation ("on these record facts", dot runs) are dropped; pad-only history stays unrecovered."""
import json, os, re, pickle, collections
from common import WORK, ROOT, save_json, corpus_complete, BANNED, MARK
from round2 import norm, FILES
TARGETS = [("civpro", "q-supplemental-limits-u1-09", 0), ("civpro", "q-cp-interpleader-u4-10", 0),
           ("civpro", "q-cp-alt-pleading-u4-10", 1), ("civpro", "q-otm-1", 0), ("civpro", "q-cb-2", 3)]
DB = {f: json.load(open(os.path.join(ROOT, f"subjects/{f}.json"))) for f in FILES}
Q = {(f, q["id"]): q for f in FILES for q in DB[f].get("quiz", [])}
KH = pickle.load(open(os.path.join(WORK, "keyhist.pkl"), "rb")); POOL = open(os.path.join(WORK, "corpus.txt")).read()
for f, qid, i in TARGETS:
    q = Q[(f, qid)]; T = q["options"][i]; anchor = re.sub(r"[\s.…]+$", "", T); na, _ = norm(anchor)
    cands = collections.Counter()
    for kk, vals in KH.get(f"subjects/{f}.json", {}).items():
        if not kk.startswith(f"quiz/{qid}/"): continue
        for H in vals:
            nh, ix = norm(H)
            if nh.startswith(na) and len(nh) > len(na): cands[H[ix[len(na) - 1] + 1:]] += 1
    if not cands: cands = corpus_complete(anchor[-50:], POOL)
    best = None
    for c, _ in cands.most_common():
        c = MARK.split(c)[0]; m = BANNED.search(c); c = c[:m.start()] if m else c
        c = re.split(r"\s+(?:on these record facts|on this record|on these facts|in this posture|under this standard)", c)[0]
        c = c.rstrip(" ,;\u00a0.")
        if c.strip(): best = c; break
    if best:
        new = anchor + best + "."
        print(qid, i, "| …" + new[-110:])
        oh = T.rstrip(" ."); q["options"][i] = new
        for j, w in enumerate(q.get("wrongExplanations") or []):
            if isinstance(w, str) and w.startswith(oh): q["wrongExplanations"][j] = new.rstrip(".") + w[len(oh):]
for f in FILES: save_json(f"subjects/{f}.json", DB[f])
