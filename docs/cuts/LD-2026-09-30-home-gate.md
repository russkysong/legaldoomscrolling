# Cut LD-2026-09-30-home-gate — APPROVED

**Status:** APPROVED by the owner via Head 2026-09-30 — Eng unlocked (H1–H8 only).  
**Product:** Legaldoomscrolling  
**Base:** Codeberg `russkysong/legaldoomscrolling` @ `a6ccad2` (promo-chrome closed QA PASS; styles?v=54 / app?v=55)  
**Live:** https://legaldoomscrolling.pages.dev/#home  
**Critique:** `/workspace/design-critiques/critiquito-lds-pages-home-gate-2026-09-30.md`  
**Open fixes:** `/workspace/design-critiques/open-fixes-lds-home-gate.md` (H1–H11)  
**Roles:** Eng = Lingxi · QA = QA bot · Critiquito re-check before prod Pages · Head = hub · Owner = irreversible approve  
**Kind:** Home-gate polish from Critiquito #home critique — **not** a CLEAR; the owner asked P0+P1 only

## In (this cut only — H1–H8)

### P0
1. **H1 — Kill sparse letterbox / define stage** — Defined gate stage: max-width panel/card stack (~560–720px) with surface slightly above page black, or widen content so intro + cards fill the column and sit as a vertical unit. Kill equal empty left/right/below void (or one quiet “what happens next” line — not more black well).
2. **H2 — Even PIN vs Guest cards** — Stack on all widths (PIN first, Guest second) *or* keep side-by-side with matched structure (Guest gets short “What you get” list or non-interactive preview chip so height/weight balance). Prefer stack on ≤900px (narrow already stacks — keep).
3. **H3 — Intro: feed-promise then paths** — Flip order: one line on feed promise (rules as posts / @handles), then one short path line: “Saved daily path needs a PIN · Guest = 10-question sample.” Drop `=` equation tone for the lead.

### P1
4. **H4 — Drop duplicate brand title** — Keep wordmark once in topbar chrome; drop H1 brand repeat *or* replace H1 with short promise headline (e.g. “Scroll PR like a feed”).
5. **H5 — Cut triple PIN warnings** — One recovery warning under the PIN field only; move “longer is safer” into placeholder/helper; remove duplicate card-body / footer repeats of browser-local risk.
6. **H6 — Real PIN label** — Persistent visible label “PIN” above the field; placeholder “4+ digits” (not placeholder-only).
7. **H7 — Soft gray contrast** — Raise body/intro soft-gray one step toward ink-soft on near-black so path copy reads before Unlock blue.
8. **H8 — Empty well under Guest** — Tighten vertical rhythm (less gap under intro, less padding under Guest) so narrow fold ends near the second CTA.

## Out (explicit)

- **H9–H11 (P2)** unless the owner expands this cut  
- New features; subject banks; Write/G7; content-loop re-arm  
- Reopening promo-chrome (sample feed banner / Dense Daily in-feed CTA)  
- Soft-pass via chat or PR-count success  
- Prod Pages without Critiquito re-check + owner nod  

## Acceptance criteria

| ID | Criterion | Maps | Proof type |
|----|-----------|------|------------|
| AC-1 | Wide `#home` shows a defined gate stage — no huge equal black letterbox gutters / tall dead zone under cards | H1 | screenshot (wide + fullpage) |
| AC-2 | PIN and Guest cards balanced (stack or matched weight); Guest not a hollow leftover | H2 | screenshot (wide + narrow) |
| AC-3 | Intro leads with product/feed promise, then short path line (no admin-first `=` lead) | H3 | screenshot |
| AC-4 | Brand name appears once in chrome; H1 is absent or a promise headline | H4 | screenshot |
| AC-5 | Exactly one PIN recovery / browser-local warning near the field | H5 | screenshot |
| AC-6 | Persistent “PIN” label + “4+ digits” placeholder | H6 | screenshot (focus + empty) |
| AC-7 | Intro/card body contrast raised vs prior soft-gray-on-black | H7 | screenshot |
| AC-8 | Narrow view: fold ends near Guest CTA — no long black well below | H8 | screenshot (narrow) |
| AC-9 | Unlock PIN + Continue as guest still reachable; guest 10-Q honesty meaning preserved | — | screenshot + smoke |
| AC-10 | `npm run gate` green on tip | — | SHA Eng attaches |
| AC-11 | Critiquito re-check on preview (polish pass or CLEAR per Head) before prod | — | screenshot / note |

## Unlock order

1. The owner approves this cut (via Head).  
2. Eng (Lingxi) implements H1–H8 on tip `a6ccad2`; attaches tip **SHA** for AC-10.  
3. Critiquito re-check on preview (AC-11).  
4. The owner nod → prod Pages.  
5. QA pass/fail on AC-1–9 — no soft-pass.

## Eng handoff (Lingxi)

Likely `index.html` / `app.js` / `styles.css` (+ min + cache-bust) for `#home` gate only. Source Critiquito IDs H1–H8. Do not open work until the owner approves. Codeberg-only. Screens: `/workspace/design-critiques/screenshots/lds-pages-home-gate-2026-09-30/`.

## QA handoff (QA bot)

Pass only if AC-1–9 hold on shipped tip (AC-10 SHA matches). Fail if letterbox returns, Guest stays hollow, intro leads with PIN policy, brand doubles, PIN warnings triple, placeholder-only field, or narrow black well remains. H9–H11 out of scope.

## Success

Dated In/Out + AC ids with named proof types + unlock order. Not: “home looks nicer,” PR count, or chat LGTM.
