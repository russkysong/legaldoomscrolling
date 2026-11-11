# Legaldoomscrolling — Task Routing

Read this when entering the workspace. Product law: [`CONSTITUTION.md`](CONSTITUTION.md).
Operating rules live in [`AGENTS.md`](AGENTS.md).

## Task routing

| Task | Go to | Also load |
|------|-------|-----------|
| Feed / quiz / FSRS UI | `app.js`, `index.html`, `styles.css` | `tests/run-feed-launch.mjs`, `tests/run-quiz-mode-test.mjs` |
| Subject banks | `subjects.json`, `subjects/`, `scripts/data/` | `scripts/lint-bundles.mjs`, `docs/REGRESSION.md` |
| Write generate + grade | `functions/api/generate.js`, `functions/api/write-feedback.js`, `functions/lib/prompts.js` | `tests/run-write-feedback-test.mjs`, `tests/run-generate-test.mjs` |
| Local Ollama engine | `engine/` | `engine/AGENTS.md`, never silent Workers AI fallback |
| Regression gate | `scripts/regression-gate.mjs` | `docs/REGRESSION.md` |
| Deploy | `wrangler.jsonc` | `SECURITY.md` |
| Quality research loop | `program.md` | `scripts/autoresearch_eval.py` (do not edit). Skill: `karpathy-autoresearch`. Agent: `legaldoomscrolling-autoresearch` |

## Shared resources

| Resource | Location |
|----------|----------|
| Live site | https://legaldoomscrolling.pages.dev/ |
| Regression contract | `docs/REGRESSION.md` |
| Bundle contract | `scripts/data/BUNDLE_CONTRACT.md` |
| Case brief standard (feed `case` personas + Write bridge) | `docs/CASE_BRIEF_STANDARD.md` |
| Merge / IRAC absorption | `engine/README.md` |
