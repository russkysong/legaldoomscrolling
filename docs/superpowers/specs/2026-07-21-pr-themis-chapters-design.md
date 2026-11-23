# PR Themis Chapter Alignment — Design Spec

**Date:** 2026-07-21  
**Status:** Draft — awaiting user approval  
**Goal:** Restructure Professional Responsibility content into 11 Themis-aligned chapters, fill MPRE-tested gaps (especially Judicial Conduct), and keep the existing 10-question / 3-5-2 quiz contract per rule.

## Problem

Live PR bank (`subjects/pr.json`) has **104 rules in 7 units** with strong lawyer-side coverage but:

- No **Model Code of Judicial Conduct** track (Themis Ch 11; NCBE ~2–8% of exam).
- Missing dedicated rules for high-yield but untagged MRs: **4.1, 4.4, 6.1, 6.3–6.5, 7.4, 7.5**.
- Unit labels (“Unit 1–7”) do not match Themis chapter mental model students use for MPRE prep.

## Success criteria

1. Every existing **104** rule remapped to **chapter 1–11** (no rule dropped; no quiz/post breakage).
2. **~15 new rules** added with feed posts + **10 questions each** (3 variant / 5 transfer / 2 synthesis).
3. Feed unit chips show **“Ch 1 … Ch 11”** for PR (CivPro stays “Unit N”).
4. `npm test` passes; validator allows PR chapters 1–11.
5. Chapter 11 covers core judicial topics NCBE lists: independence, disqualification, ex parte communications, extrajudicial activities, gifts, reporting misconduct.

## Non-goals

- Themis Ch 12 “MPRE Practice” (practice exams, not rule content).
- Re-authoring existing 1,040 quiz questions unless stem-cite or validator fixes require it.
- CivPro changes.
- Product/UX redesign beyond chapter chip labels and progress copy.

## NCBE / Themis exam weights (Ch 1 slide)

Themis Ch 1 “The Test” shows NCBE topic percentages. Our chapter sizing should roughly track these bands (rule count ≠ exam %, but heavy topics deserve more rules):

| NCBE topic | Exam % | Our chapter | Current rules | After expansion |
|------------|--------|-------------|---------------|-----------------|
| Conflicts of interest | **12–18%** | Ch 7 | 24 | 24 |
| Litigation & advocacy | **10–16%** | Ch 9 | 11 | **13** (+4.1, 4.4) |
| Client–lawyer relationship | **10–16%** | Ch 4 | 9 | **11** (+7.4, 7.5) |
| Competence & malpractice | **6–12%** | Ch 8 | 4 | 4 |
| Client confidentiality | **6–12%** | Ch 6 | 29 | 29 |
| Regulation of profession | **6–12%** | Ch 2–3 | 9 | **13** (+6.1, 6.3–6.5) |
| Different roles of lawyer | **4–10%** | Ch 10 | 9 | 9 |
| Communications (MR 7.x) | **4–10%** | Ch 4 | 3 (7.1–7.3) | **5** (+7.4, 7.5) |
| Transactions w/ non-clients | **2–8%** | Ch 9 | partial | **+4.1, 4.4** |
| Safekeeping funds/property | **2–8%** | Ch 5 | 1 (1.15) + fees | 6 |
| Judicial conduct | **2–8%** | Ch 11 | 0 | **8** |
| Duty to public / pro bono | **2–4%** | Ch 3 | 2 | **6** (+6.1, 6.3–6.5) |

**Takeaway:** We are already **over-weighted on Ch 6 confidentiality** (29 rules vs 6–12% exam) and **right-sized on Ch 7 conflicts** (heaviest exam slice). The expansion correctly targets **under-covered slices**: judicial (2–8%), public duties (2–4%), transactions with third persons (2–8%), and dedicated 7.4/7.5.

Ch 1 should include a **`mpre-exam-map`** meta rule (sources tested, weight bands, key vocabulary) so the feed mirrors Themis’s opening “what is tested” slide—not just admission/sources.

## Chapter map (104 existing rules)

| Ch | Themis-style title | Rules | Notes |
|----|-------------------|-------|-------|
| **1** | The Test & Sources | 3 + **1 new** | `mr-sources`, `mr-admission`, `informed-consent`, **`mpre-exam-map`** |
| **2** | Regulation of the Profession | 7 | 8.1, 8.4, 8.5, 5.5, 5.1–5.3, 5.4 |
| **3** | Duties to the Public & System | 2 + **4 new** | 8.3, 6.2 + **6.1, 6.3, 6.4, 6.5** |
| **4** | Lawyer–Client Relationship | 9 + **2 new** | formation, 1.2, 1.14, 1.16, 7.1–7.3 + **7.4, 7.5** |
| **5** | Fees & Safekeeping | 6 | 1.5, 1.15, 1.8(h) |
| **6** | Confidentiality & Privilege | 29 | all current Unit 4 confidentiality/privilege/work-product |
| **7** | Conflicts of Interest | 24 | all current Unit 6 |
| **8** | Competence & Malpractice | 4 | 1.1, 1.3, 1.4, malpractice |
| **9** | Fairness & Litigation | 11 + **2 new** | 3.1, 3.3–3.6, 4.2, 4.3, negotiator + **4.1, 4.4** |
| **10** | Different Roles & Firms | 9 | 1.0(c), 1.17, 5.6, 5.7, 2.1, 2.3, 2.4, 3.8, 3.9 |
| **11** | Judicial Ethics | **0 + 8 new** | new CJC track (below) |

**Totals after expansion:** ~120 rules, ~1,200 quiz questions (+160).

### Themis sidebar alignment (Ch 2–3)

Themis splits “Regulation of the Legal Profession” across **Ch 2 and Ch 3**. Our map mirrors that:

- **Ch 2:** disciplinary framework, UPL, firm structure (8.x, 5.x)
- **Ch 3:** reporting, appointments, pro bono, legal-services orgs, law reform, political contributions (6.x, 8.3)

## New rules to author

### Lawyer-side gaps (7)

| id | cite | short | chapter |
|----|------|-------|---------|
| `mr-4.1-truthfulness` | MR 4.1 | Truthfulness in statements to others | 9 |
| `mr-4.4-third-persons` | MR 4.4 | Respect for rights of third persons | 9 |
| `mr-6.1-pro-bono` | MR 6.1 | Voluntary pro bono service | 3 |
| `mr-6.3-legal-services` | MR 6.3 | Nonprofit / legal services organizations | 3 |
| `mr-6.4-law-reform` | MR 6.4 | Law reform affecting client interests | 3 |
| `mr-6.5-political` | MR 6.5 | Political contributions for engagements | 3 |
| `mr-7.4-other-clients` | MR 7.4 | Communication with another lawyer's clients | 4 |
| `mr-7.5-firm-names` | MR 7.5 | Firm names and letterheads | 4 |

*(Ch 1 adds `mpre-exam-map`: NCBE weight bands, Model Rules + Judicial Code as tested sources, key MR 1.0 terms.)*

### Judicial conduct — Chapter 11 (8)

| id | cite | short |
|----|------|-------|
| `cjc-independence` | CJC Canon 1 | Judicial independence & integrity |
| `cjc-disqualification` | CJC Canon 2–3 | When a judge must disqualify |
| `cjc-ex-parte` | CJC Canon 2B | Ex parte communications |
| `cjc-extrajudicial` | CJC Canon 4 | Extrajudicial activities |
| `cjc-gifts` | CJC Canon 4 | Gifts, loans, and financial dealings |
| `cjc-reporting` | CJC Canon 3D | Reporting lawyer/judge misconduct |
| `cjc-character-witness` | CJC Canon 4 | Testifying as character witness |
| `cjc-practice-law` | CJC Canon 4 | Practicing law / political activity limits |

## Content contract (unchanged)

Each rule (new and existing):

- ≥1 feed post linked via `linkedPostId` on quiz questions.
- Exactly **10** quiz questions: **3** `variant`, **5** `transfer`, **2** `synthesis`.
- Stems ≥300 chars, end with `?`, no `Rule N` / `§` / `U.S.C.` in stem.
- Options: 4 choices; no stock rank pads; correct index not a length tell >40% globally.

Author → `node scripts/check/audit-quiz-bank.mjs` per rule batch → validate → merge.

## Code / schema changes

| File | Change |
|------|--------|
| `subjects/pr.json` | Remap `unit` 1→11 on all rules; add rules/posts/quiz for new content |
| `tests/validate-subjects.mjs` | `allowedUnits.pr`: `[1..11]` |
| `app.js` | PR feed chips: label **“Ch N”** instead of “Unit N”; progress copy matches |
| `subjects/pr.json` `meta` | topic/version bump |

No picker or quiz-mode schema changes.

## Implementation waves (recommended)

1. **Wave A — Remap only:** Change `unit` on 104 rules; UI “Ch” labels; validator 1–11. Ship + verify feed filters. Zero new content.
2. **Wave B — Lawyer gaps:** Author 7 rules (Ch 3, 4, 9) + 70 questions + posts.
3. **Wave C — Judicial ethics:** Author 8 rules (Ch 11) + 80 questions + posts.
4. **Wave D — Deploy:** `npm test`, push Codeberg, Cloudflare Pages via `git archive` + `wrangler`.

Work in feature branch / worktree; prior PR content freeze (`4c3b6dc8…`) is superseded by this explicit expansion request.

## Risks

- **Scope:** ~150 new questions is a multi-session authoring effort (similar scale to one CivPro unit).
- **Chapter 6 size:** 29 rules — acceptable; matches Themis “Confidentiality” weight.
- **Judicial overlap:** 8.3 / CJC reporting — keep distinct posts; cross-link in explanations only.

## Open questions

None blocking — Ch 1 will include `mpre-exam-map` per Themis weight slide.

---

**Approval:** User selected 11-chapter restructure. Confirm spec before implementation plan.
