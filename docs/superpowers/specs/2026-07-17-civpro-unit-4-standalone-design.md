# Civil Procedure Unit 4 Standalone Export Design

## Objective

Create one offline, self-contained HTML file titled **Civil Procedure — Unit 4 Outline**. It preserves the recognizable Legaldoomscrolling feed-and-quiz experience while including only the current Civil Procedure Unit 4 curriculum.

## Curriculum boundary

The export contains the 17 rules currently marked `unit: 4` in `subjects/civpro.json`, grouped in this teaching order:

1. **Chapter 13 — Joinder**
   - joinder of claims and parties;
   - required parties;
   - counterclaims and crossclaims;
   - impleader, intervention, and interpleader.
2. **Chapter 14 — Supplemental Jurisdiction**
   - the Unit 4 supplemental-jurisdiction limits rule.
3. **Chapter 15 — Pleadings**
   - Rule 8 pleading, plausibility, fraud particularity, Rule 12 defenses, and alternative pleading.
4. **Chapter 16 — Amending Pleadings**
   - amendment as of course/by leave, relation back, and amendments conforming to the evidence.

No other Civil Procedure unit and no Professional Responsibility content may appear.

## Output

- File: `exports/civpro-unit-4-outline.html`
- A single HTML document with inline CSS, inline JavaScript, embedded Unit 4 data, and embedded image data URIs.
- No runtime fetches, external stylesheets, external scripts, manifests, service workers, or remote fonts.
- It must open directly from disk and work without a server or network connection.

## Interface

The page uses the existing Legaldoomscrolling visual language: compact navigation, white social-feed cards, blue interaction accents, readable rule labels, author identity, comments, and mobile-friendly spacing.

It has only two primary views:

### Feed

- Default landing view.
- Chapter chips filter the feed to Chapters 13–16; an All option restores the complete Unit 4 feed.
- Posts remain in source order within their chapter.
- Long post text and comments can expand and collapse.
- Unit 4 study images are embedded and shown where relevant.
- Video/Shorts media is omitted; no video payload is embedded.
- There are no save, “got it,” account-switching, progress, or review controls.

### Quiz

- Uses only questions whose `ruleId` belongs to the 17 Unit 4 rules.
- The active chapter chip limits the quiz pool to that chapter; All uses the entire Unit 4 pool.
- Each question displays four options, accepts one answer, marks the result, and reveals the explanation and distractor note.
- “Next question” advances through a shuffled in-memory session without immediate repetition.
- Quiz state is session-only and resets when the page reloads. No local storage or progress tracking is used.

## Data preparation

Generation reads the current `subjects/civpro.json` without modifying it. It extracts:

- all personas needed by retained posts/comments;
- the 17 Unit 4 rules;
- posts linked to those rules;
- quiz questions linked to those rules.

Referenced Unit 4 images are converted to base64 data URIs during generation. Video records are retained only as ordinary text posts when useful; their video media payload and Shorts behavior are removed.

## Accessibility and responsiveness

- Semantic buttons, headings, navigation, feed articles, and quiz field controls.
- Visible keyboard focus and complete keyboard operation.
- Sufficient text/background contrast.
- Responsive single-column layout on mobile and a centered feed with chapter outline sidebar on wider screens.
- Reduced-motion preference disables nonessential transitions.

## Verification

Automated checks must confirm:

- the HTML parses and includes the exact title;
- no runtime external resource URLs remain;
- only the 17 Unit 4 rule IDs are embedded;
- all four chapter labels appear;
- the embedded quiz count matches the current Unit 4 source count;
- every embedded question links to an embedded rule and has four options with a valid key;
- no Shorts, Save, Progress, account switcher, PR content, or non-Unit-4 rules appear.

A browser smoke test must open the exported file, filter at least one chapter, expand a feed post, answer a quiz question, view its explanation, and advance to the next question without console errors.
