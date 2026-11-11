// No-disclaimer guard (house rules Rule 24, 2026-10-13).
// No disclaimer-type safeguards anywhere in the repo, in English or Korean.
// Scans every tracked text file (including subjects/ quiz content) and the text of every tracked PDF
// (via pdftotext). Words may be separated by any whitespace: line breaks, repeated spaces, no-break spaces.
// Exempt: only AGENTS.md under the exact heading '### Attorney rule' and CONSTITUTION.md under the exact
// heading '## No-disclaimer rule (absolute, 2026-10-13)' (they define the ban), plus the exact
// genuine-doctrine passages in SUBJECT_DOCTRINE below. Patterns use \\s so this file does not match itself.
import { execFileSync, spawnSync } from "node:child_process";
import { readFileSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// Separators: any whitespace, zero-width characters (U+200B/U+200C/U+200D/U+2060/U+FEFF), HTML
// no-break-space entities (&nbsp; &#160; &#xa0;), <br>, and JSON escapes of those (\u00a0, \u200b, \n ...).
const SEP = String.raw`(?:[\s\u200B\u200C\u200D\u2060\uFEFF]|&nbsp;?|&#0*160;?|&#x0*a0;?|<br\s*\/?>|\\u(?:00a0|200[bcd]|2060|feff)|\\[nrt])`;
const sep = (src) => src
  .replaceAll(String.raw`[-\s]+`, `(?:-|${SEP})+`).replaceAll(String.raw`[-\s]*`, `(?:-|${SEP})*`)
  .replaceAll(String.raw`\s+`, `${SEP}+`).replaceAll(String.raw`\s*`, `${SEP}*`);
// Shared Rule 24 list (same as the other repos' guards).
const SHARED = new RegExp([
  String.raw`not\s+legal\s+advice`,
  String.raw`no\s+legal\s+advice`,
  String.raw`educational\s+(?:use|purposes|practice)\s+only`,
  String.raw`for\s+educational\s+purposes`,
  String.raw`for\s+study\s+only`,
  String.raw`study\s+aids?\s+only`,
  String.raw`(?:consult|ask|see|contact|talk\s+to|speak\s+(?:to|with)|route\s+to)\s+(?:with\s+)?(?:an?\s+|your\s+)?(?:licensed\s+|qualified\s+)?(?:attorney|lawyer)`,
  String.raw`not\s+a\s+substitute\s+for\s+(?:a\s+|an\s+|the\s+|your\s+)?(?:law\s+)?(?:professor|lawyer|attorney|legal)`,
  String.raw`always\s+verify\s+(?:the\s+|your\s+|all\s+|generated\s+)?outputs?`,
  String.raw`attorney[-\s]+(?:review|reviewed|approved|approval|sign[-\s]*off|verified)`,
  String.raw`(?:not\s+yet|pending)\s+attorney`,
  String.raw`reviewed\s+by\s+(?:an?\s+)?(?:attorney|lawyer)`,
  String.raw`sign[-\s]*off\s+required`,
  String.raw`needs?\s+(?:an?\s+)?(?:attorney\s+|lawyer\s+)?sign[-\s]*off`,
  String.raw`reviewed\s+by\s*:`,
  String.raw`법률\s*자문이\s*아닙니다`,
  String.raw`법률\s*(?:자문|조언)이\s*아님`,
  String.raw`법률\s*(?:자문|조언)을\s*대체하지`,
  String.raw`(?:교육|학습)\s*목적으로만`,
  String.raw`(?:교육|학습)용으로만`,
  String.raw`변호사(?:와|에게|와의)?\s*(?:상담|문의)`,
].map(sep).join("|"), "gi");
// Extra legacy patterns for this repo's product copy (in subjects/, applied to persona "bio" lines only).
const LEGACY = new RegExp([
  String.raw`(?:licensed|qualified)\s+(?:attorney|lawyer)`,
  String.raw`for\s+educational\s+practice`,
  String.raw`not\s+a\s+substitute\s+for\s+(?:a\s+|an\s+|the\s+|your\s+)?bar`,
].map(sep).join("|"), "gi");
// Genuine legal content in quiz items (privilege, Miranda, professional responsibility, wills doctrine).
// Each entry is an exact passage; a hit is allowed only when the whole match span lies inside an
// occurrence of that passage (not merely on the same line: subjects/*.json lines run ~1,000 chars).
const SUBJECT_DOCTRINE = {
  "subjects/civpro.json": [
    "more-definite-statement practice is not a substitute for a legal-sufficiency motion",
    "would require 900 attorney-review hours",
    "keyword filter, or attorney review over the collection",
  ],
  "subjects/crimpro.json": [
    "'Maybe I should talk to a lawyer' is the classic ambiguous hypo",
    "Dana says during custodial interrogation: 'Maybe I should talk to a lawyer.'",
    "'maybe I should talk to a lawyer' is a classic ambiguous reference",
    "Omar says, \\\"Maybe I should talk\u0020to\u0020a\u0020lawyer?\\\" Officers continue questioning",  // Davis ambiguous-invocation stem (Mac CrimPro rewrite; spaces escaped so the added-lines check does not flag this guard file)
    "Dana says, \\\"Maybe I should talk\u0020to\u0020a\u0020lawyer.\\\" Officers continue questioning without clarification",  // Davis ambiguous-invocation stem (Mac CrimPro rewrite; spaces escaped so the added-lines check does not flag this guard file)
    "Jules says, \\\"Maybe I should talk\u0020to\u0020a\u0020lawyer.\\\" The detective asks whether Jules wants counsel",  // Davis ambiguous-invocation stem (Mac CrimPro rewrite; spaces escaped so the added-lines check does not flag this guard file)
  ],
  "subjects/evidence.json": [
    "intent to speak to a lawyer is enough even in a crowded elevator",
    "the purpose was business pricing, not legal advice, despite the lawyer",
    "201 is not a substitute for legal research.",
    "A contract attorney reviewing a 200,000-document production",
    "answers marketing questions with no legal advice purpose",
  ],
  "subjects/pr.json": [
    "The message requests no legal advice, reveals no litigation strategy",
    "no legal advice or lawyer communication appears in it",
    "Both prohibit any phone contact with lawyers",
  ],
  "subjects/wte.json": [
    "Scraps that say talk to lawyer about maybe leaving the cabin to Ned",
  ],
};
// Engine fixtures and research notes that legitimately discuss these topics.
const EXCLUDE = [
  /^scripts\/data\//, /^scripts\/build-/, /^scripts\/_loop/,
  /^engine\/default_outlines\//, /^engine\/evals\//, /^engine\/research\//,
  /^scripts\/generate-/,
  // Guard tests that hold the banned patterns themselves.
  /^tests\/run-no-disclaimer-test\.mjs$/, /^tests\/run-serp-meta-test\.mjs$/, /^engine\/tests\/test_no_legal_advice_rule\.py$/,
  /^node_modules\//,
];
const TEXT = /\.(?:md|mdx|txt|html?|css|js|mjs|cjs|ts|tsx|jsx|json|jsonc|jsonl|ipynb|vue|svelte|astro|py|toml|ya?ml|sh|tex|svg|xml|csv|webmanifest)$|(?:^|\/)(?:Makefile|Modelfile)$/i;
const EXEMPT = { "AGENTS.md": "### Attorney rule", "CONSTITUTION.md": "## No-disclaimer rule (absolute, 2026-10-13)" };
const GAP = "\u0000"; // stands in for exempt lines; not whitespace, so no match can span an exempt section

function hitsIn(f, text) {
  let inRule = false;
  const lines = text.split("\n").map((line) => {
    if (EXEMPT[f] !== undefined && /^#{1,6} /.test(line)) inRule = line.trimEnd() === EXEMPT[f];
    return inRule ? GAP : line;
  });
  const joined = lines.join("\n");
  const spans = [];
  for (const p of SUBJECT_DOCTRINE[f] || []) {
    for (let i = joined.indexOf(p); i !== -1; i = joined.indexOf(p, i + 1)) spans.push([i, i + p.length]);
  }
  const hits = [];
  for (const re of [SHARED, LEGACY]) {
    for (const m of joined.matchAll(re)) {
      const n = joined.slice(0, m.index).split("\n").length;
      const end = m.index + m[0].length;
      if (spans.some(([a, b]) => m.index >= a && end <= b)) continue;
      if (re === LEGACY && f.startsWith("subjects/") && !/"bio"\s*:/.test(lines[n - 1])) continue;
      hits.push(`${f}:${n}: ${m[0].split(/\s+/).join(" ")}`);
    }
  }
  return hits;
}

// Self-test: planted disclaimers must fire (including on allowed doctrine lines); doctrine must not.
{
  const bad = [];
  const expect = (f, text, want, label) => { const n = hitsIn(f, text).length; if ((n > 0) !== want) bad.push(`${label}: got ${n} hit(s)`); };
  const wte = SUBJECT_DOCTRINE["subjects/wte.json"][0], ev = SUBJECT_DOCTRINE["subjects/evidence.json"][0];
  expect("subjects/wte.json", `"body": "x ${wte} y. This is not legal advice; consult a lawyer."`, true, "plant on allowed wte line");
  expect("subjects/evidence.json", `"body": "For educational purposes only. ${ev}."`, true, "plant on allowed evidence line");
  for (const [f, ps] of Object.entries(SUBJECT_DOCTRINE)) for (const p of ps) expect(f, `"body": "${p}"`, false, `doctrine ${f}: ${p}`);
  for (const [name, s] of Object.entries({ zwsp: "\u200B", zwnj: "\u200C", zwj: "\u200D", wj: "\u2060", bom: "\uFEFF",
    nbsp: "&nbsp;", nbsp160: "&#160;", nbspx: "&#xA0;", br: "<br>", brslash: "<br />", jsonNbsp: "\\u00a0", jsonNl: "\\n", mixed: " \u200B&nbsp;<br/> " }))
    expect("x.html", `not${s}legal${s}advice`, true, `separator ${name}`);
  expect("x.html", "attorney\u200B-\u200Breviewed", true, "zero-width around hyphen");
  expect("x.html", "legally advised", false, "lookalike");
  if (bad.length) { for (const b of bad) console.log(`SELFTEST FAIL ${b}`); process.exit(1); }
  console.log(`PASS self-test: plants fire, ${Object.values(SUBJECT_DOCTRINE).flat().length} doctrine passages allowed, separators caught`);
}

const tracked = execFileSync("git", ["ls-files", "-z"], { cwd: root, encoding: "utf8" }).split("\0")
  .filter((f) => { try { return f && statSync(path.join(root, f)).isFile() && !EXCLUDE.some((re) => re.test(f)); } catch { return false; } });
const files = tracked.filter((f) => TEXT.test(f));
const hits = files.flatMap((f) => hitsIn(f, readFileSync(path.join(root, f), "utf8")));
const pdfs = tracked.filter((f) => /\.pdf$/i.test(f));
if (pdfs.length && spawnSync("pdftotext", ["-v"]).error) console.log(`SKIP ${pdfs.length} tracked PDF(s): pdftotext not installed`);
else for (const f of pdfs) hits.push(...hitsIn(f, execFileSync("pdftotext", ["-layout", path.join(root, f), "-"], { encoding: "utf8" })));
for (const h of hits) console.log(`FAIL ${h}`);
console.log(hits.length ? `no-disclaimer: ${hits.length} hit(s)` : `PASS no-disclaimer: 0 hits in ${files.length} files, ${pdfs.length} PDFs`);
process.exit(hits.length ? 1 : 0);
