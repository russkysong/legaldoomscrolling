# IRAC Coach — Task Routing (transitional)

Product law: [`CONSTITUTION.md`](CONSTITUTION.md). Operating rules: [`AGENTS.md`](AGENTS.md).

Canonical product: **Legaldoomscrolling** Write at https://legaldoomscrolling.pages.dev/.
This repo is the transitional engine/eval tree until fully absorbed under LDS `engine/`.

## Task routing

| Task | Go to | Also load |
|------|-------|-----------|
| Prompt or grading logic | `irac_engine.py` | `models.py`, `tests/test_critical.py` |
| Product Write (hosted) | `../Legaldoomscrolling` | LDS `functions/api/`, `docs/MERGE.md` if present |
| Engine boundary / privacy defaults | `core.py` | `README.md` privacy section |
| MCP connector | `mcp_server.py` | `AGENTS.md` |
| Outline loading | `default_outlines.py`, `outlines.py` | `default_outlines/` |
| Ollama client | `llm_client.py` | `irac_engine.py` |
| Quality research loop | `program.md` | `scripts/autoresearch_eval.py` (do not edit). Skill: `karpathy-autoresearch`. Agent: `irac-autoresearch` |

## Shared resources

| Resource | Location |
|----------|----------|
| Setup | `setup.sh`, `Modelfile`, `requirements.txt` |
| Tests | `tests/test_critical.py`, `tests/test_core.py`, `tests/test_mcp_server.py`, `tests/test_outlines.py` |
| Case brief ↔ essay bridge | `docs/CASE_BRIEF_STANDARD.md` |

## Current focus

Absorb into Legaldoomscrolling. Keep offline Ollama + MCP working; do not compete as a separate consumer app.
