# Cut LD-2026-09-30-promo-chrome — APPROVED

**Status:** APPROVED by the owner via Head 2026-09-30 — Eng unlocked.  
**Product:** Legaldoomscrolling  
**Base:** Codeberg `russkysong/legaldoomscrolling` @ `52d2416` (closed cut LD-2026-09-30-feed-chrome QA PASS)  
**Live:** https://legaldoomscrolling.pages.dev/  
**Roles:** Eng = Lingxi · QA = QA bot · Critiquito CLEAR before prod Pages · Head = hub · Owner = irreversible approve  
**Kind:** polish leftovers only — **not** a new feature

## In (this cut only)

1. **Free sample banner — off For You chrome**
   - Stop injecting `.sample-banner--feed` / `guestWarmupBanner` into the For You feed header.
   - Keep guest honesty where it gates action: Quiz warm-up / cap gate, Progress guest strip, PIN unlock copy. Cap still `GUEST_WARMUP_CAP` (10); no full-adaptive bypass.
   - Demote residual promo styling on remaining banners: no dashed “promo” chrome competing with feed posts (quiet status line / existing surface tokens OK).

2. **Dense Daily — remove residual in-feed promo treatment**
   - Remove the For You in-feed Dense Daily CTA card (`.post--dense-cta` / `denseDailyCtaNode` / splice of `dense-daily-cta` near top of feed).
   - Remove “FINAL 3 WEEKS” feed-kind promo pill treatment and trap-tinted promo card chrome used only for that CTA.
   - Dense Daily **mode itself stays**: enable/disable + goal + Drill-10 chain from Progress (and session sheet / existing non-feed controls). Do not delete dense scoring, packs, or Drill-10.

3. **Tests**
   - Update `tests/run-feed-launch.mjs`: For You must **not** require `.post--dense-cta` / `.dense-daily-card`; assert those are absent on feed.
   - Guest warm-up honesty still proven on **Quiz** (banner or cap gate + Unlock PIN); do not require a feed sample banner.
   - Dense Daily enable still reachable (e.g. via `#progress` Dense Daily panel) with a smoke assert that replace the old feed-CTA click path.
   - `npm run gate` green; bump minify cache-bust if shipping min assets.

## Out (explicit)

- New features, subject banks, Write/G7, content-loop re-arm  
- Removing Dense Daily as a product mode or Drill-10 chains  
- Removing the 10-Q guest cap / Unlock PIN gate  
- Soft-pass via chat or PR-count success  
- Prod Pages without Critiquito CLEAR + owner nod  
- Scope creep beyond the two Critiquito leftover surfaces named above  

## Acceptance criteria

| ID | Criterion | Proof type |
|----|-----------|------------|
| AC-1 | Guest For You feed has **no** `.sample-banner--feed` (and no full promo sample card atop the feed) | screenshot (guest For You) |
| AC-2 | Guest Quiz still shows warm-up / free-sample honesty with cap counts; exhausted guest still hits Unlock PIN gate with no more stems | screenshot (quiz) + fixture: `tests/run-feed-launch.mjs` guest cap path |
| AC-3 | For You has **no** `.post--dense-cta` / in-feed Dense Daily promo card / FINAL 3 WEEKS pill | screenshot (For You mid-feed) |
| AC-4 | Dense Daily still toggleable from Progress; when on, dense goal / Drill-10 chain controls work | screenshot (`#progress` Dense Daily panel) |
| AC-5 | `npm run gate` green on cut tip | SHA Eng attaches |
| AC-6 | Critiquito LIVE CLEAR on preview before prod | screenshot (CLEAR verdict) |

## Unlock order

1. The owner approves this cut (via Head).  
2. Eng (Lingxi) implements In list on tip `52d2416`; attaches tip **SHA** for AC-5.  
3. Critiquito CLEAR on preview (AC-6).  
4. The owner nod → prod Pages.  
5. QA pass/fail on AC-1–4 against live/preview — no soft-pass.

## Eng handoff (Lingxi)

Touch primarily `app.js` (+ minify), `styles.css` (+ minify), `tests/run-feed-launch.mjs`, cache-bust in `index.html`. Do not open work until the owner approves. Codeberg-only. Prior cut file: `docs/cuts/LD-2026-09-30-promo-chrome.md`.

## QA handoff (QA bot)

Pass only if AC-1–4 hold on the shipped tip (AC-5 SHA matches). Fail if sample banner returns on For You or Dense Daily promo card returns in-feed. Critiquito CLEAR is separate before prod.

## Success

Dated In/Out + AC ids with named proof types + unlock order. Not: “cleaned up promos,” PR count, or chat LGTM.
