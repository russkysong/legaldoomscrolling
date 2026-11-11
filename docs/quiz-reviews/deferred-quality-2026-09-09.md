# Deferred quality pass — 2026-09-09

Scope: finish DEFERRED items from vibe/quality `aa75817` (no volume loop).

## 1. Synthesis / navigation-meta purge
- Purged remaining abstract `Synthesis:` / meta stems across Evidence, WTE, CrimPro source banks.
- ~79 worst meta/navigation items rewritten into concrete multi-rule fact patterns (or honest relabel without `Synthesis:` prefix).
- Remaining former `Synthesis:` labels stripped; mode still assigned by compiler position.
- Embedded STEM_PAD fragments removed from sources; validator rejects `Synthesis:` stems on new subjects.

## 2. Bank-wide `wrongExplanations[]`
- Extended compiler (`arrangeParallel`) so source `wrongExplanations` survive rebuild with option arrangement.
- Generated per-distractor failure reasons for essentially all Evidence/WTE/CrimPro MC (2940/2940 = 100%).
- Validator enforces ≥85% coverage with null at correct index.

## 3. WTE (and Evidence/CrimPro) rebuild
- Rebuilt all three subject JSON from cleaned sources via `build-new-subjects`.
- Preserved feed vibe persona `energy` + post `hooks` through sources/compiler.
- Restored WTE option length balancing from prior quality JSON where sources had drifted.

## Checks
`npm test` + `npm run lint:bundles` passed.
