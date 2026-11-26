# IRAC Coach — Public Website Copy Draft

Use this as a starting point for the landing page at https://iraccoach.pages.dev/.
It reflects the current repo state: local Ollama-first engine, Codeberg canonical URL, optional MCP connector, and 144 synthetic eval fixtures.

---

## Hero

**IRAC Coach**
Local legal-writing practice engine for law students.

Generate IRAC, CRAC, CREAC, and IRREAC analyses. Grade your own answers.
Drill MBE questions. Spot issues. Generate fresh hypos. All on your machine.

[Get the engine](https://codeberg.org/russkysong/IRAC-coach)

---

## The problem

- Law students practice essays in a vacuum with no feedback.
- Bar-prep AI add-ons cost $200+/mo.
- Uploading copyrighted outlines to cloud AI violates terms and leaks study materials.
- Generic AI muddles Rule Statement with Rule Exploration.

## What you get

| Feature | How it helps |
|---|---|
| Generate IRAC/CRAC/CREAC/IRREAC | Paste a fact pattern, pick a format, get a structured analysis with citations and study tips. |
| Practice & Feedback | Write your answer; the engine grades every section against a model answer. |
| Issue Spotting | List issues you see; get caught/missed/extra coverage scoring. |
| MBE Practice | Generate original multiple-choice questions with explanations for every choice. |
| Hypo Generator | Get fresh MEE-style fact patterns on demand. |
| Live Eval Harness | Run `scripts/run_live_evals.py` to measure engine quality against 144 synthetic fixtures and export JSON reports. |

## Why IRREAC?

Standard IRAC jams the whole rule into one paragraph. **IRREAC splits it:**

- **R1 — Rule Statement**: the black-letter law + citation.
- **R2 — Rule Exploration**: how courts interpret it, majority/minority, splits.

That separation is what turns a B answer into an A.

## Privacy first

- Fact patterns, drafts, and outlines stay on your computer.
- Local Ollama backend by default — no cloud calls, no logging.
- Upload your own commercial outlines safely; `.gitignore` blocks them from commits.

## Install

```bash
git clone https://codeberg.org/russkysong/IRAC-coach.git
cd IRAC-coach
bash setup.sh
source .venv/bin/activate
python launch.py
```

Open http://127.0.0.1:23171.

## MCP connector (optional)

Connect IRAC Coach to Cursor, Codex, or any MCP-capable agent:

```bash
python mcp_server.py
```

Tools: `irac_generate`, `irac_grade`, `irac_grade_essay`, `irac_issue_spot`, `irac_hypo`, `irac_mbe`, `irac_outline_summary`.

**Privacy note:** in MCP mode the host agent can see any facts, answers, and generated responses you send to a tool. Commercial outlines are **not** injected by default.

## Supported areas

Contracts, Torts, Constitutional Law, Criminal Law, Criminal Procedure, Property, Civil Procedure, Evidence, Administrative Law, Business Associations, Family Law, Professional Responsibility.

---

*Canonical repository: https://codeberg.org/russkysong/IRAC-coach*
