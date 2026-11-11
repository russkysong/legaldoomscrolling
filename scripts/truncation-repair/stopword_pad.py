"""Strip function-word salad padding ("... representation. but not yet all any can may did had has in on at by.")
that a length padder appended after a finished sentence. Only a tail that follows a sentence end is removed."""
import json, glob, re, sys
from common import ROOT, save_json

SW = (r"(?:but|not|yet|all|any|can|may|did|had|has|in|on|at|by|to|of|or|if|as|so|no|an|me|we|us|it|be|and|for|the|a|"
      r"from|with|upon|over|under|after|before|about|within|without|also|then|than|thus|such|into)")
TAIL = re.compile(r"(?<=[.!?])(?:\s+" + SW + r"\b\.?){6,}\s*$")

def walk(x, hits):
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(v, str):
                n = TAIL.sub("", v)
                if n != v: x[k] = n; hits.append((v[-80:], n[-60:]))
            else: walk(v, hits)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            if isinstance(v, str):
                n = TAIL.sub("", v)
                if n != v: x[i] = n; hits.append((v[-80:], n[-60:]))
            else: walk(v, hits)

if __name__ == "__main__":
    total = 0
    for f in sorted(glob.glob(f"{ROOT}/subjects/*.json")):
        d = json.load(open(f)); hits = []; walk(d, hits)
        if hits and "--apply" in sys.argv: save_json(f, d)
        for a, b in hits: print(f.split("/")[-1], "|", a, "=>", b)
        total += len(hits)
    print("function-word pad tails stripped:", total)
