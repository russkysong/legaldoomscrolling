/**
 * Written-exam feedback via Cloudflare Workers AI.
 * Compares the student's answer to the quiz's pre-written `model`.
 * Does NOT generate a fresh model answer (see /api/generate for that).
 *
 * POST /api/write-feedback
 * body: { prompt, facts, model, answer, area?, library?, kind? }
 * Success → { summary, strengths[], improvements[], sections, letter }
 * Incomplete, truncated, or unparseable model output → 502 { error } (no grade).
 */

import { IRAC_GRADE_SYSTEM, MPT_GRADE_SYSTEM, WORKERS_AI_MODEL } from "../lib/prompts.js";

const MODEL = WORKERS_AI_MODEL;

const PRODUCTION_ORIGIN = "https://legaldoomscrolling.pages.dev";
const ALLOWED_ORIGINS = new Set([PRODUCTION_ORIGIN]);

// 70B grader — DualDraft's public translate cap is 30/min; this is stricter
// because each call is far more expensive. Tune if students hit 429s in practice.
const RATE_WINDOW_MS = 60_000;
const RATE_LIMIT = 10;
const RATE_KEY_PREFIX = "lds:";
const MAX_BODY_BYTES = 100_000;
const MAX_TOTAL_CHARS = 50_000;

const IRAC_SYSTEM = IRAC_GRADE_SYSTEM;
const MPT_SYSTEM = MPT_GRADE_SYSTEM;

const PERMITTED_SCORES = new Set(["Excellent", "Good", "Needs Work", "Missing"]);
const PERMITTED_LETTERS = new Set(["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"]);
const SCORE_CANON = Object.fromEntries([...PERMITTED_SCORES].map((score) => [score.toLowerCase(), score]));
const LETTER_CANON = Object.fromEntries([...PERMITTED_LETTERS].map((letter) => [letter.toLowerCase(), letter]));

const memoryRateBuckets = new Map();
const kvRateReservations = new Map();

function isMpt({ area, kind }) {
  const a = String(area || "").toLowerCase();
  const k = String(kind || "").toLowerCase();
  return k === "mpt" || a === "mpt" || a.includes("performance");
}

function originAllowed(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return true;
  return ALLOWED_ORIGINS.has(origin);
}

function corsHeaders(request) {
  const origin = request.headers.get("Origin") || "";
  const allow = ALLOWED_ORIGINS.has(origin) ? origin : PRODUCTION_ORIGIN;
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
}

function json(data, status, request) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...corsHeaders(request),
    },
  });
}

function clientIp(request) {
  return (
    request.headers.get("CF-Connecting-IP") ||
    request.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ||
    "unknown"
  );
}

function rateLimitError(request, retryAfter) {
  return new Response(
    JSON.stringify({ error: "Too many requests. Try again in a minute." }),
    {
      status: 429,
      headers: {
        "Content-Type": "application/json; charset=utf-8",
        "Retry-After": String(retryAfter),
        ...corsHeaders(request),
      },
    }
  );
}

async function kvRateLimitResponse(kv, key, now, request) {
  const windowId = Math.floor(now / RATE_WINDOW_MS);
  const kvKey = `${RATE_KEY_PREFIX}${key}:${windowId}`;
  const retryAfter = Math.max(1, Math.ceil(((windowId + 1) * RATE_WINDOW_MS - now) / 1000));
  const pending = kvRateReservations.get(kvKey) ?? 0;
  if (pending >= RATE_LIMIT) return rateLimitError(request, retryAfter);
  kvRateReservations.set(kvKey, pending + 1);
  try {
    const current = Number.parseInt((await kv.get(kvKey)) ?? "0", 10) || 0;
    if (current + pending >= RATE_LIMIT) return rateLimitError(request, retryAfter);
    await kv.put(kvKey, String(current + pending + 1), { expirationTtl: 120 });
  } catch (err) {
    console.error("rate_limit_kv", err);
    return json({ error: "Service temporarily unavailable" }, 503, request);
  } finally {
    const next = (kvRateReservations.get(kvKey) ?? 1) - 1;
    if (next > 0) kvRateReservations.set(kvKey, next);
    else kvRateReservations.delete(kvKey);
  }
  return null;
}

function memoryRateLimitResponse(key, now, request) {
  const current = memoryRateBuckets.get(key);
  if (!current || now - current.windowStart >= RATE_WINDOW_MS) {
    memoryRateBuckets.set(key, { windowStart: now, count: 1 });
    return null;
  }
  current.count += 1;
  if (current.count <= RATE_LIMIT) return null;
  const retryAfter = Math.max(1, Math.ceil((RATE_WINDOW_MS - (now - current.windowStart)) / 1000));
  return rateLimitError(request, retryAfter);
}

async function rateLimitResponse(request, env) {
  const now = Date.now();
  const key = clientIp(request);
  if (env.RATE_LIMIT) return kvRateLimitResponse(env.RATE_LIMIT, key, now, request);
  return memoryRateLimitResponse(key, now, request);
}

function extractJson(text) {
  if (!text || typeof text !== "string") return null;
  let s = text.trim();
  const fence = s.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fence) s = fence[1].trim();
  const start = s.indexOf("{");
  const end = s.lastIndexOf("}");
  if (start >= 0 && end > start) s = s.slice(start, end + 1);
  try {
    return JSON.parse(s);
  } catch {
    return null;
  }
}

function asStringArray(v) {
  if (!Array.isArray(v)) return [];
  return v.map((item) => item.trim()).filter(Boolean);
}

function canonScore(value) {
  const raw = typeof value === "string" ? value.trim() : "";
  return SCORE_CANON[raw.toLowerCase()] || raw;
}

function canonLetter(value) {
  const raw = typeof value === "string" ? value.trim() : "";
  return LETTER_CANON[raw.toLowerCase()] || raw;
}

function sectionKeys(mpt) {
  return mpt
    ? ["task", "library", "application", "conclusion"]
    : ["issue", "rule", "application", "conclusion"];
}

function firstPresent(...values) {
  for (const value of values) {
    if (value != null) return value;
  }
  return undefined;
}

function typeIssue(field, expected) {
  return `${field} must be a ${expected}`;
}

function stringArrayTypeIssues(value, field) {
  if (value == null) return [];
  if (!Array.isArray(value) || value.some((item) => typeof item !== "string")) {
    return [typeIssue(field, "string array")];
  }
  return [];
}

function sectionTypeIssues(sec, key) {
  if (sec == null) return [];
  if (typeof sec !== "object" || Array.isArray(sec)) return [`section ${key} is required`];
  const issues = [];
  const score = firstPresent(sec.score, sec.grade);
  const comment = firstPresent(sec.comment, sec.gaps, sec.feedback, sec.strengths);
  if (score != null && typeof score !== "string") issues.push(typeIssue(`section ${key} score`, "string"));
  if (comment != null && typeof comment !== "string") issues.push(typeIssue(`section ${key} comment`, "string"));
  return issues;
}

function originalFieldIssues(raw, mpt) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return ["feedback must be an object"];
  const issues = [];
  if (raw.summary != null && typeof raw.summary !== "string") issues.push(typeIssue("summary", "string"));
  if (raw.overall_feedback != null && typeof raw.overall_feedback !== "string") {
    issues.push(typeIssue("summary", "string"));
  }
  if (raw.letter != null && typeof raw.letter !== "string") issues.push(typeIssue("letter", "string"));
  if (raw.overall_grade != null && typeof raw.overall_grade !== "string") {
    issues.push(typeIssue("letter", "string"));
  }
  issues.push(...stringArrayTypeIssues(raw.strengths, "strengths"));
  issues.push(...stringArrayTypeIssues(raw.improvements, "improvements"));
  if (raw.key_insight != null && typeof raw.key_insight !== "string") {
    issues.push(typeIssue("improvements", "string array"));
  }
  if (raw.sections != null && (typeof raw.sections !== "object" || Array.isArray(raw.sections))) {
    issues.push("sections is required");
    return issues;
  }
  const sectionsIn = raw.sections && typeof raw.sections === "object" ? raw.sections : raw;
  const keys = sectionKeys(mpt);
  const inspect = mpt ? [...keys, "issue", "rule"] : keys;
  for (const key of inspect) issues.push(...sectionTypeIssues(sectionsIn[key], key));
  return issues;
}

function normalizeSection(sec) {
  if (!sec || typeof sec !== "object") return null;
  const score = canonScore(firstPresent(sec.score, sec.grade));
  const comment = typeof firstPresent(sec.comment, sec.gaps, sec.feedback, sec.strengths) === "string"
    ? firstPresent(sec.comment, sec.gaps, sec.feedback, sec.strengths).trim()
    : "";
  if (!score && !comment) return null;
  return { score, comment };
}

function normalizeFeedback(raw, mpt) {
  const sectionsIn = raw.sections && typeof raw.sections === "object" ? raw.sections : raw;
  const sections = {};
  for (const key of sectionKeys(mpt)) {
    const n = normalizeSection(sectionsIn[key]);
    if (n) sections[key] = n;
  }
  if (mpt) {
    if (!sections.task) {
      const n = normalizeSection(sectionsIn.issue);
      if (n) sections.task = n;
    }
    if (!sections.library) {
      const n = normalizeSection(sectionsIn.rule);
      if (n) sections.library = n;
    }
  }
  const strengths = asStringArray(raw.strengths);
  const improvements = asStringArray(raw.improvements);
  if (!improvements.length && typeof raw.key_insight === "string") improvements.push(raw.key_insight.trim());
  const summaryRaw = firstPresent(raw.summary, raw.overall_feedback);
  const letterRaw = firstPresent(raw.letter, raw.overall_grade);
  return {
    summary: typeof summaryRaw === "string" ? summaryRaw.trim() : "",
    strengths,
    improvements,
    sections,
    letter: canonLetter(letterRaw),
  };
}

function writeFeedbackIssues(feedback, mpt) {
  if (!feedback || typeof feedback !== "object") return ["feedback must be an object"];
  const issues = [];
  if (typeof feedback.summary !== "string" || !feedback.summary.trim()) issues.push("summary is required");
  if (!PERMITTED_LETTERS.has(typeof feedback.letter === "string" ? feedback.letter.trim() : "")) {
    issues.push("letter grade is not permitted");
  }
  const sections = feedback.sections;
  if (!sections || typeof sections !== "object") {
    issues.push("sections is required");
    return issues;
  }
  for (const key of sectionKeys(mpt)) {
    const sec = sections[key];
    if (!sec || typeof sec !== "object") {
      issues.push(`section ${key} is required`);
      continue;
    }
    if (!PERMITTED_SCORES.has(typeof sec.score === "string" ? sec.score.trim() : "")) {
      issues.push(`section ${key} score is not permitted`);
    }
    if (typeof sec.comment !== "string" || !sec.comment.trim()) {
      issues.push(`section ${key} comment is required`);
    }
  }
  return issues;
}

function finishReasonFrom(obj) {
  if (!obj || typeof obj !== "object") return "";
  return String(
    obj.finish_reason ||
      obj.stop_reason ||
      obj.done_reason ||
      obj.native_finish_reason ||
      obj.usage?.finish_reason ||
      obj.usage?.completion_reason ||
      ""
  ).toLowerCase();
}

function completionEnvelopes(result) {
  if (!result || typeof result !== "object") return [];
  const out = [result];
  if (result.response && typeof result.response === "object") out.push(result.response);
  if (result.result && typeof result.result === "object") {
    out.push(result.result);
    if (result.result.response && typeof result.result.response === "object") {
      out.push(result.result.response);
    }
  }
  if (Array.isArray(result.choices) && result.choices[0] && typeof result.choices[0] === "object") {
    out.push(result.choices[0]);
    if (result.choices[0].message && typeof result.choices[0].message === "object") {
      out.push(result.choices[0].message);
    }
  }
  return out;
}

function completionTruncated(result) {
  return completionEnvelopes(result).some((obj) => {
    const reason = finishReasonFrom(obj);
    return reason === "length" || reason === "max_tokens" || reason === "max_length";
  });
}

function gradeFailure(request, error) {
  return json({ error }, 502, request);
}

function buildUserPrompt({ area, prompt, facts, model, answer, library, mpt }) {
  const libraryBlock = library
    ? `\n--- CLOSED-UNIVERSE LIBRARY (grade use of these pages only) ---\n${library}\n`
    : "";
  const studentLabel = mpt
    ? "STUDENT MEMO (grade task compliance, library use, application, and advice against the model)"
    : "STUDENT ANSWER (one block — identify Issue / Rule / Application / Conclusion, then grade each against the model)";
  return `Area of Law: ${area || (mpt ? "MPT" : "Family Law")}

Facts / File:
${facts}

Prompt / task:
${prompt}
${libraryBlock}
--- MODEL ANSWER (pre-written reference — grade against this; do not rewrite it) ---
${model}

--- ${studentLabel} ---
${answer}

Grade the student's work against the model. Respond ONLY with valid JSON.`;
}

function genericModelFailure(request) {
  return gradeFailure(request, "Model returned unparseable feedback");
}

export async function onRequest(context) {
  const { request, env } = context;
  if (request.method === "OPTIONS") {
    if (!originAllowed(request)) {
      return new Response(null, { status: 403 });
    }
    return new Response(null, { status: 204, headers: corsHeaders(request) });
  }
  if (request.method !== "POST") {
    return json({ error: "POST only" }, 405, request);
  }
  if (!originAllowed(request)) {
    return json({ error: "Forbidden" }, 403, request);
  }
  if (!env.AI) {
    return json({ error: "Workers AI binding missing" }, 500, request);
  }

  const limited = await rateLimitResponse(request, env);
  if (limited) return limited;

  const declaredLength = Number(request.headers.get("content-length"));
  if (Number.isFinite(declaredLength) && declaredLength > MAX_BODY_BYTES) {
    return json({ error: "Request body is too large." }, 413, request);
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ error: "Invalid JSON body" }, 400, request);
  }

  const prompt = String(body.prompt || "").trim();
  const facts = String(body.facts || "").trim();
  const model = String(body.model || "").trim();
  const answer = String(body.answer || body.student_answer || body.essay || "").trim();
  const library = String(body.library || "").trim();
  const kind = String(body.kind || "").trim();
  const areaRaw = String(body.area || "").trim();
  const mpt = isMpt({ area: areaRaw, kind });
  const area = areaRaw || (mpt ? "MPT" : "Family Law");

  if (prompt.length + facts.length + model.length + answer.length + library.length > MAX_TOTAL_CHARS) {
    return json({ error: "Request body is too large." }, 413, request);
  }

  if (!facts || !model || !answer) {
    return json(
      { error: "facts, model, and answer are required" },
      400,
      request
    );
  }
  if (mpt && !library) {
    return json(
      { error: "library is required for MPT grading" },
      400,
      request
    );
  }

  try {
    const result = await env.AI.run(MODEL, {
      messages: [
        { role: "system", content: mpt ? MPT_SYSTEM : IRAC_SYSTEM },
        { role: "user", content: buildUserPrompt({ area, prompt, facts, model, answer, library, mpt }) },
      ],
      max_tokens: 1800,
      temperature: 0.2,
      response_format: { type: "json_object" },
    });

    // Workers AI may return { response: "<json string>" } or, with
    // response_format json_object, { response: { ...already parsed... } }.
    let parsed = null;
    if (result && typeof result === "object" && (result.summary || result.letter || result.sections)) {
      parsed = result;
    } else if (result && typeof result.response === "object" && result.response !== null) {
      parsed = result.response;
    } else {
      const text =
        (typeof result === "string" && result) ||
        (typeof result?.response === "string" && result.response) ||
        (typeof result?.result?.response === "string" && result.result.response) ||
        (Array.isArray(result?.choices) && result.choices[0]?.message?.content) ||
        "";
      parsed = extractJson(text);
    }

    if (!parsed || typeof parsed !== "object") {
      console.error("write_feedback_unparseable");
      return genericModelFailure(request);
    }
    if (completionTruncated(result)) {
      console.error("write_feedback_truncated");
      return gradeFailure(request, "Incomplete feedback. Try again.");
    }
    if (originalFieldIssues(parsed, mpt).length) {
      console.error("write_feedback_invalid_types");
      return gradeFailure(request, "Incomplete feedback. Try again.");
    }

    const feedback = normalizeFeedback(parsed, mpt);
    if (writeFeedbackIssues(feedback, mpt).length) {
      console.error("write_feedback_incomplete");
      return gradeFailure(request, "Incomplete feedback. Try again.");
    }

    return json(feedback, 200, request);
  } catch (err) {
    console.error("write_feedback_ai", err && err.message ? err.message : err);
    return gradeFailure(request, "Workers AI request failed");
  }
}
