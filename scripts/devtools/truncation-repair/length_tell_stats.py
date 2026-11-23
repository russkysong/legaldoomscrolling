"""Length-tell stats for MC quiz items: share of questions whose correct option is the longest, and the number whose
correct option is at least 50 characters longer than the next-longest option.
  python3 length_tell_stats.py [REF ...]     (REF = a git ref, or WORKTREE for the files on disk; default WORKTREE)
  --exclude FILE.json   skip questions listed in FILE.json (a list of "subject/qid" strings, e.g. round6-held.json)
Run from the repo root or scripts/devtools/truncation-repair/."""
import json, os, subprocess, sys
ROOT = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip()
SUBJECTS = ["civpro", "pr", "evidence", "crimpro", "wte"]
def load(ref, s):
    p = f"subjects/{s}.json"
    if ref == "WORKTREE": return json.load(open(os.path.join(ROOT, p)))
    return json.loads(subprocess.check_output(["git", "-C", ROOT, "show", f"{ref}:{p}"]))
def stats(ref, s, skip=()):
    n = longest = gap50 = 0
    for q in load(ref, s).get("quiz", []):
        o, c = q.get("options"), q.get("correct")
        if not isinstance(o, list) or not isinstance(c, int) or len(o) < 2 or f"{s}/{q['id']}" in skip: continue
        n += 1
        L = [len(x) for x in o]; others = max(L[j] for j in range(len(L)) if j != c)
        longest += L[c] > others; gap50 += L[c] - others >= 50
    return n, longest, gap50
if __name__ == "__main__":
    a = sys.argv[1:]; skip = set()
    if "--exclude" in a:
        i = a.index("--exclude"); held = json.load(open(a[i + 1])); a = a[:i] + a[i + 2:]
        skip = {"/".join(k.split("/")[:2]) for k in (held["options"] if isinstance(held, dict) else held)}
    for ref in a or ["WORKTREE"]:
        for s in SUBJECTS:
            n, l, g = stats(ref, s, skip)
            print(f"{ref[:12]:12} {s:9} questions {n:5}  correct longest {l:4} ({100*l/n:.1f}%)  correct >=50 chars longer {g:4}" + (f"  (excluding {len(skip)} held questions)" if skip else ""))
