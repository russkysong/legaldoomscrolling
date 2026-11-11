"""Round 2, last step: options still flagged after round2.py.
- q-cb-1/3: the continuation "a judicial ruling." is at a70faa4 (wording there: "destroy every copy").
- pad tail after a finished clause with no sentence end ("...applies in this on.", "...based on tim.") is
  stripped back to the clause; kept only if the result is no longer flagged.
- repeated pad salad on q-joint-clients-6/2 is stripped back to the claim.
- options left cut (UNRECOVERABLE) keep main's text minus pad, with no period added after the cut."""
import json, os, re, subprocess
from common import ROOT, WORK, save_json, MARK, FILLER
from round2 import SALAD, scan, FILES, norm  # noqa: E402  (re-running round2 is idempotent)

DB = {f: json.load(open(os.path.join(ROOT, f"subjects/{f}.json"))) for f in FILES}
Q = {(f, q["id"]): q for f in FILES for q in DB[f].get("quiz", [])}
MAIN = {f: json.loads(subprocess.run(["git", "show", f"origin/main:subjects/{f}.json"], cwd=ROOT, capture_output=True, text=True).stdout) for f in FILES}
MQ = {(f, q["id"]): q for f in FILES for q in MAIN[f].get("quiz", [])}
STARTERS = {"in", "on", "under", "based", "considering", "as", "given", "for"}
log = []

def reecho(q, old, new):
    oh = old.rstrip(" ."); nh = new.rstrip(" .")
    for j, w in enumerate(q.get("wrongExplanations") or []):
        if isinstance(w, str):
            for pre in ("", "This option fails: "):
                if w.startswith(pre + oh): q["wrongExplanations"][j] = pre + nh + w[len(pre + oh):]; break

def setopt(f, qid, i, new, how):
    q = Q[(f, qid)]; old = q["options"][i]
    if new != old: q["options"][i] = new; reecho(q, old, new); log.append((f, qid, i, how, old, new))

q = Q[("civpro", "q-cb-1")]; o = q["options"][3]
if o.endswith("had no right to seek."): setopt("civpro", "q-cb-1", 3, o[:-1] + " a judicial ruling.", "a70faa4 continuation")
q = Q[("pr", "q-joint-clients-6")]; o = q["options"][2]
m = re.search(r" for the breach suits(?= in this setting)", o)
if m: setopt("pr", "q-joint-clients-6", 2, o[:m.end()] + ".", "repeated pad salad")

def tail_strip(o):
    toks = list(re.finditer(r"[A-Za-z]+|\S", o.rstrip(" .")))
    for k, t in enumerate(toks):
        if t.group(0).lower() not in STARTERS: continue
        rest = [x.group(0).lower() for x in toks[k:]]
        if len(rest) < 2 or not rest[1].isalpha() or o[t.start() - 1:t.start()] != " ": continue
        if all(w in SALAD or any(s.startswith(w) for s in SALAD) for w in rest) and len(o[:t.start()].split()) >= 6:
            return o[:t.start()].rstrip(" ,;") + "."
    return o

def flagged(): return {f["id"] for f in scan()}
for f_, qid, i in [(fd["id"].split("#")[0].split("/")[-1][:-5], *fd["id"].split("#")[1].split("/")[1::2]) for fd in scan() if "/options/" in fd["id"]]:
    pass
cands = []
for fd in scan():
    file, key = fd["id"].split("#", 1); p = key.split("/")
    if p[0] != "quiz" or p[2] != "options": continue
    f = file.split("/")[-1][:-5]; i = int(p[3]); o = Q[(f, p[1])]["options"][i]; n = tail_strip(o)
    if n != o: cands.append((f, p[1], i, o, n))
for f, qid, i, o, n in cands: setopt(f, qid, i, n, "pad tail after finished clause")
for f in FILES: save_json(f"subjects/{f}.json", DB[f])
still = flagged()
for f, qid, i, o, n in cands:
    if f"subjects/{f}.json#quiz/{qid}/options/{i}" in still:   # stripping left a cut: put it back
        Q[(f, qid)]["options"][i] = n; setopt(f, qid, i, o, "revert (cut remains)")
# no period added after a cut
for fid in still:
    file, key = fid.split("#", 1); p = key.split("/")
    if p[0] != "quiz" or p[2] != "options": continue
    f = file.split("/")[-1][:-5]; i = int(p[3]); b = Q[(f, p[1])]["options"][i]
    mq = MQ.get((f, p[1])); m = mq["options"][i] if mq and i < len(mq["options"]) else None
    if m is None or not b.endswith("."): continue
    core = FILLER.sub("", MARK.sub(" ", m).rstrip(" .")).rstrip(" .")
    if b[:-1].rstrip() == core.rstrip() and not core.endswith("."):
        setopt(f, p[1], i, b[:-1].rstrip(), "drop period added after cut")
for f in FILES: save_json(f"subjects/{f}.json", DB[f])
json.dump(log, open(os.path.join(WORK, "round2-tail.json"), "w"), ensure_ascii=False, indent=1)
for x in log: print(x[0], x[1], x[2], x[3], "| …" + x[5][-90:])
