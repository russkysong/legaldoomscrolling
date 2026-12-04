# Local IRAC engine (absorbed into Legaldoomscrolling)

This directory is the local **Legaldoomscrolling Write** engine: Ollama generate/grade,
MCP, Modelfile, and live eval research.

**Product UI:** https://legaldoomscrolling.pages.dev/ (Write tab).  
**Hosted AI:** `/api/generate` and `/api/write-feedback` on the Pages project.  
**Local mode:** from the Write tab, choose Local (Ollama), then:

macOS and Linux: `bash setup.sh`, then `source .venv/bin/activate`. Windows: run the same script in Git Bash. It creates the venv with `python3` or `py -3`, then sources `.venv/Scripts/activate` when that file exists.

```bash
cd engine
bash setup.sh
source .venv/bin/activate   # Windows Git Bash: source .venv/Scripts/activate
python launch.py   # http://127.0.0.1:23171
```

Local failure must **never** fall back to Workers AI.

Frozen metrics stay separate:

- Site: `npm run gate` at repo root
- Engine: `cd engine && pytest tests/` (and optional live Ollama evals)

Canonical remote for the product: Codeberg `russkysong/legaldoomscrolling`.
The old `../irac-coach` checkout only holds the iraccoach.pages.dev redirect. Develop here.
