(function (global) {
  "use strict";
  /** Thin adapter around ts-fsrs UMD (global.FSRS) for quiz→feed scheduling. */
  const F = global.FSRS;
  if (!F || typeof F.fsrs !== "function") {
    console.warn("LDSFsrs: ts-fsrs UMD missing; falling back to fixed ladder");
  }
  const Rating = (F && F.Rating) || { Again: 1, Hard: 2, Good: 3, Easy: 4 };
  const State = (F && F.State) || { New: 0, Learning: 1, Review: 2, Relearning: 3 };
  const scheduler = F && typeof F.fsrs === "function"
    ? F.fsrs({ enable_fuzz: true, enable_short_term: true, request_retention: 0.9, maximum_interval: 180 })
    : null;

  function toDate(v, fallback) {
    if (v instanceof Date) return v;
    if (typeof v === "number" && Number.isFinite(v)) return new Date(v);
    if (typeof v === "string" && v) {
      const d = new Date(v);
      if (!Number.isNaN(d.getTime())) return d;
    }
    return fallback ? new Date(fallback) : new Date();
  }

  function serializeCard(card) {
    if (!card) return null;
    return {
      due: toDate(card.due).toISOString(),
      stability: card.stability,
      difficulty: card.difficulty,
      elapsed_days: card.elapsed_days,
      scheduled_days: card.scheduled_days,
      learning_steps: card.learning_steps || 0,
      reps: card.reps,
      lapses: card.lapses,
      state: card.state,
      last_review: card.last_review ? toDate(card.last_review).toISOString() : null
    };
  }

  function reviveCard(raw, now) {
    const when = now ? toDate(now) : new Date();
    if (!raw || typeof raw !== "object") {
      return F && F.createEmptyCard ? F.createEmptyCard(when) : {
        due: when, stability: 0, difficulty: 0, elapsed_days: 0, scheduled_days: 0,
        learning_steps: 0, reps: 0, lapses: 0, state: State.New, last_review: null
      };
    }
    return {
      due: toDate(raw.due, when),
      stability: Number(raw.stability) || 0,
      difficulty: Number(raw.difficulty) || 0,
      elapsed_days: Number(raw.elapsed_days) || 0,
      scheduled_days: Number(raw.scheduled_days) || 0,
      learning_steps: Number(raw.learning_steps) || 0,
      reps: Number(raw.reps) || 0,
      lapses: Number(raw.lapses) || 0,
      state: Number(raw.state) || State.New,
      last_review: raw.last_review ? toDate(raw.last_review) : null
    };
  }

  /** Map outcome + hesitation to FSRS grade. Wrong→Again; fast/normal/slow correct→Easy/Good/Hard. */
  function gradeFor(correct, elapsedMs) {
    if (!correct) return Rating.Again;
    const ms = typeof elapsedMs === "number" && elapsedMs >= 0 ? elapsedMs : 15000;
    if (ms < 8000) return Rating.Easy;
    if (ms < 25000) return Rating.Good;
    return Rating.Hard;
  }

  function legacyFallback(t, correct, now) {
    const SR = [1, 3, 7, 14].map(d => d * 864e5);
    if (correct) {
      t.box = Math.min((t.box || 0) + 1, SR.length);
      t.due = now.getTime() + SR[t.box - 1];
    } else {
      t.box = 0;
      t.due = null;
    }
  }

  /** Apply a review to tally[ruleId]-shaped object; persists t.fsrs + legacy t.due/t.box. */
  function applyReview(t, correct, elapsedMs, nowInput) {
    const now = toDate(nowInput);
    const grade = gradeFor(correct, elapsedMs);
    if (!scheduler || !F) {
      legacyFallback(t, correct, now);
      return { grade, card: null };
    }
    const card = reviveCard(t.fsrs, now);
    const result = scheduler.next(card, now, grade);
    t.fsrs = serializeCard(result.card);
    t.due = toDate(result.card.due).getTime();
    // Approximate legacy box from scheduled days for any old UI/readouts
    const days = result.card.scheduled_days || 0;
    t.box = !correct ? 0 : days <= 1 ? 1 : days <= 3 ? 2 : days <= 7 ? 3 : 4;
    return { grade, card: result.card };
  }

  function cardDueAt(t) {
    if (t && t.fsrs && t.fsrs.due) return toDate(t.fsrs.due).getTime();
    if (t && typeof t.due === "number") return t.due;
    return null;
  }

  function isCardDue(t, nowInput) {
    const due = cardDueAt(t);
    if (due == null) return false;
    return due <= toDate(nowInput).getTime();
  }

  const api = {
    Rating, State, scheduler, gradeFor, applyReview, serializeCard, reviveCard, cardDueAt, isCardDue
  };
  global.LDSFsrs = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
