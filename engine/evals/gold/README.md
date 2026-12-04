# Gold eval protocol (Phase 1 harness + human scoring)

Legaldoomscrolling Write is the primary writing product. The local engine is the
offline counterpart. Shared: exercises, supplied-reference grading, rubric,
feedback shape. Different: hosted Workers AI vs local Ollama.

Do not point Write at `core.grade`. That function generates a fresh reference.
Write grades against a pre-written model answer (`evals.write_grade` /
`core.grade_against_reference`). MPT requires the closed-universe library.

Representative Write cases (before the 60-case gold set):

- `evals/write/family_layers.json` — Family Law IRAC
- `evals/write/mpt_linden.json` — MPT closed-universe

The live harness in `scripts/run_live_evals.py` measures **corpus-isolated**
outline injection for generate quality: `none` vs `bundled` (repo
`default_outlines/*.txt` only). It never reads:

- `~/.legaldoomscrolling/private_outlines/`
- `~/.legaldoomscrolling/default_outlines/` (user regenerations)

Scoring quote checks receive that bundled text explicitly. They do not call
`default_outlines.load()`.

## Automatic gates (harness)

- Keyword issue/rule coverage via `evals/scoring.py`
- Schema-valid JSON **without** repair (`clean_completion`)
- Nonempty required sections
- Repaired / partial / `done_reason=length` JSON → fail the **row** (not a clean pass)
- Token admission: facts are never clipped; outline excerpts are kept or dropped
  as complete `##` rule units; oversized facts are rejected
- Metadata logged: prompt version, fixture hash, outline corpus hash, Modelfile
  sha256, installed model identity (`model_digest` vs `parent_tag`,
  quantization, FROM, num_ctx, size), tokens including
  `prompt_eval_cached_count`, `done_reason`, `first_call` (first call in the
  run, not a controlled cold load), admission report, possible input truncation
  heuristic, prompt/excerpt hashes, raw response

## Human gold set (60 cases — not automated yet)

Target: 5 case types × 12 areas; 36 development / 24 locked holdout.
Cover IRAC/CRAC/CREAC/IRREAC **and** Write Family/MPT supplied-reference cases.
Do not treat historical Modelfile few-shots as gold.

Until that set exists, use `evals/fixtures.json` with:

```bash
python scripts/run_live_evals.py --outline-source pair --limit 5 \
  --json-out evals/artifacts/pair-smoke-after-p0b.json
```

Keep `evals/artifacts/pair-before-p0b.json` as the Phase 0 **before** record.
Keyword failures on that run do not establish that outlines help or hurt.

`setup.sh` no longer silently uses `qwen3.5:9b-mlx`. The planned base is
`qwen3.5:9b`. To use the currently installed 8.9 GB nvfp4 tag:

```bash
IRAC_BASE_MODEL=qwen3.5:9b-mlx bash setup.sh
```

Human rule scores (0–4) and citation audits live outside this harness and are
required before accepting launcher `outline_source=default`. The launcher
`"default"` remains experimental. Hosted Write stays on Workers AI until a
later optional localhost mode; that mode must not silently fall back to cloud.

## Automatic gates (harness)

- Keyword issue/rule coverage via `evals/scoring.py`
- Schema-valid JSON **without** repair (`clean_completion`)
- Nonempty required sections
- Repaired / partial / `done_reason=length` JSON → fail the **row** (not a clean pass)
- Token admission: facts are never clipped; outline excerpts are kept or dropped
  as complete `##` rule units; oversized facts are rejected
- Metadata logged: prompt version, fixture hash, outline corpus hash, Modelfile
  sha256, installed model identity (`model_digest` vs `parent_tag`,
  quantization, FROM, num_ctx, size), tokens including
  `prompt_eval_cached_count`, `done_reason`, `first_call` (first call in the
  run, not a controlled cold load), admission report, possible input truncation
  heuristic, prompt/excerpt hashes, raw response

## Human gold set (60 cases — not automated yet)

Target: 5 case types × 12 areas; 36 development / 24 locked holdout.
Cover IRAC/CRAC/CREAC/IRREAC. Do not treat historical Modelfile few-shots as gold.

Until that set exists, use `evals/fixtures.json` with:

```bash
python scripts/run_live_evals.py --outline-source pair --limit 5 \
  --json-out evals/artifacts/pair-smoke-after-p0b.json
```

Keep `evals/artifacts/pair-before-p0b.json` as the Phase 0 **before** record.
Keyword failures on that run do not establish that outlines help or hurt.

`setup.sh` no longer silently uses `qwen3.5:9b-mlx`. The planned base is
`qwen3.5:9b`. To use the currently installed 8.9 GB nvfp4 tag:

```bash
IRAC_BASE_MODEL=qwen3.5:9b-mlx bash setup.sh
```

Human rule scores (0–4) and citation audits live outside this harness and are
required before accepting launcher `outline_source=default`. The launcher
`"default"` remains experimental.
