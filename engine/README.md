# Local IRAC engine (absorbed into Legaldoomscrolling)

This directory is the former **IRAC Coach** offline engine: Ollama generate/grade,
MCP, Modelfile, and live eval research.

**Product UI:** https://legaldoomscrolling.pages.dev/ (Write tab).  
**Hosted AI:** `/api/generate` and `/api/write-feedback` on the Pages project.  
**Local mode:** from the Write tab, choose Local (Ollama), then:

```bash
cd engine
bash setup.sh
source .venv/bin/activate
python launch.py   # http://127.0.0.1:8787
```

Local failure must **never** fall back to Workers AI.

Frozen metrics stay separate:

- Site: `npm run gate` at repo root
- Engine: `cd engine && pytest tests/` (and optional live Ollama evals)

Canonical remote for the product: Codeberg `russkysong/legaldoomscrolling`.
The sibling `../irac-coach` checkout is an archived stub (Pages landing only). Develop here.
