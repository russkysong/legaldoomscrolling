"use strict";
/* Legaldoomscrolling — vanilla prototype (feed v46). Data: subjects.json + per-subject files.
   State: guest mode = sessionStorage (Learn progress: localStorage "lds.learn.v1"); PIN mini-accounts = AES-GCM-encrypted blobs in localStorage ("lds.pin.*"), Learn progress included.
   Quiz→feed scheduling: ts-fsrs (LDSFsrs) with last-wrong pin + light exploration. */

/* ---------- tiny helpers ---------- */
const $ = (s, r = document) => r.querySelector(s);
const el = (t, c) => { const e = document.createElement(t); if (c) e.className = c; return e; };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const uniq = a => [...new Set(a)];

/* ---------- action / nav icons ---------- */
const I = {
  feed: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="4" width="16" height="5" rx="1.5"/><rect x="4" y="12" width="16" height="5" rx="1.5" opacity=".55"/><path d="M7 20h10" opacity=".35"/></svg>',
  quiz: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="8.5"/><path d="M9.5 9.6a2.6 2.6 0 1 1 3.4 2.5c-.7.3-1 .8-1 1.5v.4"/><circle cx="11.9" cy="17" r="1" fill="currentColor" stroke="none"/></svg>',
  chart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 20V5"/><path d="M4 20h16"/><rect x="7" y="12" width="3" height="5"/><rect x="12" y="8" width="3" height="9"/><rect x="17" y="14" width="3" height="3"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M5 12.5l4.5 4.5L19 7"/></svg>',
  comment: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
  test: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 4h9l5 5v11H5z"/><path d="M9 13l2 2 4-4"/></svg>',
  pen: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
  home: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3.5" y="3.5" width="7.5" height="7.5" rx="1.5"/><rect x="13" y="3.5" width="7.5" height="7.5" rx="1.5"/><rect x="3.5" y="13" width="7.5" height="7.5" rx="1.5"/><rect x="13" y="13" width="7.5" height="7.5" rx="1.5"/></svg>',
  recall: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12a8 8 0 1 0 2.3-5.6"/><path d="M4 4v5h5"/><path d="M8 16h8"/></svg>',
  learn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A1.5 1.5 0 0 1 5.5 4H11v15H5.5A1.5 1.5 0 0 1 4 17.5z"/><path d="M20 5.5A1.5 1.5 0 0 0 18.5 4H13v15h5.5a1.5 1.5 0 0 0 1.5-1.5z"/></svg>',
  about: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5"/><circle cx="12" cy="7.8" r="1" fill="currentColor" stroke="none"/></svg>'
};

I.x = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M7 7l10 10M17 7L7 17"/></svg>';
/* quiz keyboard: 1-9 picks an option, Enter takes the primary next step (ignored while typing) */
document.addEventListener("keydown", e => {
  if (e.metaKey || e.ctrlKey || e.altKey || document.body.dataset.view !== "quiz") return;
  const t = e.target;
  if (t && t.closest && t.closest("input, textarea, select, [contenteditable]")) return;
  const quiz = document.getElementById("quiz"); if (!quiz) return;
  if (/^[1-9]$/.test(e.key)) {
    const opt = quiz.querySelectorAll(".opts .opt")[+e.key - 1];
    if (opt && !opt.disabled) { e.preventDefault(); opt.click(); }
  } else if (e.key === "Enter" && !(t && t.closest && t.closest("button, a"))) {
    const next = quiz.querySelector(".qnav .btn:not(.ghost)");
    if (next) { e.preventDefault(); next.click(); }
  }
});

const NAV = [
  { v: "home", label: "Dashboard", short: "Home", icon: I.home },
  { v: "feed", label: "Feed", icon: I.feed },
  { v: "recall", label: "Recall", icon: I.recall },
  { v: "learn", label: "Learn", icon: I.learn },
  { v: "quiz", label: "Quiz", icon: I.quiz },
  { v: "write", label: "Write", icon: I.pen },
  { v: "about", label: "About", icon: I.about }
];
const viewIds = () => ["home", "feed", "recall", "learn", "quiz", "write", "progress", "about"];
const isWrittenSubject = () => (subjById[store.activeSubject] || {}).quizType === "written";
const ROLE_TAG = { blackletter: "Rule", trap: "Trap", etip: "Tip", hypo: "Hypo", banter: "1L", dissent: "Split", abox: "Practice", plain: "Plain", case: "Cites" };
const KIND_TAG = { trap: "Trap", etip: "Tip", note: "Note", case: "Cite", dissent: "Split", hypo: "Hypo", abox: "Steps", plain: "Plain", strategy: "Strategy", empathy: "Empathy", calibration: "Calibration", drill: "Drill", blackletter: "Rule", banter: "1L" };
const FEED_MIX = { snack: 0.40, thread: 0.25, diary: 0.10 };
const DAILY_GOAL = 15;
const DENSE_DAILY_GOAL = 60;          // Final-3-weeks / dense daily default (community 60–100/day energy)
const DENSE_GOAL_CHOICES = [40, 60, 80, 100];
const DENSE_WEAK_CLEAR_GOAL = 5;     // clear N weak rules today in dense mode
const DENSE_DRILL_SIZE = 10;
const DENSE_CHAIN_MAX = 6;           // Drill-10 chain length before a break
const GUEST_WARMUP_CAP = 10;         // artificial free-sample size; unlock PIN for full bank
const CHAIN_AUTO_MS = 900;           // auto-advance to next Drill-10 (no click required)
const BATCH = 6;
const BODY_LIMIT = 280;
const SNACK_BODY_LIMIT = 160;
const CARD_LIMIT = 200;
const PREVIEW_COMMENTS = 1;

/* ---------- state (per-subject "accounts") ---------- */
/* Persistence modes:
   GUEST (default) — store lives in sessionStorage only: survives reload, dies with the tab.
   PIN account — the whole blob is AES-GCM-encrypted with a PIN-derived key in localStorage (Learn progress included, as store.learn).
   Legacy plaintext ("lds.v2") is read once at boot and never written again. */
const LEGACY_KEY = "lds.v2";
const GUEST_KEY = "lds.guest";
const ENTERED_KEY = "lds.entered";
const PIN_PREFIX = "lds.pin.";
const PIN_RE = /^\d{4,8}$/;
const PIN_CREATE_DAILY_CAP = 3;
const PIN_WRONG_LIMIT = 5;
const PIN_LOCK_BASE_MS = 15 * 60 * 1000;
/* Counters stay off the "lds.pin." blob prefix so they are not mistaken for an account. */
const PIN_CREATE_KEY = "lds.pin-creates";
const PIN_LOCK_KEY = "lds.pin-lock";
const PIN_LENGTH_MESSAGE = "PIN must be 4 to 8 digits.";
const PIN_CREATE_CAP_MESSAGE = "This browser already saved 3 new PIN profiles today. Try again tomorrow.";
const freshQuiz = () => ({ answered: {}, qseen: {}, lastModeByRule: {}, correctRuleIds: [], tally: {}, streak: 0, bestStreak: 0, totalAnswered: 0, totalCorrect: 0 });
const freshSubjectState = () => ({ gotIt: {}, saved: {}, seen: {}, feedTab: "forYou", author: null, quiz: freshQuiz(), recall: {}, barPrep: false, block: null, denseDaily: false, denseGoal: DENSE_DAILY_GOAL, weakClearGoal: DENSE_WEAK_CLEAR_GOAL });
const freshSession = () => ({ cardsSeen: 0, weakCleared: 0, startedAt: Date.now(), masteredAtStart: null });
/** Active Drill-10 pack: { chain:[ruleIds], idx, size, seed } — null outside dense drills. */
let densePack = null;
let quizTopic = null;      // rule id the Quiz is filtered to (from Learn's Ready-for-quiz link); null = normal pool
let learnSession = null;   // { ruleId, queue:[itemIds], mode:{itemId:"rule"|"element"} }
let chainAdvanceTimer = null;
let session = freshSession();
const freshStore = () => ({ v: 2, activeSubject: null, railCollapsed: false, subjects: {} });
let store, S;   // store = full persisted blob; S = the active subject's working state
let persistMode = "guest", pinKey = null, pinLocator = null, pinSalt = null;

/* crypto helpers (WebCrypto — no libraries) */
const _te = new TextEncoder(), _td = new TextDecoder();
const b64 = buf => btoa(String.fromCharCode(...new Uint8Array(buf)));
const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
async function sha256Hex(s) {
  const h = await crypto.subtle.digest("SHA-256", _te.encode(s));
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, "0")).join("");
}
const pinLocatorFor = async pin => PIN_PREFIX + (await sha256Hex("lds-locator:" + pin)).slice(0, 16);
function pinRead(key) {
  try {
    const v = JSON.parse(localStorage.getItem(key));
    return v && typeof v === "object" ? v : null;
  } catch { return null; }
}
function pinLocalDay(now = new Date()) {
  return now.getFullYear() + "-" + String(now.getMonth() + 1).padStart(2, "0") + "-" + String(now.getDate()).padStart(2, "0");
}
function pinCreateRecord(now = new Date()) {
  const day = pinLocalDay(now);
  const rec = pinRead(PIN_CREATE_KEY);
  if (!rec || rec.day !== day || typeof rec.n !== "number" || rec.n < 0) return { day, n: 0 };
  return { day, n: rec.n };
}
function pinCreatesToday() { return pinCreateRecord().n; }
function reservePinCreate() {
  const rec = pinCreateRecord();
  if (rec.n >= PIN_CREATE_DAILY_CAP) return false;
  rec.n += 1;
  localStorage.setItem(PIN_CREATE_KEY, JSON.stringify(rec));
  return true;
}
function pinLockRecord() {
  const rec = pinRead(PIN_LOCK_KEY);
  const base = { fails: 0, until: 0, waitMs: PIN_LOCK_BASE_MS };
  if (!rec) return base;
  const waitMs = typeof rec.waitMs === "number" && rec.waitMs >= PIN_LOCK_BASE_MS ? rec.waitMs : PIN_LOCK_BASE_MS;
  return {
    fails: typeof rec.fails === "number" && rec.fails > 0 ? rec.fails : 0,
    until: typeof rec.until === "number" && rec.until > 0 ? rec.until : 0,
    waitMs
  };
}
function pinLockoutRemaining(now = Date.now()) {
  const until = pinLockRecord().until;
  return until > now ? until - now : 0;
}
function pinFormatRemaining(ms) {
  const totalSec = Math.max(1, Math.ceil(ms / 1000));
  const hours = Math.floor(totalSec / 3600);
  const min = Math.floor((totalSec % 3600) / 60);
  const sec = totalSec % 60;
  const bit = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  const parts = [];
  if (hours) parts.push(bit(hours, "hour"));
  if (min) parts.push(bit(min, "minute"));
  if (sec && !hours) parts.push(bit(sec, "second"));
  return parts.join(" ");
}
function pinLockoutMessage(now = Date.now()) {
  const ms = pinLockoutRemaining(now);
  return ms ? "Too many wrong PINs. Try again in " + pinFormatRemaining(ms) + "." : "";
}
/* A successful unlock clears the streak. Five more misses after a wait doubles the next wait. */
function noteWrongPin(now = Date.now()) {
  const rec = pinLockRecord();
  if (rec.until > now) return;
  rec.fails += 1;
  if (rec.fails >= PIN_WRONG_LIMIT) {
    rec.until = now + rec.waitMs;
    rec.waitMs *= 2;
    rec.fails = 0;
  }
  localStorage.setItem(PIN_LOCK_KEY, JSON.stringify(rec));
}
function clearPinLockout() { localStorage.removeItem(PIN_LOCK_KEY); }
function pinKeyFor(pin, salt) {
  return crypto.subtle.importKey("raw", _te.encode(pin), "PBKDF2", false, ["deriveKey"]).then(base =>
    crypto.subtle.deriveKey({ name: "PBKDF2", salt, iterations: 150000, hash: "SHA-256" },
      base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]));
}
async function persistPin() {
  // snapshot — pinLock() may null these while we're awaiting the encrypt
  const key = pinKey, locator = pinLocator, salt = pinSalt;
  if (!key || !locator) return;
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const data = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, _te.encode(JSON.stringify(store)));
  localStorage.setItem(locator, JSON.stringify({ v: 1, salt: b64(salt), iv: b64(iv), data: b64(data) }));
}
const hasLegacy = () => !!localStorage.getItem(LEGACY_KEY);
const clearLegacy = () => { localStorage.removeItem(LEGACY_KEY); localStorage.removeItem("lds.v1"); };
const guestHasProgress = () => persistMode === "guest" && store &&
  Object.values(store.subjects).some(s => (s.quiz && s.quiz.totalAnswered > 0) || Object.keys(s.recall || {}).length > 0);

/* returns "unlocked" | "none" | "wrong" | "locked" */
async function pinUnlock(pin) {
  if (pinLockoutRemaining()) return "locked";
  const locator = await pinLocatorFor(pin);
  const raw = localStorage.getItem(locator);
  if (!raw) return "none";
  let blob; try { blob = JSON.parse(raw); } catch { blob = null; }
  let key, salt, json;
  try {
    salt = unb64(blob.salt);
    key = await pinKeyFor(pin, salt);
    json = _td.decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(blob.iv) }, key, unb64(blob.data)));
  } catch { noteWrongPin(); return pinLockoutRemaining() ? "locked" : "wrong"; }
  const j = JSON.parse(json);
  store = Object.assign(freshStore(), j); store.subjects = store.subjects || {};
  persistMode = "pin"; pinKey = key; pinLocator = locator; pinSalt = salt;
  sessionStorage.removeItem(GUEST_KEY);
  clearPinLockout();
  await migrateLearnPlaintext();
  return "unlocked";
}
/* creates a new account at this PIN, adopting the current session's state.
   returns "created" | "bad-pin" | "capped" | "locked" */
async function pinCreate(pin) {
  if (!PIN_RE.test(String(pin ?? ""))) return "bad-pin";
  if (pinLockoutRemaining()) return "locked";
  if (!reservePinCreate()) return "capped";
  pinSalt = crypto.getRandomValues(new Uint8Array(16));
  pinKey = await pinKeyFor(pin, pinSalt);
  pinLocator = await pinLocatorFor(pin);
  persistMode = "pin";
  clearLegacy(); sessionStorage.removeItem(GUEST_KEY);
  await persistPin();
  await migrateLearnPlaintext();
  return "created";
}
function pinLock() {
  clearTimeout(_saveT);
  if (persistMode === "pin") { try { persistPin(); } catch { } }
  persistMode = "guest"; pinKey = null; pinLocator = null; pinSalt = null;
  store = freshStore();
  sessionStorage.removeItem(GUEST_KEY);
  sessionStorage.removeItem(ENTERED_KEY);
}
function hasEntered() {
  return persistMode === "pin" || sessionStorage.getItem(ENTERED_KEY) === "guest";
}
function markGuestEntered() {
  sessionStorage.setItem(ENTERED_KEY, "guest");
}
function syncGate() {
  if (hasEntered()) delete document.body.dataset.gate;
  else document.body.dataset.gate = "1";
}
async function submitPin(pinInput, hintEl) {
  const pin = ((pinInput && pinInput.value) || "").trim();
  if (!hintEl) return;
  if (!PIN_RE.test(pin)) { hintEl.textContent = PIN_LENGTH_MESSAGE; return; }
  const locked = pinLockoutMessage();
  if (locked) { hintEl.textContent = locked; return; }
  const exists = !!localStorage.getItem(await pinLocatorFor(pin));
  if (exists) {
    if (guestHasProgress() && !confirm("Switching to your saved account will discard this guest session. Continue?")) return;
    const r = await pinUnlock(pin);
    if (r === "locked" || pinLockoutRemaining()) { hintEl.textContent = pinLockoutMessage(); return; }
    if (r !== "unlocked") { hintEl.textContent = "Wrong PIN or corrupted data."; return; }
    await applyStoreSwap();
  } else if (pinCreatesToday() >= PIN_CREATE_DAILY_CAP) {
    hintEl.textContent = PIN_CREATE_CAP_MESSAGE;
  } else if (confirm("No account with this PIN. Create one? Your current session's progress becomes its starting point.")) {
    const created = await pinCreate(pin);
    if (created !== "created") {
      hintEl.textContent = created === "locked" ? pinLockoutMessage()
        : created === "capped" ? PIN_CREATE_CAP_MESSAGE
        : PIN_LENGTH_MESSAGE;
      return;
    }
    await applyStoreSwap();
  }
}
function loadStore() {
  let j; try { j = JSON.parse(sessionStorage.getItem(GUEST_KEY)); } catch { j = null; }
  if (!j) { try { j = JSON.parse(localStorage.getItem(LEGACY_KEY)); } catch { j = null; } } // legacy: read-only
  store = (j && j.v === 2) ? Object.assign(freshStore(), j) : freshStore();
  store.subjects = store.subjects || {};
}
function useSubject(sid) {
  store.activeSubject = sid;
  if (!store.subjects[sid]) store.subjects[sid] = freshSubjectState();
  S = store.subjects[sid];
  S.quiz = Object.assign(freshQuiz(), S.quiz || {});
  if (!S.quiz.tally || typeof S.quiz.tally !== "object") S.quiz.tally = {};
  if (!Object.keys(S.quiz.tally).length && Array.isArray(S.quiz.correctRuleIds))
    S.quiz.correctRuleIds.forEach(rid => { S.quiz.tally[rid] = { right: 1, wrong: 0, streak: 1, last: "correct" }; });
  Object.values(S.quiz.tally).forEach(t => {
    if (typeof t.streak !== "number") t.streak = t.last === "correct" ? 1 : 0;
    if (t.fsrs && typeof t.fsrs === "object" && globalThis.LDSFsrs) {
      // keep serialized shape; due mirror for legacy readers
      const due = LDSFsrs.cardDueAt(t);
      if (due != null) t.due = due;
    }
  });
  if (!S.quiz.lastModeByRule || typeof S.quiz.lastModeByRule !== "object") S.quiz.lastModeByRule = {};
  if (!["forYou", "review"].includes(S.feedTab)) S.feedTab = "forYou";
  // The adaptive feed now has one automatic policy, including for saved accounts.
  delete S.forYouMode;
  if (typeof S.barPrep !== "boolean") S.barPrep = false;
  if (typeof S.denseDaily !== "boolean") S.denseDaily = false;
  if (!DENSE_GOAL_CHOICES.includes(S.denseGoal)) S.denseGoal = DENSE_DAILY_GOAL;
  if (typeof S.weakClearGoal !== "number" || S.weakClearGoal < 1) S.weakClearGoal = DENSE_WEAK_CLEAR_GOAL;
  if (!S.recall || typeof S.recall !== "object" || Array.isArray(S.recall)) S.recall = {};
  if (session.masteredAtStart == null) session.masteredAtStart = -1; // filled on first feed render
}

function displayHandle(p) {
  if (!p) return "";
  const h = String(p.handle || "").replace(/^@/, "");
  return h ? "@" + h : (String(p.name || "").startsWith("@") ? p.name : "");
}
function classifyFeedPost(p) {
  if (!p) return "thread";
  if (p.type === "diary" || p.feedKind === "diary") return "diary";
  if (p.type === "snack" || p.feedKind === "snack" || p.type === "single") return "snack";
  return "thread";
}
let _saveT;
function saveSoon() {
  clearTimeout(_saveT);
  _saveT = setTimeout(() => {
    try {
      if (persistMode === "pin") persistPin();
      else sessionStorage.setItem(GUEST_KEY, JSON.stringify(store));
    } catch { }
  }, 250);
}

/* ---------- data / subjects ---------- */
let DB, byPersona = {}, byRule = {}, byPost = {}, byQuiz = {}, byRuleQuiz = {}, byRuleBlackletter = {};
let SUBJECTS = [], subjById = {};
async function boot() {
  loadStore();
  SUBJECTS = (await (await fetch("subjects.json", { cache: "no-cache" })).json()).subjects;
  SUBJECTS.forEach(s => subjById[s.id] = s);
  const active = store.activeSubject && subjById[store.activeSubject] ? store.activeSubject : SUBJECTS[0].id;
  await loadSubject(active);
  buildChrome();
  if (!location.hash || location.hash === "#") history.replaceState(null, "", "#home");
  window.addEventListener("hashchange", route);
  route();
}
async function loadSubject(sid) {
  useSubject(sid);
  const meta = subjById[sid];
  DB = await (await fetch(meta.file, { cache: "no-cache" })).json();
  for (const k of ["personas","rules","posts","quiz"]) DB[k] = (DB[k] || []).filter(Boolean);
  byPersona = {}; byRule = {}; byPost = {}; byQuiz = {}; byRuleQuiz = {}; byRuleBlackletter = {};
  DB.personas.filter(Boolean).forEach(p => byPersona[p.id] = p);
  DB.rules.filter(Boolean).forEach(r => byRule[r.id] = r);
  DB.posts.filter(Boolean).forEach(p => byPost[p.id] = p);
  DB.quiz.filter(Boolean).forEach(q => { byQuiz[q.id] = q; (byRuleQuiz[q.ruleId] = byRuleQuiz[q.ruleId] || []).push(q.id); });
  indexBlackletter();
  round = null;                                              // reset the quiz round for the new subject
  densePack = null;
  recallQueue = null;
  recallSetIds = [];
  recallIncludeGot = false;
  quizTopic = null;
  learnSession = null;
  session = freshSession();
  saveSoon();
}
async function switchSubject(sid, view = "feed") {
  closeAcctMenu();
  if (sid === store.activeSubject) {
    if (view && location.hash !== "#" + view) { location.hash = "#" + view; route(); }
    return;
  }
  await loadSubject(sid);
  buildChrome();
  location.hash = "#" + (view || "feed");
  route();
}

/* ---------- nav chrome ---------- */

/* Clear LoadingSkeleton region: drop aria-busy + restore label after real paint. */
function clearLoadingRegion(node, label) {
  if (!node) return;
  node.removeAttribute("aria-busy");
  if (label != null) node.setAttribute("aria-label", label);
  else node.removeAttribute("aria-label");
}

function buildChrome() {
  // left rail + bottom tabbar
  const items = NAV;
  const railNav = $("#railNav");
  railNav.innerHTML = items.map(n =>
    `<a href="#${n.v}" data-view="${n.v}">${n.icon}<span>${n.label}</span></a>`).join("");
  clearLoadingRegion(railNav); // aside owns Primary label; drop Loading bones
  $("#tabbar").innerHTML = items.map(n =>
    `<a href="#${n.v}" data-view="${n.v}" aria-label="${n.label}">${n.icon}<span>${n.short || n.label}</span></a>`).join("");
  // Ranking is automatic; the only feed choice is whether to review misses.
  $("#feedTabs").innerHTML =
    `<button data-tab="forYou" role="tab">For You</button><button data-tab="review" role="tab">Review</button>`;
  $("#feedTabs").onclick = e => {
    const b = e.target.closest("[data-tab]");
    if (!b) return;
    S.feedTab = b.dataset.tab; S.author = null; saveSoon(); syncControls(); renderFeed(true);
  };
  renderUnitChips();
  const rt = $("#railToggle");
  if (rt) rt.onclick = () => { store.railCollapsed = !store.railCollapsed; saveSoon(); applyRail(); };
  renderAccount();
  applyRail();
}
/* account switcher (each subject = an "account") */
function subjMono(x) {
  const words = String(x.name || x.id).replace(/[^A-Za-z ]/g, " ").split(/\s+/).filter(w => /^[A-Z]/.test(w));
  if (words.length > 1) return words.map(w => w[0]).join("").slice(0, 3);
  const one = String(x.name || x.id);
  return one === one.toUpperCase() ? one.slice(0, 3) : one.slice(0, 2);
}
function subjBadge(x) { return `<span class="acct-badge" aria-hidden="true">${esc(subjMono(x))}</span>`; }
function renderAccount() {
  const a = subjById[store.activeSubject];
  const mode = persistMode === "pin" ? "saved" : "warm-up";
  const chip = subjBadge(a) +
    `<span class="acct-meta"><span class="acct-name">${esc(a.name)}</span><span class="acct-tag">${esc(a.tag)} · ${mode}</span></span>` +
    `<svg class="acct-caret" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9l6 6 6-6"/></svg>`;
  $$(".acct-chip").forEach(c => {
    c.innerHTML = chip;
    c.title = a.name;
    c.setAttribute("aria-label", "Switch account — " + a.name);
    c.onclick = toggleAcctMenu;
  });
  const pinBox = persistMode === "pin"
    ? `<div class="pin-box"><div class="pin-status on">Signed in with PIN · progress saves on this browser</div>
       <button class="btn ghost" data-pin-lock>Lock &amp; switch to guest</button></div>`
    : `<div class="pin-box"><div class="pin-status">Guest · ${GUEST_WARMUP_CAP} free questions · nothing is saved after you close this tab</div>
       <div class="pin-row">
         <input id="pinInput" type="password" inputmode="numeric" autocomplete="off" placeholder="PIN (4-8 digits)">
         <button class="btn" data-pin-go>Continue with PIN</button>
       </div>
       <div class="pin-hint" id="pinHint">New PIN creates a saved account on this browser; an existing PIN opens it. A PIN unlocks every question, Dense Daily and saved mastery. Use 4 to 8 digits. Forgotten PINs can't be recovered.</div>
       ${hasLegacy() ? `<div class="pin-legacy">Old saved progress found on this browser — it's loaded now. Set a PIN to keep it, or <button data-legacy-discard>delete it</button>.</div>` : ""}</div>`;
  const menu = $("#acctMenu");
  menu.innerHTML = `<div class="acct-sheet"><div class="acct-sheet-title">Your accounts</div>` +
    SUBJECTS.map(x => `<button class="acct-item${x.id === store.activeSubject ? " on" : ""}" data-subj="${x.id}">` +
      subjBadge(x) +
      `<span class="acct-meta"><span class="acct-name">${esc(x.name)}</span><span class="acct-blurb">${esc(x.blurb)}</span></span>` +
      `${x.id === store.activeSubject ? '<span class="acct-check">✓</span>' : ""}</button>`).join("") +
    pinBox + `</div>`;
  menu.onclick = e => { const b = e.target.closest("[data-subj]"); if (b) switchSubject(b.dataset.subj); else if (e.target === menu) closeAcctMenu(); };
  const go = menu.querySelector("[data-pin-go]");
  if (go) go.onclick = () => submitPin(menu.querySelector("#pinInput"), menu.querySelector("#pinHint"));
  const lock = menu.querySelector("[data-pin-lock]");
  if (lock) lock.onclick = async () => { pinLock(); await applyStoreSwap(); };
  const disc = menu.querySelector("[data-legacy-discard]");
  if (disc) disc.onclick = e => {
    e.stopPropagation();
    if (confirm("Delete the old saved progress from this browser? This can't be undone.")) { clearLegacy(); renderAccount(); $("#acctMenu").classList.add("open"); }
  };
}
/* after unlock / create / lock: reload the active subject from the (new) store and re-render everything */
async function applyStoreSwap() {
  closeAcctMenu();
  const active = store.activeSubject && subjById[store.activeSubject] ? store.activeSubject : SUBJECTS[0].id;
  await loadSubject(active);
  buildChrome();
  location.hash = "#home";
  route();
}
function toggleAcctMenu() { $("#acctMenu").classList.toggle("open"); }
function closeAcctMenu() { const m = $("#acctMenu"); if (m) m.classList.remove("open"); }
function applyRail() {
  document.body.dataset.rail = store.railCollapsed ? "collapsed" : "open";
  const t = $("#railToggle");
  if (t) { t.setAttribute("aria-expanded", String(!store.railCollapsed)); t.setAttribute("aria-label", store.railCollapsed ? "Expand menu" : "Collapse menu"); }
}
function syncControls() {
  $$("#feedTabs [data-tab]").forEach(b => {
    const active = b.dataset.tab === S.feedTab;
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", String(active));
  });
  const filters = $("#topicFilters");
  if (filters) {
    filters.hidden = !$("#unitChips").children.length;
    $("summary", filters).textContent = filterLabel() || (subjectLayout() ? (S.barPrep ? "Bar prep topics" : "Course topics") : "Topics");
  }
  const rb = $('#feedTabs [data-tab="review"]');
  if (rb) { const n = reviewCount(); rb.innerHTML = n ? `Review <span class="tab-badge">${n}</span>` : "Review"; }
  if (subjectLayout()) {
    $$("#unitChips [data-bar]").forEach(b => b.classList.toggle("active", (b.dataset.bar === "1") === !!S.barPrep));
    $$("#unitChips [data-block]").forEach(b => b.classList.toggle("active", (b.dataset.block || "") === (S.block || "")));
  } else {
    $$("#unitChips [data-unit]").forEach(b => b.classList.toggle("active", (b.dataset.unit ? +b.dataset.unit : null) === (S.unit || null)));
  }
}
function unitLabel(u) {
  const prefix = (subjById[store.activeSubject] && subjById[store.activeSubject].unitLabel)
    || (store.activeSubject === "pr" ? "Ch " : "Unit ");
  return prefix + u;
}
function subjectLayout() {
  return (subjById[store.activeSubject] && subjById[store.activeSubject].layout) || null;
}
function layoutBlocks() {
  const layout = subjectLayout();
  if (!layout) return [];
  return S.barPrep ? layout.course.concat(layout.bar) : layout.course;
}
function ruleBlockId(rid) {
  const layout = subjectLayout();
  if (!layout) return null;
  const blocks = (layout.course || []).concat(layout.bar || []);
  for (const b of blocks) if (b.rules.includes(rid)) return b.id;
  return null;
}
function visibleRuleSet() {
  const layout = subjectLayout();
  if (!layout) return null;
  const ids = new Set();
  layoutBlocks().forEach(b => b.rules.forEach(id => ids.add(id)));
  return ids;
}
function isVisibleRule(rid) {
  const set = visibleRuleSet();
  return !set || set.has(rid);
}
function revealRuleIfHidden(rid) {
  if (!rid || isVisibleRule(rid)) return;
  const layout = subjectLayout();
  if (!layout) return;
  S.barPrep = true;
  S.block = null;
  renderUnitChips();
}
function filterLabel() {
  const layout = subjectLayout();
  if (layout && S.block) {
    const b = layoutBlocks().find(x => x.id === S.block);
    return b ? b.label : "";
  }
  return S.unit ? unitLabel(S.unit) : "";
}
function refreshAfterFilter() {
  round = null;
  quizTopic = null;
  saveSoon();
  syncControls();
  if (document.body.dataset.view === "feed") renderFeed(true);
  else if (document.body.dataset.view === "quiz") renderQuiz();
  else if (document.body.dataset.view === "write") renderWrite();
  else if (document.body.dataset.view === "recall") {
    recallQueue = null;
    recallSetIds = [];
    recallIncludeGot = false;
    if (location.hash !== "#recall") location.hash = "#recall";
    else renderRecall(null);
  }
  else if (document.body.dataset.view === "learn") renderLearn();
  else if (document.body.dataset.view === "progress") renderProgress();
}
/* unit filter chips — named syllabus blocks when a subject has layout; otherwise Unit/Ch N */
function renderUnitChips() {
  const box = $("#unitChips"); if (!box) return;
  const layout = subjectLayout();
  if (layout) {
    const blocks = layoutBlocks();
    if (S.block && !blocks.some(b => b.id === S.block)) S.block = null;
    const mode = `<button data-bar="0">${esc(layout.courseLabel || "Course")}</button>` +
      `<button data-bar="1">${esc(layout.barLabel || "Bar prep")}</button>` +
      `<span class="unit-chips-gap" aria-hidden="true"></span>`;
    const barOnly = (layout.bar || []).filter(b => !(layout.course || []).some(c => c.id === b.id));
    const barHint = (!S.barPrep && barOnly.length)
      ? `<button type="button" class="layout-hint" data-bar-hint title="Course view hides bar-only MBE blocks">Course hides ${barOnly.length} bar-only blocks (${barOnly.slice(0, 3).map(b => b.label).join(", ")}${barOnly.length > 3 ? "…" : ""}). Tap <b>Bar prep</b> for the full MBE set.</button>`
      : (S.barPrep ? `<span class="layout-hint layout-hint--on" aria-live="polite">Bar prep on — course + bar blocks visible.</span>` : "");
    const blockBtns = blocks.map(b => `<button data-block="${esc(b.id)}">${esc(b.label)}</button>`).join("");
    box.innerHTML = mode + `<button data-block="">All</button>` +
      blockBtns +
      barHint;
    const barBtn = box.querySelector('[data-bar="1"]');
    if (barBtn && layout.barLabel) barBtn.title = "Show course topics plus bar-only MBE blocks (Relevance, Authentication, …)";
    box.onclick = e => {
      const hint = e.target.closest("[data-bar-hint]");
      if (hint) {
        S.barPrep = true;
        if (S.block && !layoutBlocks().some(b => b.id === S.block)) S.block = null;
        renderUnitChips();
        refreshAfterFilter();
        return;
      }
      const modeBtn = e.target.closest("[data-bar]");
      if (modeBtn) {
        S.barPrep = modeBtn.dataset.bar === "1";
        if (S.block && !layoutBlocks().some(b => b.id === S.block)) S.block = null;
        renderUnitChips();
        refreshAfterFilter();
        return;
      }
      const b = e.target.closest("[data-block]");
      if (!b) return;
      S.block = b.dataset.block || null;
      refreshAfterFilter();
    };
    syncControls();
    return;
  }
  const units = uniq(DB.rules.map(r => r.unit).filter(Boolean)).sort((a, b) => Number(a) - Number(b));
  if (units.length < 2) { box.innerHTML = ""; if (S.unit) S.unit = null; syncControls(); return; }
  if (S.unit && !units.includes(S.unit)) S.unit = null;
  const unitBtns = units.map(u => `<button data-unit="${u}">${unitLabel(u)}</button>`).join("");
  box.innerHTML = `<button data-unit="">All</button>` +
    unitBtns;
  box.onclick = e => { const b = e.target.closest("[data-unit]"); if (!b) return; S.unit = b.dataset.unit ? +b.dataset.unit : null; refreshAfterFilter(); };
  syncControls();
}
function unitPosts() {
  let posts = DB.posts.filter(p => isVisibleRule(p.ruleId));
  const layout = subjectLayout();
  if (layout && S.block) posts = posts.filter(p => ruleBlockId(p.ruleId) === S.block);
  else if (!layout && S.unit) posts = posts.filter(p => (byRule[p.ruleId] || {}).unit === S.unit);
  return posts;
}
function quizPool() {
  if (quizTopic && byRule[quizTopic]) return DB.quiz.filter(q => q.ruleId === quizTopic);
  let quiz = DB.quiz.filter(q => isVisibleRule(q.ruleId));
  const layout = subjectLayout();
  if (layout && S.block) quiz = quiz.filter(q => ruleBlockId(q.ruleId) === S.block);
  else if (!layout && S.unit) quiz = quiz.filter(q => (byRule[q.ruleId] || {}).unit === S.unit);
  return quiz;
}
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

/* ---------- router ---------- */
function route() {
  const raw = location.hash.slice(1);
  const [base0, detail, sub] = raw.split("/");
  const base = !base0 ? "home" : (viewIds().includes(base0) ? base0 : "feed");
  if (base0 && base0 !== base && location.hash !== "#feed" && (base0 === "shorts" || !viewIds().includes(base0))) {
    history.replaceState(null, "", "#feed" + (detail ? "/" + detail : ""));
  }
  setView(base);
  if (base === "home") renderHome();
  else if (base === "feed") {
    renderFeed(true);
    if (detail && detail.startsWith("post-")) goToPost(detail.slice(5));
  } else if (base === "quiz") {
    renderQuiz(quizTopicFromHash(detail));
  } else if (base === "recall") {
    renderRecall(detail || null);
  } else if (base === "learn") {
    renderLearn(detail || null, sub || null);
  } else if (base === "about") {
    renderAbout();
  } else if (base === "write") {
    renderWrite(detail || null);
  } else if (base === "progress") renderProgress();
  renderSidebar();
}
function setView(v) {
  document.body.dataset.view = v;
  syncGate();
  viewIds().forEach(x => { const n = $("#" + x); if (n) n.hidden = x !== v; });
  const navView = v === "progress" ? "home" : v; // Progress opens from the Dashboard
  $$("[data-view]").forEach(a => a.classList.toggle("active", a.dataset.view === navView));
  if (v !== "feed" && v !== "quiz") {
    window.scrollTo(0, 0);
    if (typeof requestAnimationFrame === "function") {
      requestAnimationFrame(() => requestAnimationFrame(() => window.scrollTo(0, 0)));
    }
  }
}

function avatarUrl(src) {
  // Prefer WebP when present; persona banks keep .jpg paths (unique-face map unchanged).
  return /\.jpe?g$/i.test(src) ? src.replace(/\.jpe?g$/i, ".webp") : src;
}
function avatar(pid, sm) {
  const p = byPersona[pid]; const e = el("div", "avatar" + (sm ? " avatar--sm" : ""));
  e.style.background = p.avatar.color; e.textContent = p.avatar.initials; // monogram shows behind / on failure
  if (p.avatar.src) {
    const img = new Image(); img.alt = "";
    const orig = p.avatar.src;
    const prefer = avatarUrl(orig);
    img.onerror = () => {
      if (img.dataset.fb !== "1" && prefer !== orig) {
        img.dataset.fb = "1";
        img.src = orig; // jpg fallback
        return;
      }
      img.remove(); // monogram
    };
    e.appendChild(img);               // connected, so it loads (covers the monogram via CSS)
    img.src = prefer;
  }
  return e;
}
function timeAgo(o) { return o < 2 ? "1m" : o < 22 ? o + "h" : Math.max(1, Math.round(o / 22)) + "d"; }

function postNode(post) {
  const author = byPersona[post.authorId], rule = byRule[post.ruleId];
  if (!author || !rule) return el("article", "post");
  const node = el("article", "post post--compact"); node.dataset.id = post.id;
  node.dataset.kind = classifyFeedPost(post);
  const av = avatar(post.authorId);
  const got = !!S.gotIt[post.id];
  const hasQuiz = DB.quiz.some(q => q.ruleId === post.ruleId);
  const kind = classifyFeedPost(post);
  const bodyText = (post.body || "").trim();
  const hook = (post.hook || "").trim();
  const repeatsHook = hook && bodyText.startsWith(hook);

  node.innerHTML = `
    <div class="post-head">
      <div class="who">
        <button type="button" class="name author-link" data-act="shelf" data-author="${esc(post.authorId)}" title="More from this author">${esc(displayHandle(author))}</button>
        <div class="meta">${timeAgo(post.createdOrder)}</div>
      </div>
    </div>
    ${hook && !repeatsHook ? `<div class="post-hook">${esc(hook)}</div>` : ""}
    <div class="rule-chip">${esc(rule.cite)}</div>
    <div class="body-slot"></div>
    <div class="thread-slot"></div>
    <div class="actions">
      <button class="act gotit${got ? " on" : ""}" data-act="gotit" data-id="${post.id}" aria-pressed="${got}">${I.check}<span>Got it</span></button>
      <button class="act" data-act="comment" data-id="${post.id}" aria-label="Comments" title="Comments">${I.comment}<span class="n">${(post.comments || []).length}</span></button>
      ${hasQuiz ? `<button class="act test" data-act="test" data-id="${post.id}">${I.test}<span>Test me</span></button>` : ""}
    </div>
    <div class="reply-preview" data-preview="${post.id}"></div>
    <div class="footnotes" data-foot="${post.id}"></div>
    <div class="replies-more" data-more="${post.id}"></div>`;

  node.querySelector(".post-head").prepend(av);
  attachExpandable(node.querySelector(".body-slot"), bodyText, post.type === "thread" || (post.media && post.media.format === "steps") ? "lead" : "", BODY_LIMIT);
  const media = post.media;
  if (media && media.format === "steps" && Array.isArray(media.steps) && media.steps.length) {
    node.querySelector(".thread-slot").appendChild(mediaStepsNode(media.steps));
  } else if ((post.type === "thread" || kind === "diary" || kind === "snack") && post.cards && post.cards.length) {
    // snacks: long treatise lives in expandable thread cards only
    const wrap = threadNode(post.cards);
    if (kind === "snack") {
      wrap.classList.add("thread--collapsed");
      const tog = el("button", "thread-toggle");
      tog.type = "button";
      tog.textContent = "Open rule thread";
      tog.onclick = () => {
        const open = wrap.classList.toggle("is-open");
        tog.textContent = open ? "Hide rule thread" : "Open rule thread";
      };
      node.querySelector(".thread-slot").append(tog, wrap);
    } else {
      node.querySelector(".thread-slot").appendChild(wrap);
    }
  }
  const comments = post.comments || [];
  if (comments.length) {
    const preview = node.querySelector("[data-preview]");
    preview.appendChild(commentsNode(comments.slice(0, PREVIEW_COMMENTS)));
    const rest = comments.length - PREVIEW_COMMENTS;
    if (rest > 0) {
      node.querySelector("[data-foot]").appendChild(commentsNode(comments.slice(PREVIEW_COMMENTS)));
      const more = el("button", "view-replies");
      more.type = "button";
      more.dataset.act = "comment";
      more.dataset.id = post.id;
      more.setAttribute("aria-expanded", "false");
      more.textContent = `Show ${rest} ${rest === 1 ? "reply" : "replies"}`;
      node.querySelector("[data-more]").appendChild(more);
    }
  }
  return node;
}

function threadNode(cards) {
  const wrap = el("div", "thread");
  const strip = el("div", "thread-strip");
  cards.forEach(c => {
    const card = el("div", "thread-card");
    card.insertAdjacentHTML("beforeend", `<h4>${esc(c.heading)}</h4>`);
    const slot = el("div", "card-body-slot");
    card.appendChild(slot);
    attachExpandable(slot, c.body, "", CARD_LIMIT);
    strip.appendChild(card);
  });
  const dots = el("div", "dots");
  cards.forEach((_, i) => { const d = el("i"); if (!i) d.className = "on"; dots.appendChild(d); });
  strip.addEventListener("scroll", () => {
    const w = strip.firstChild.getBoundingClientRect().width + 10;
    const idx = Math.round(strip.scrollLeft / w);
    [...dots.children].forEach((d, i) => d.classList.toggle("on", i === idx));
  }, { passive: true });
  wrap.append(strip, dots);
  return wrap;
}

/** Ordered text step cards. */
function mediaStepsNode(steps) {
  return LDSMedia.mediaStepsNode(document, steps, {
    attachExpandable,
    cardLimit: CARD_LIMIT
  });
}

function commentsNode(comments) {
  const frag = document.createDocumentFragment();
  comments.forEach(c => {
    const a = byPersona[c.authorId];
    const row = el("div", "cmt k-" + c.kind + (c.replyTo ? " reply" : ""));
    row.appendChild(avatar(c.authorId, true));
    const body = el("div", "cmt-body");
    const tag = KIND_TAG[c.kind] ? `<span class="kind">${KIND_TAG[c.kind]}</span>` : "";
    body.innerHTML = `<span class="name">${esc(displayHandle(a))}</span>${tag}<p>${esc(c.body)}</p>`;
    row.appendChild(body);
    frag.appendChild(row);
  });
  return frag;
}

/* ---------- feed + infinite scroll + seen ---------- */
let feedList = [], feedCursor = 0, sentinel, loadObs, seenObs;
/* ---------- session + remediation helpers ---------- */
function todayKey() {
  try { return new Date().toLocaleDateString("en-CA"); } catch (_) { return new Date().toISOString().slice(0, 10); }
}
function ensureDayStats() {
  const q = S.quiz;
  const key = todayKey();
  if (q.dayKey !== key) { q.dayKey = key; q.dayAnswered = 0; q.dayGotIt = {}; }
  if (!q.dayGotIt || typeof q.dayGotIt !== "object") q.dayGotIt = {};
  return q;
}
function bumpDayAnswered() { ensureDayStats(); S.quiz.dayAnswered = (S.quiz.dayAnswered || 0) + 1; }
/** Credit a feed "got it" once per post per day toward GOAL (microquiz already goes through answer()). */
function creditGotItTowardGoal(postId) {
  if (!postId) return false;
  ensureDayStats();
  if (S.quiz.dayGotIt[postId]) return false;
  S.quiz.dayGotIt[postId] = 1;
  bumpDayAnswered();
  return true;
}
function dayGoal() { return S.denseDaily ? (S.denseGoal || DENSE_DAILY_GOAL) : DAILY_GOAL; }
function weakClearGoal() { return S.denseDaily ? (S.weakClearGoal || DENSE_WEAK_CLEAR_GOAL) : 0; }
function dayProgress() {
  ensureDayStats();
  return {
    done: S.quiz.dayAnswered || 0,
    goal: dayGoal(),
    weakCleared: sessionWeakCleared(),
    weakGoal: weakClearGoal(),
    dense: !!S.denseDaily
  };
}
function ruleAccuracy(rid) {
  const t = S.quiz.tally[rid];
  if (!t) return null;
  const n = (t.right || 0) + (t.wrong || 0);
  if (!n) return null;
  return { pct: Math.round(100 * (t.right || 0) / n), n, right: t.right || 0, wrong: t.wrong || 0 };
}
function loadDenseDrillRound(ruleId, n = DENSE_DRILL_SIZE) {
  revealRuleIfHidden(ruleId);
  const ids = byRuleQuiz[ruleId] || [];
  if (!ids.length) return false;
  const seen = S.quiz.qseen || (S.quiz.qseen = {});
  const ranked = [...ids].sort((a, b) => (seen[a] || 0) - (seen[b] || 0) || Math.random() - 0.5);
  round = [];
  for (let i = 0; i < n; i++) round.push(ranked[i % ranked.length]);
  served = 0;
  return true;
}
function buildDenseChain(seedRid) {
  const weak = weakRulesRanked(DENSE_CHAIN_MAX);
  let chain = weak.map(w => w.rid);
  if (seedRid) {
    chain = [seedRid, ...chain.filter(rid => rid !== seedRid)].slice(0, DENSE_CHAIN_MAX);
  }
  if (!chain.length) {
    const fresh = poolRules().filter(rid => byRuleQuiz[rid] && byRuleQuiz[rid].length && !ruleMastered(rid));
    chain = (fresh.length ? fresh : poolRules().filter(rid => byRuleQuiz[rid] && byRuleQuiz[rid].length)).slice(0, Math.min(3, DENSE_CHAIN_MAX));
  }
  return { chain, idx: 0, size: DENSE_DRILL_SIZE, seed: seedRid || null };
}
function navigateQuizSurface() {
  // Stay on #quiz (no /qid) so renderQuiz does not collapse duplicate Drill-10 qids.
  if (location.hash === "#quiz") renderQuiz();
  else location.hash = "#quiz";
}
function startDenseDrill(ruleId, n = DENSE_DRILL_SIZE, opts = {}) {
  if (guestWarmupExhausted()) {
    densePack = null;
    navigateQuizSurface();
    return;
  }
  let size = n || DENSE_DRILL_SIZE;
  if (persistMode === "guest") size = Math.min(size, guestWarmupRemaining());
  if (size <= 0) {
    densePack = null;
    navigateQuizSurface();
    return;
  }
  const chainMode = opts.chain !== false && (opts.forceChain || S.denseDaily || opts.pack);
  if (opts.solo) {
    densePack = { chain: [ruleId], idx: 0, size, seed: ruleId };
  } else if (chainMode) {
    densePack = buildDenseChain(ruleId);
    densePack.size = size;
  } else {
    densePack = { chain: [ruleId], idx: 0, size, seed: ruleId };
  }
  const rid = densePack.chain[densePack.idx];
  if (!loadDenseDrillRound(rid, densePack.size)) {
    densePack = null;
    location.hash = "#quiz";
    return;
  }
  navigateQuizSurface();
}
function startDenseDailyPack() {
  S.denseDaily = true;
  if (!DENSE_GOAL_CHOICES.includes(S.denseGoal)) S.denseGoal = DENSE_DAILY_GOAL;
  saveSoon();
  const top = weakRulesRanked(1)[0];
  startDenseDrill(top ? top.rid : null, DENSE_DRILL_SIZE, { forceChain: true, pack: true });
}
function continueDenseChain() {
  if (!densePack || !densePack.chain) return false;
  if (guestWarmupExhausted()) {
    densePack = null;
    return false;
  }
  densePack.idx += 1;
  if (densePack.idx >= densePack.chain.length) {
    densePack = null;
    return false;
  }
  let size = densePack.size || DENSE_DRILL_SIZE;
  if (persistMode === "guest") size = Math.min(size, guestWarmupRemaining());
  const rid = densePack.chain[densePack.idx];
  if (size <= 0 || !loadDenseDrillRound(rid, size)) {
    densePack = null;
    return false;
  }
  navigateQuizSurface();
  return true;
}
function weakRulesRanked(limit = 5) {
  return poolRules()
    .filter(rid => byRule[rid] && isVisibleRule(rid))
    .map(rid => {
      const t = S.quiz.tally[rid] || { right: 0, wrong: 0 };
      return { rid, weak: ruleWeak(rid), wrong: t.wrong || 0, right: t.right || 0, due: ruleDueReview(rid), writeFail: !!(t.writeFail) };
    })
    .filter(x => x.wrong > 0 || x.due || x.writeFail || x.weak > 0)
    .sort((a, b) => b.weak - a.weak || b.wrong - a.wrong || (b.writeFail - a.writeFail))
    .slice(0, limit);
}

// weakness from quiz tally — drives For You; tapers to 0 as you master a rule
const MASTER_STREAK = 2;  // consecutive corrects to count a rule as mastered; a miss resets to 0
function ruleWeak(rid) { const t = S.quiz.tally[rid]; return t ? Math.max(0, t.wrong - t.right) : 0; }
function ruleMastered(rid) { const t = S.quiz.tally[rid]; return !!t && (t.streak || 0) >= MASTER_STREAK; }
function reviewCount() { return Object.keys(S.quiz.tally).filter(rid => byRule[rid] && isVisibleRule(rid) && S.quiz.tally[rid].wrong > 0 && !ruleMastered(rid)).length; }
function topicWeak(topic) {
  let net = 0, n = 0;
  for (const rid in S.quiz.tally) {
    const r = byRule[rid];
    if (!r || r.topic !== topic || !isVisibleRule(rid)) continue;
    net += ruleWeak(rid); n++;
  }
  return n ? net / n : 0;
}
function buildFeedList() {
  if (S.author) return unitPosts().filter(p => p.authorId === S.author).sort((a, b) => a.createdOrder - b.createdOrder);
  // Review: one post per missed rule, worst first.
  if (S.feedTab === "review") {
    const byRulePost = new Map();
    unitPosts().forEach(p => {
      const t = S.quiz.tally[p.ruleId];
      if (!t || !(t.wrong > 0) || ruleMastered(p.ruleId)) return;
      const prev = byRulePost.get(p.ruleId);
      if (!prev || (p.createdOrder || 0) < (prev.createdOrder || 0)) byRulePost.set(p.ruleId, p);
    });
    return [...byRulePost.values()]
      .sort((a, b) => ruleWeak(b.ruleId) - ruleWeak(a.ruleId) || (S.quiz.tally[b.ruleId].wrong || 0) - (S.quiz.tally[a.ruleId].wrong || 0) || a.createdOrder - b.createdOrder);
  }

  const posts = unitPosts();
  const buckets = { snack: [], thread: [], diary: [] };
  posts.forEach(p => {
    const k = classifyFeedPost(p);
    if (k === "diary") buckets.diary.push(p);
    else if (k === "snack") buckets.snack.push(p);
    else buckets.thread.push(p);
  });
  const scorePost = (p) => {
    let score = Math.random();
    if (!S.seen[p.id]) score += 1.2;
    if (!S.gotIt[p.id]) score += 0.5;
    score += 0.85 * Math.min(ruleWeak(p.ruleId), 4);
    score += 0.25 * Math.min(topicWeak(p.topic), 4);
    const t = S.quiz.tally[p.ruleId];
    if (t && t.last === "wrong" && !ruleMastered(p.ruleId)) score += 1.35;
    if (t && ruleDueReview(p.ruleId)) score += 1.1;
    if (t && t.writeFail) score += 0.9;
    // Keep untried rules and light exploration alongside weak-rule and due-review priority.
    if (!t && Math.random() < 0.22) score += 0.95;
    else if (ruleMastered(p.ruleId) && Math.random() < 0.14) score += 1.15;
    else if (Math.random() < 0.08) score += 0.7;
    return score;
  };
  Object.keys(buckets).forEach(k => buckets[k].sort((a, b) => scorePost(b) - scorePost(a)));

  const contentShare = FEED_MIX.snack + FEED_MIX.thread + FEED_MIX.diary;
  const want = {
    snack: Math.max(1, Math.round(posts.length * (FEED_MIX.snack / contentShare))),
    thread: Math.max(1, Math.round(posts.length * (FEED_MIX.thread / contentShare))),
    diary: Math.max(0, Math.round(posts.length * (FEED_MIX.diary / contentShare)))
  };
  const take = (arr, n) => arr.slice(0, Math.min(n, arr.length));
  let content = []
    .concat(take(buckets.snack, want.snack))
    .concat(take(buckets.thread, want.thread))
    .concat(take(buckets.diary, want.diary));
  const used = new Set(content.map(p => p.id));
  posts.forEach(p => { if (!used.has(p.id)) { content.push(p); used.add(p.id); } });
  content.sort((a, b) => scorePost(b) - scorePost(a));

  return content;
}
function ensureObservers() {
  if (!loadObs) loadObs = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) loadMore(); }, { rootMargin: "600px" });
  if (!seenObs) {
    const timers = new Map();
    seenObs = new IntersectionObserver(es => es.forEach(e => {
      const id = e.target.dataset.id;
      if (e.isIntersecting && e.intersectionRatio >= 0.6) {
        if (!timers.has(id)) timers.set(id, setTimeout(() => { markSeen(id); seenObs.unobserve(e.target); timers.delete(id); }, 650));
      } else if (timers.has(id)) { clearTimeout(timers.get(id)); timers.delete(id); }
    }), { threshold: [0, 0.6] });
  }
}
function markSeen(id) {
  if (!id || id.startsWith("__") || id.startsWith("mq-") || id.startsWith("drill-") || id.startsWith("teaser-") || id.startsWith("dense-")) {
    if (id && !session._seenSynth) session._seenSynth = {};
    if (id && session._seenSynth && !session._seenSynth[id]) {
      session._seenSynth[id] = true;
      session.cardsSeen = (session.cardsSeen || 0) + 1;

    }
    return;
  }
  if (S.seen[id]) return;
  S.seen[id] = true;
  session.cardsSeen = (session.cardsSeen || 0) + 1;
  saveSoon();

}
function ensureSessionBaseline() {
  if (session.masteredAtStart == null || session.masteredAtStart < 0) {
    session.masteredAtStart = poolRules().filter(ruleMastered).length;
  }
}
function sessionWeakCleared() {
  ensureSessionBaseline();
  const now = poolRules().filter(ruleMastered).length;
  return Math.max(0, now - (session.masteredAtStart || 0));
}

function loadMore() {
  const feed = $("#feed");
  if (feedCursor >= feedList.length) { finishFeed(feed); return; }
  const remaining = feedList.length - feedCursor;
  const take = remaining <= BATCH * 2 ? remaining : BATCH;
  const slice = feedList.slice(feedCursor, feedCursor + take);
  feedCursor += slice.length;
  slice.forEach(p => {
    const n = postNode(p);
    feed.insertBefore(n, sentinel);
    if (p && p.id && !String(p.id).startsWith("__") && !S.seen[p.id]) seenObs.observe(n);
  });
  if (feedCursor >= feedList.length) finishFeed(feed);
}
function finishFeed(feed) {
  if (loadObs && sentinel) loadObs.unobserve(sentinel);
  if (feed.querySelector(".terminus")) return;
  const t = el("div", "terminus");
  const layout = subjectLayout();
  const barNudge = (layout && !S.barPrep && (layout.bar || []).length)
    ? `<br><button type="button" class="btn ghost" data-open-bar>Show Bar prep topics</button>`
    : "";
  t.innerHTML = S.feedTab === "review"
    ? `<b>You're caught up on Review.</b>Rules you miss in Quiz will appear here.`
    : `<b>You've reached the end of this mix.</b>Pull down or refresh for a fresh shuffle.${barNudge}`;
  const openBar = t.querySelector("[data-open-bar]");
  if (openBar) openBar.onclick = () => { S.barPrep = true; S.block = null; saveSoon(); renderUnitChips(); renderFeed(true); };
  feed.appendChild(t);
}
function renderFeed(reset) {
  ensureObservers();
  const feed = $("#feed");
  syncControls();
  if (!reset) return;
  feed.innerHTML = "";
  clearLoadingRegion(feed, "Feed");
  ensureSessionBaseline();
  feedList = buildFeedList(); feedCursor = 0;

  if (S.feedTab === "review" && !S.author && !feedList.length) {
    const em = el("div", "empty");
    em.innerHTML = `<b>Clean slate.</b>Miss a quiz question and its rule lands here until you master it.<br><a class="btn" href="#quiz">Take the quiz →</a> <a class="btn ghost" href="#feed" data-foryou>Back to For You</a>`;
    feed.appendChild(em);
    em.querySelector("[data-foryou]").onclick = e => { e.preventDefault(); S.feedTab = "forYou"; saveSoon(); syncControls(); renderFeed(true); };
    return;
  }
  sentinel = el("div"); sentinel.id = "sentinel"; sentinel.style.height = "1px";
  feed.appendChild(sentinel);
  if (S.author) {
    const p = byPersona[S.author];
    const banner = el("div", "terminus"); banner.style.padding = "14px 16px"; banner.style.textAlign = "left";
    banner.innerHTML = `<b style="font-size:15px">Posts by @${esc(p.handle)}</b><a class="btn ghost" href="#feed" style="margin-top:8px" data-clearauthor>Clear filter</a>`;
    feed.insertBefore(banner, sentinel);
    banner.querySelector("[data-clearauthor]").onclick = e => { e.preventDefault(); S.author = null; saveSoon(); renderFeed(true); };
  }
  loadMore();
  loadObs.observe(sentinel);
}

/* feed/saved action delegation */
document.addEventListener("click", e => {
  const dense = e.target.closest("[data-act=dense]");
  if (dense && dense.dataset.rule) {
    e.preventDefault();
    startDenseDrill(dense.dataset.rule, DENSE_DRILL_SIZE, { solo: !S.denseDaily });
    return;
  }
  const denseOn = e.target.closest("[data-act=dense-on]");
  if (denseOn) {
    e.preventDefault();
    S.denseDaily = true;
    if (!DENSE_GOAL_CHOICES.includes(S.denseGoal)) S.denseGoal = DENSE_DAILY_GOAL;
    saveSoon();
    if (document.body.dataset.view === "feed") renderFeed(true);
    else if (document.body.dataset.view === "progress") renderProgress();
    return;
  }
  const denseOff = e.target.closest("[data-act=dense-off]");
  if (denseOff) {
    e.preventDefault();
    S.denseDaily = false;
    densePack = null;
    saveSoon();
    if (document.body.dataset.view === "feed") renderFeed(true);
    else if (document.body.dataset.view === "progress") renderProgress();
    return;
  }
  const densePackBtn = e.target.closest("[data-act=dense-pack]");
  if (densePackBtn) {
    e.preventDefault();
    startDenseDailyPack();
    return;
  }
  const b = e.target.closest("[data-act]"); if (!b) return;
  const id = b.dataset.id, post = byPost[id];
  if (b.dataset.act === "gotit") {
    const was = !!S.gotIt[id];
    S.gotIt[id] = !was;
    if (S.gotIt[id]) creditGotItTowardGoal(id);
    saveSoon();
    b.classList.toggle("on", S.gotIt[id]);
    b.setAttribute("aria-pressed", String(S.gotIt[id]));

  } else if (b.dataset.act === "comment") {
    const f = document.querySelector(`[data-foot="${id}"]`);
    if (!f) return;
    const open = f.classList.toggle("open");
    const more = document.querySelector(`[data-more="${id}"] .view-replies`)
      || document.querySelector(`[data-preview="${id}"] .view-replies`);
    if (more) {
      const rest = (post.comments || []).length - PREVIEW_COMMENTS;
      more.textContent = open
        ? "Hide replies"
        : `Show ${rest} ${rest === 1 ? "reply" : "replies"}`;
      more.setAttribute("aria-expanded", open ? "true" : "false");
      more.classList.toggle("is-open", open);
    }
  } else if (b.dataset.act === "shelf") {
    const aid = b.dataset.author;
    if (!aid) return;
    S.author = aid; S.feedTab = "forYou"; saveSoon();
    location.hash = "#feed";
    renderFeed(true);
  } else if (b.dataset.act === "test") {
    if (post) goToQuizForRule(post.ruleId);
  }
});

/* ---------- deep link: feed -> post ---------- */
function goToPost(id) {
  if (!byPost[id]) return;
  // guarantee visibility: a review-only, author-filtered, or wrong-unit feed may not contain it
  const post = byPost[id];
  revealRuleIfHidden(post.ruleId);
  const postUnit = (byRule[post.ruleId] || {}).unit;
  const postBlock = ruleBlockId(post.ruleId);
  const wrongBlock = subjectLayout() && S.block && postBlock && postBlock !== S.block;
  const wrongUnit = !subjectLayout() && S.unit && postUnit && postUnit !== S.unit;
  if (S.author || S.feedTab === "review" || wrongBlock || wrongUnit) {
    S.author = null; S.feedTab = "forYou";
    if (wrongBlock) S.block = null;
    if (wrongUnit) S.unit = null;
    saveSoon(); syncControls(); renderFeed(true);
  }
  // Ensure the post is in the feed list (deep links to rare/shuffled posts).
  if (!feedList.some(p => p.id === id) && byPost[id]) {
    feedList = [byPost[id], ...feedList.filter(p => p.id !== id)];
    feedCursor = 0;
    const feed = $("#feed");
    if (feed) {
      feed.innerHTML = "";
      clearLoadingRegion(feed, "Feed");
      sentinel = el("div", "sentinel"); feed.appendChild(sentinel);
      if (loadObs) loadObs.observe(sentinel);
    }
  }
  let guard = 0;
  while (!$(`.post[data-id="${id}"]`) && feedCursor < feedList.length && guard++ < 200) loadMore();
  const node = $(`.post[data-id="${id}"]`);
  if (node) { node.scrollIntoView({ behavior: "smooth", block: "center" }); node.classList.remove("flash"); void node.offsetWidth; node.classList.add("flash"); }
}

/* ---------- quiz: adaptive rounds — unmastered rules drill first, mastered ones fade to spot checks ---------- */
let round = null;   // qids still to clear this round; a miss re-queues its qid
let recallQueue = null; // rule ids still in this Recall set; a gap goes to the back once
let recallSetIds = [];  // ids this set started with, for the end-of-set counts
let recallIncludeGot = false;
let served = 0;     // running count of questions shown this round — climbs as you miss
const ROUND_SIZE = 15;  // due rules per round; the rest wait for the next round
function poolRules() { return uniq(quizPool().map(q => q.ruleId)); }
function ruleDueReview(rid) {
  const t = S.quiz.tally[rid];
  if (!t || !ruleMastered(rid)) return false;
  if (globalThis.LDSFsrs) return LDSFsrs.isCardDue(t, Date.now());
  return !!(t.due && t.due <= Date.now());
}
function dueReviewCount() { return poolRules().filter(ruleDueReview).length; }
// least-seen variant of a rule, excluding qids in `avoid`; random tie-break, repeats only when all are avoided
function pickVariant(rid, avoid) {
  const seen = S.quiz.qseen || (S.quiz.qseen = {});
  const ids = (byRuleQuiz[rid] || []).filter(id => !avoid || !avoid.includes(id));
  const source = ids.length ? ids : (byRuleQuiz[rid] || []);
  const questions = source.map(id => byQuiz[id]);
  return pickQuestionId(questions, seen, S.quiz.lastModeByRule?.[rid]);
}
function startRound() {
  const rules = poolRules();
  // weakest rules first, fresh misses bumped, random jitter so rounds vary
  const prio = rid => {
    const t = S.quiz.tally[rid];
    const rule = byRule[rid];
    let s = ruleWeak(rid) + (t && t.last === "wrong" ? 2.4 : 0) + (ruleDueReview(rid) ? 3.2 : 0) + Math.random();
    if (t && t.writeFail) s += 2.2;
    if (rule) s += 0.35 * Math.min(topicWeak(rule.topic), 4);
    // mild exploration: occasionally promote an untried / strong rule into the round
    if (!t && Math.random() < 0.18) s += 1.5;
    else if (t && ruleMastered(rid) && !ruleDueReview(rid) && Math.random() < 0.1) s += 0.8;
    return s;
  };
  const pick = rid => pickVariant(rid);  // freshest (least-seen) variant per rule per round
  // due = unmastered rules + mastered rules whose spaced-repetition review date has arrived
  let due = rules.filter(rid => !ruleMastered(rid) || ruleDueReview(rid));
  const allDone = !due.length;
  if (allDone) due = rules;  // everything mastered and nothing due: maintenance round
  due = due.map(rid => ({ rid, s: prio(rid) })).sort((a, b) => b.s - a.s).slice(0, ROUND_SIZE).map(x => x.rid);
  const spot = allDone ? [] : rules.filter(rid => ruleMastered(rid) && !ruleDueReview(rid) && Math.random() < 0.25).slice(0, 3);
  round = due.concat(spot).map(pick);
  if (persistMode === "guest") {
    const left = guestWarmupRemaining();
    round = left > 0 ? round.slice(0, left) : [];
  }
  served = 0;
}
function masteredCount() { return poolRules().filter(ruleMastered).length; }
function goToQuizForRule(ruleId) {
  revealRuleIfHidden(ruleId);
  const v = byRuleQuiz[ruleId];
  const q = v ? byQuiz[pickVariant(ruleId)] : DB.quiz[0];
  location.hash = "#quiz/" + q.id;
}
// options render in a fresh order each serve so repeats test the rule, not "the answer was C"
function shuffled(a) {
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}
function guestAnsweredCount() {
  return (S && S.quiz && S.quiz.totalAnswered) || 0;
}
function guestWarmupRemaining() {
  if (persistMode !== "guest") return Infinity;
  return Math.max(0, GUEST_WARMUP_CAP - guestAnsweredCount());
}
function guestWarmupExhausted() {
  return persistMode === "guest" && guestWarmupRemaining() <= 0;
}
function clearChainAdvance() {
  if (chainAdvanceTimer) {
    clearTimeout(chainAdvanceTimer);
    chainAdvanceTimer = null;
  }
}
function openAccountMenu() {
  const chip = document.querySelector(".acct-chip");
  if (chip) chip.click();
}
function guestWarmupBanner(opts) {
  if (persistMode !== "guest") return "";
  const thin = !!(opts && opts.thin);
  const used = Math.min(GUEST_WARMUP_CAP, guestAnsweredCount());
  const left = guestWarmupRemaining();
  const collapsed = left > 0; // one slim line until the cap; the full pitch only when it matters
  if (left <= 0) {
    return `<div class="sample-banner sample-banner--locked${thin ? " sample-banner--thin" : ""}" role="status">
    <div class="sample-banner-kicker">Warm-up complete · ${GUEST_WARMUP_CAP}/${GUEST_WARMUP_CAP}</div>
    ${thin || collapsed ? "" : `<p>Your free questions are used up. Save progress with a PIN to keep going with every question, Dense Daily and saved mastery.</p>`}
    <div class="sample-banner-actions">
      <button type="button" class="btn" data-act="open-account">Save progress with a PIN</button>
    </div>
  </div>`;
  }
  if (collapsed || thin) {
    return `<div class="sample-banner sample-banner--thin${collapsed ? " sample-banner--collapsed" : ""}" role="status">
    <div class="sample-banner-kicker">Free sample · ${left} of ${GUEST_WARMUP_CAP} questions left · <button type="button" class="linkish" data-act="open-account">Save progress with a PIN</button></div>
  </div>`;
  }
  return `<div class="sample-banner" role="status">
    <div class="sample-banner-kicker">Free sample · ${left} of ${GUEST_WARMUP_CAP} questions left</div>
    <p>Nothing is saved after you close this tab. Save progress with a PIN to get every question.</p>
    <div class="sample-banner-actions">
      <button type="button" class="btn" data-act="open-account">Save progress with a PIN</button>
    </div>
  </div>`;
}
function densePackChip() {
  if (!densePack || !densePack.chain) return "";
  const rid = densePack.chain[densePack.idx];
  const cite = (byRule[rid] || {}).cite || "rule";
  const size = densePack.size || DENSE_DRILL_SIZE;
  return `<div class="dense-pack-chip">Drill <b>${densePack.idx + 1}</b> / ${densePack.chain.length} · ${esc(cite)} · Q ${Math.min(served, size)}/${size}</div>`;
}
function bindGuestWarmup(surface) {
  const open = surface.querySelector("[data-act=open-account]");
  if (open) open.onclick = () => openAccountMenu();
}
function renderGuestCapGate(surface) {
  if (!surface) return;
  clearChainAdvance();
  densePack = null;
  round = null;
  surface.innerHTML = `${guestWarmupBanner()}<div class="terminus guest-cap-gate">
    <b>Warm-up sample finished.</b>
    You've answered all ${GUEST_WARMUP_CAP} free questions. Create a PIN to save your progress and keep going with every question.
    <div class="pin-row" style="margin-top:14px;max-width:360px;margin-left:auto;margin-right:auto">
      <input id="guestCapPin" type="password" inputmode="numeric" autocomplete="off" placeholder="New PIN (4-8 digits)">
      <button type="button" class="btn" data-guest-cap-pin>Continue with PIN</button>
    </div>
    <p class="pin-hint" id="guestCapPinHint" style="margin-top:8px">Your answers so far move into the new saved account. Forgotten PINs can't be recovered.</p>
    <div style="margin-top:12px">
      <a class="btn ghost" href="#feed">Back to feed</a>
    </div></div>`;
  bindGuestWarmup(surface);
  const go = surface.querySelector("[data-guest-cap-pin]");
  if (go) go.onclick = () => submitPin(surface.querySelector("#guestCapPin"), surface.querySelector("#guestCapPinHint"));
}
function renderQuiz(detailId) {
  const surface = $("#quiz");

  clearChainAdvance();
  if (isWrittenSubject()) return renderWrittenQuiz(surface, detailId);
  if (guestWarmupExhausted()) return renderGuestCapGate(surface);
  if (detailId === "dense") detailId = null;
  if (detailId && detailId !== "done" && byQuiz[detailId]) revealRuleIfHidden(byQuiz[detailId].ruleId);
  if (!round) startRound();
  // Deep-link / Test-me: prepend qid only when not mid Drill-10 pack (pack must keep duplicate reps).
  if (detailId && detailId !== "done" && byQuiz[detailId] && !densePack) {
    round = [detailId, ...round.filter(x => x !== detailId)];
  }
  if (persistMode === "guest" && round && round.length > guestWarmupRemaining()) {
    round = round.slice(0, guestWarmupRemaining());
  }
  if (detailId === "done" || !round.length) return renderQuizDone(surface);
  const q = byQuiz[round[0]];
  served++;
  const acc = S.quiz.totalAnswered ? Math.round(100 * S.quiz.totalCorrect / S.quiz.totalAnswered) : 0;
  const filter = filterLabel();
  const day = dayProgress();
  const title = densePack
    ? `${esc(subjById[store.activeSubject].tag)} drill`
    : `${esc(subjById[store.activeSubject].tag)} Practice`;
  const denseNote = day.dense ? ` · Dense ${day.done}/${day.goal}` : "";
  surface.innerHTML = `
    ${guestWarmupBanner()}
    <div class="quiz-head">
      <h2>${title}</h2>
      <div class="quiz-score">streak <b>${S.quiz.streak}</b> · ${S.quiz.totalCorrect}/${S.quiz.totalAnswered} (${acc}%)${dueReviewCount() ? ` · <b>${dueReviewCount()}</b> due for review` : ""}${denseNote}</div>
    </div>
    ${quizTopicChip()}
    ${densePackChip()}
    <div class="qcard">
      <div class="qcount">Question ${served} · ${masteredCount()} / ${poolRules().length}${filter ? ` · ${esc(filter)}` : ""} rules mastered</div>
      <div class="rule-chip qchip">${esc(byRule[q.ruleId].cite)}</div>
      <div class="stem">${esc(q.stem)}</div>
      <div class="opts">${shuffled(q.options.map((_, i) => i)).map((i, j) =>
        `<button class="opt" data-opt="${i}" aria-keyshortcuts="${j + 1}"><span class="tick">${j + 1}</span><span>${esc(q.options[i])}</span></button>`).join("")}</div>
      <div class="explainSlot"></div>
    </div>`;
  bindGuestWarmup(surface);
  const shownAt = performance.now();
  let locked = false;
  surface.querySelector(".opts").addEventListener("click", e => {
    const b = e.target.closest("[data-opt]"); if (!b || locked) return;
    locked = true;
    const pick = +b.dataset.opt;
    answer(q, pick, performance.now() - shownAt);
    advanceRound(q, pick === q.correct);
    reveal(surface, q, pick);
  });
}
function renderWrittenQuiz(surface, detailId) {
  if (!surface) return;
  clearChainAdvance();
  if (guestWarmupExhausted()) return renderGuestCapGate(surface);
  if (detailId && detailId !== "done" && byQuiz[detailId]) revealRuleIfHidden(byQuiz[detailId].ruleId);
  if (!round) startRound();
  if (detailId && detailId !== "done" && byQuiz[detailId]) round = [detailId, ...round.filter(x => x !== detailId)];
  if (persistMode === "guest" && round && round.length > guestWarmupRemaining()) {
    round = round.slice(0, guestWarmupRemaining());
  }
  if (detailId === "done" || !round.length) return renderQuizDone(surface);
  const q = byQuiz[round[0]];
  served++;
  const filter = filterLabel();
  surface.innerHTML = `
    ${guestWarmupBanner()}
    <div class="quiz-head">
      <h2>${esc(subjById[store.activeSubject].tag)} Practice</h2>
      <div class="quiz-score">${S.quiz.totalAnswered ? `streak <b>${S.quiz.streak}</b> · ${S.quiz.totalCorrect}/${S.quiz.totalAnswered} (${S.quiz.totalAnswered ? Math.round(100 * S.quiz.totalCorrect / S.quiz.totalAnswered) : 0}%)` : "Primary: Grade with AI on Write · optional self-grade pins misses"}</div>
    </div>
    ${quizTopicChip()}
    <div class="qcard">
      <div class="qcount">Prompt ${served} · ${poolRules().length}${filter ? ` · ${esc(filter)}` : ""} rules</div>
      <div class="rule-chip qchip">${esc(byRule[q.ruleId].cite)}</div>
      <div class="written-facts">${esc(q.facts)}</div>
      <div class="stem">${esc(q.prompt)}</div>
      <label class="written-label" for="writtenAnswer">Your IRAAC</label>
      <textarea id="writtenAnswer" class="written-answer" rows="10" placeholder="Issue. Rule. Application. Conclusion."></textarea>
      <button class="btn" data-written-submit type="button">Submit</button>
      <div class="explainSlot"></div>
    </div>`;
  bindGuestWarmup(surface);
  let locked = false;
  surface.querySelector("[data-written-submit]").onclick = () => {
    if (locked) return;
    locked = true;
    // Count the attempt; self-grade below decides right/wrong so the feed can remediate.
    markWrittenAttempt(q);
    const box = el("div", "explain");
    box.innerHTML = `<b>Model answer</b><div class="model-answer">${esc(q.model)}</div>
      <div class="written-grade-prompt">Primary path for Family / MPT essays:</div>
      <div class="written-grade-actions">
        <a class="btn" href="#write/${q.id}">Grade with AI on Write</a>
      </div>
      <div class="written-grade-prompt" style="margin-top:12px;font-weight:500;opacity:.9">Or self-grade here (optional — still pins misses):</div>
      <div class="written-grade-actions" data-self-grade>
        <button class="btn ghost" data-written-grade="pass" type="button">Yes — I had it</button>
        <button class="btn ghost" data-written-grade="fail" type="button">No — pin this rule in my feed</button>
      </div>`;
    const nav = el("div", "qnav");
    nav.innerHTML = `<a class="btn ghost" href="#feed/post-${q.linkedPostId}">Study this rule</a>
      <button class="btn ghost" data-next type="button">${round.length ? "Next prompt" : "Finish"}</button>`;
    const nextBtn = nav.querySelector("[data-next]");
    nextBtn.onclick = () => { location.hash = round.length ? "#quiz/" + round[0] : "#quiz/done"; };
    const finishGrade = (pass) => {
      answerWritten(q, pass);
      advanceRound(q, pass);
      const selfSlot = box.querySelector("[data-self-grade]");
      if (selfSlot) selfSlot.innerHTML = pass
        ? `<div class="written-grade-result written-grade-result--pass">Logged as correct — feed weakness eases for this rule.</div>`
        : `<div class="written-grade-result written-grade-result--fail">Logged as a miss — this rule is pinned toward the top of For You / Review.</div>`;
      nextBtn.hidden = false;
      const sc = surface.querySelector(".quiz-score");
      if (sc) {
        const acc = S.quiz.totalAnswered ? Math.round(100 * S.quiz.totalCorrect / S.quiz.totalAnswered) : 0;
        sc.innerHTML = `streak <b>${S.quiz.streak}</b> · ${S.quiz.totalCorrect}/${S.quiz.totalAnswered} (${acc}%)`;
      }
    };
    box.querySelector('[data-written-grade="pass"]').onclick = () => finishGrade(true);
    box.querySelector('[data-written-grade="fail"]').onclick = () => finishGrade(false);
    surface.querySelector(".explainSlot").append(box, nav);
  };
}
function markWrittenAttempt(q) {
  (S.quiz.qseen || (S.quiz.qseen = {}))[q.id] = (S.quiz.qseen[q.id] || 0) + 1;
  saveSoon();
}
function answerWritten(q, pass) {
  const t = S.quiz.tally[q.ruleId] || (S.quiz.tally[q.ruleId] = { right: 0, wrong: 0, streak: 0, last: null });
  S.quiz.totalAnswered++;
  bumpDayAnswered();
  if (pass) {
    t.right++; t.streak++; t.last = "correct"; t.writeFail = false;
    S.quiz.totalCorrect++; S.quiz.streak++; S.quiz.bestStreak = Math.max(S.quiz.bestStreak, S.quiz.streak);
    if (globalThis.LDSFsrs && (t.streak >= MASTER_STREAK || t.fsrs)) LDSFsrs.applyReview(t, true, 20000, Date.now());
  } else {
    t.wrong++; t.streak = 0; t.last = "wrong"; t.writeFail = true; S.quiz.streak = 0;
    if (globalThis.LDSFsrs) LDSFsrs.applyReview(t, false, 0, Date.now());
    else { t.box = 0; t.due = null; }
  }
  saveSoon();
}
/* Family + MPT Write: generate + grade via Workers AI (hosted) or local Ollama.
   Pre-written bank models remain the default grade reference. Incomplete grades skip progress. */
const WRITE_FEEDBACK_URL = "/api/write-feedback";
const WRITE_GENERATE_URL = "/api/generate";
const WRITE_LOCAL_BASE = "http://127.0.0.1:23171";
const WRITE_ENGINE_KEY = "lds_write_engine";

function getWriteEngine() {
  try {
    const v = localStorage.getItem(WRITE_ENGINE_KEY);
    if (v === "local") return "local";
  } catch { /* private mode */ }
  return "hosted";
}
function setWriteEngine(mode) {
  try { localStorage.setItem(WRITE_ENGINE_KEY, mode === "local" ? "local" : "hosted"); } catch { /* ignore */ }
}
function writeGenerateUrl(engine) {
  return engine === "local" ? WRITE_LOCAL_BASE + "/api/generate" : WRITE_GENERATE_URL;
}
function writeGradeUrl(engine) {
  return engine === "local" ? WRITE_LOCAL_BASE + "/api/write-feedback" : WRITE_FEEDBACK_URL;
}
function formatGeneratedProse(data) {
  if (data && data.prose) return String(data.prose);
  if (!data || typeof data !== "object") return "";
  return [
    data.issue ? "Issue: " + data.issue : "",
    data.rule_statement ? "Rule: " + data.rule_statement : "",
    data.rule_exploration ? "Exploration: " + data.rule_exploration : "",
    data.application ? "Application: " + data.application : "",
    data.conclusion ? "Conclusion: " + data.conclusion : "",
  ].filter(Boolean).join("\n\n");
}
function scrollWriteFeedback(el) {
  if (!el || typeof el.scrollIntoView !== "function") return;
  try { el.scrollIntoView({ block: "nearest", behavior: "smooth" }); } catch { /* jsdom / old engines */ }
}
const WRITE_PASSING = new Set(["A", "A-", "B+", "B", "B-"]);
function listBlock(items, title, tone) {
  const rows = (items || []).map(s => String(s || "").trim()).filter(Boolean);
  if (!rows.length) return "";
  const cls = tone === "good" ? "write-list write-list--good" : tone === "fix" ? "write-list write-list--fix" : "write-list";
  return `<div class="grade-sec grade-sec--block"><div class="grade-sec__label">${esc(title)}</div><ul class="${cls}">${rows.map(s => `<li>${esc(s)}</li>`).join("")}</ul></div>`;
}
function sectionScoreClass(score) {
  const s = String(score || "").toLowerCase();
  if (s.includes("excellent")) return "sec-score--excellent";
  if (s.includes("good")) return "sec-score--good";
  if (s.includes("missing")) return "sec-score--missing";
  if (s.includes("needs")) return "sec-score--needs";
  return "sec-score--needs";
}
function letterClass(letter) {
  const L = String(letter || "").toUpperCase();
  if (WRITE_PASSING.has(L) && (L.startsWith("A") || L.startsWith("B+"))) return "grade-letter--high";
  if (WRITE_PASSING.has(L)) return "grade-letter--pass";
  if (L) return "grade-letter--low";
  return "grade-letter--none";
}
const WRITE_LETTERS = new Set(["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D", "F"]);
const WRITE_SCORES = new Set(["Excellent", "Good", "Needs Work", "Missing"]);
function writeSectionKeys(mpt) {
  return mpt ? ["task", "library", "application", "conclusion"] : ["issue", "rule", "application", "conclusion"];
}
function isStringArray(value) {
  if (value == null) return true;
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}
function firstPresent(...values) {
  for (const value of values) {
    if (value != null) return value;
  }
  return undefined;
}
function isCompleteWriteFeedback(data, mpt) {
  if (!data || typeof data !== "object" || data.error) return false;
  if (data.summary != null && typeof data.summary !== "string") return false;
  if (data.overall_feedback != null && typeof data.overall_feedback !== "string") return false;
  if (data.letter != null && typeof data.letter !== "string") return false;
  if (data.overall_grade != null && typeof data.overall_grade !== "string") return false;
  if (!isStringArray(data.strengths) || !isStringArray(data.improvements)) return false;
  const summary = firstPresent(data.summary, data.overall_feedback);
  if (typeof summary !== "string" || !summary.trim()) return false;
  const letter = firstPresent(data.letter, data.overall_grade);
  if (typeof letter !== "string" || !WRITE_LETTERS.has(letter.trim())) return false;
  const sections = data.sections;
  if (!sections || typeof sections !== "object") return false;
  for (const key of writeSectionKeys(mpt)) {
    const sec = sections[key];
    if (!sec || typeof sec !== "object") return false;
    const score = firstPresent(sec.score, sec.grade);
    const comment = firstPresent(sec.comment, sec.gaps, sec.feedback, sec.strengths);
    if (typeof score !== "string" || !WRITE_SCORES.has(score.trim())) return false;
    if (typeof comment !== "string" || !comment.trim()) return false;
  }
  return true;
}
function renderGradePayload(data, mpt) {
  if (!data || typeof data !== "object") return `<div class="write-feedback"><div class="explain">No feedback returned.</div></div>`;
  // New Workers AI shape: summary / strengths[] / improvements[] / sections / letter
  if (data.summary != null || Array.isArray(data.strengths) || Array.isArray(data.improvements) || data.sections) {
    const letter = data.letter || data.overall_grade || "";
    const sectionKeys = ["issue", "rule", "application", "conclusion", "task", "library"];
    const sections = data.sections && typeof data.sections === "object"
      ? sectionKeys
          .filter(k => data.sections[k] && typeof data.sections[k] === "object")
          .map(k => {
            const sec = data.sections[k];
            const comment = sec.comment || [sec.strengths, sec.gaps].filter(Boolean).join(" — ");
            return `<div class="irac-row">
              <div class="irac-row__head"><span class="irac-row__name">${esc(k)}</span>
              <span class="sec-score ${sectionScoreClass(sec.score)}">${esc(sec.score || "")}</span></div>
              ${comment ? `<p class="irac-row__comment">${esc(comment)}</p>` : ""}
            </div>`;
          }).join("")
      : "";
    const tip = (data.improvements && data.improvements[0]) || data.key_insight || "";
    // MPT uses task/library schema → "Task sections"; Family keeps IRAC.
    const secs = data.sections && typeof data.sections === "object" ? data.sections : null;
    const mptLabel = mpt === true || (mpt == null && secs && (secs.task || secs.library) && !(secs.issue || secs.rule));
    const sectionLabel = mptLabel ? "Task sections" : "IRAC sections";
    return `<div class="write-feedback">
      <div class="grade-hero">
        <div class="grade-letter ${letterClass(letter)}">${esc(letter || "—")}</div>
        <div class="grade-hero__body">
          <div class="grade-hero__kicker">${esc(data.backend === "local" || data._local ? "Local engine feedback" : "Workers AI feedback")}</div>
          <p class="grade-hero__summary">${esc(data.summary || data.overall_feedback || "")}</p>
        </div>
      </div>
      ${listBlock(data.strengths, "Strengths", "good")}
      ${listBlock(data.improvements, "Improvements", "fix")}
      ${tip && !(data.improvements && data.improvements.length) ? `<div class="trap">${esc(tip)}</div>` : ""}
      ${sections ? `<div class="grade-sec grade-sec--block"><div class="grade-sec__label">${esc(sectionLabel)}</div><div class="irac-grid">${sections}</div></div>` : ""}
    </div>`;
  }
  // Legacy local-engine shape (MPT / local engine)
  const sections = ["issue", "rule", "application", "conclusion"]
    .filter(k => data[k] && typeof data[k] === "object")
    .map(k => `<div class="irac-row"><div class="irac-row__head"><span class="irac-row__name">${esc(k)}</span>
      <span class="sec-score ${sectionScoreClass(data[k].score)}">${esc(data[k].score || "")}</span></div>
      <p class="irac-row__comment">${esc(data[k].strengths || "")} ${esc(data[k].gaps || "")}</p></div>`)
    .join("");
  return `<div class="write-feedback">
    <div class="grade-hero">
      <div class="grade-letter ${letterClass(data.overall_grade)}">${esc(data.overall_grade || "—")}</div>
      <div class="grade-hero__body">
        <div class="grade-hero__kicker">Coach feedback</div>
        <p class="grade-hero__summary">${esc(data.overall_feedback || "")}</p>
      </div>
    </div>
    <div class="trap">${esc(data.key_insight || "")}</div>
    ${sections ? `<div class="irac-grid">${sections}</div>` : ""}
  </div>`;
}
function recordWriteOutcome(q, data) {
  if (!q || !q.ruleId) return;
  if (!isCompleteWriteFeedback(data, q.kind === "mpt")) return;
  const letter = String((data && (data.letter || data.overall_grade)) || "").trim();
  const t = S.quiz.tally[q.ruleId] || (S.quiz.tally[q.ruleId] = { right: 0, wrong: 0, streak: 0, last: null });
  S.quiz.totalAnswered++;
  (S.quiz.qseen || (S.quiz.qseen = {}))[q.id] = (S.quiz.qseen[q.id] || 0) + 1;
  if (WRITE_PASSING.has(letter)) {
    t.right++; t.streak++; t.last = "correct"; t.writeFail = false;
    S.quiz.totalCorrect++; S.quiz.streak++; S.quiz.bestStreak = Math.max(S.quiz.bestStreak, S.quiz.streak);
    if (globalThis.LDSFsrs && t.streak >= MASTER_STREAK) LDSFsrs.applyReview(t, true, 20000, Date.now());
  } else {
    t.wrong++; t.streak = 0; t.last = "wrong"; t.writeFail = true; S.quiz.streak = 0;
    if (globalThis.LDSFsrs) LDSFsrs.applyReview(t, false, 0, Date.now());
    else { t.box = 0; t.due = null; }
  }
  saveSoon();
}
function writePromptList() {
  return (DB.quiz || []).filter(q => q && q.id);
}
function writePromptsByRule(prompts) {
  const map = new Map();
  for (const p of prompts) {
    const rid = p.ruleId || "_";
    if (!map.has(rid)) map.set(rid, []);
    map.get(rid).push(p);
  }
  return map;
}
/** Next unused prompt in a topic bank; if all seen, prefer write-miss / least-seen. */
function pickWritePromptInTopic(topicPrompts) {
  const list = topicPrompts || [];
  if (!list.length) return null;
  const seen = S.quiz.qseen || {};
  const unused = list.filter(p => !seen[p.id]);
  const pool = unused.length ? unused : list.slice();
  pool.sort((a, b) => {
    const ta = S.quiz.tally[a.ruleId] || {};
    const tb = S.quiz.tally[b.ruleId] || {};
    const wa = (tb.writeFail ? 1 : 0) - (ta.writeFail ? 1 : 0);
    if (wa) return wa;
    const weak = ruleWeak(b.ruleId) - ruleWeak(a.ruleId);
    if (weak) return weak;
    return (seen[a.id] || 0) - (seen[b.id] || 0);
  });
  return pool[0];
}
function writeTopicOrder(byRuleId) {
  return [...byRuleId.keys()].sort((a, b) => {
    const ta = S.quiz.tally[a] || {};
    const tb = S.quiz.tally[b] || {};
    const wa = (tb.writeFail ? 1 : 0) - (ta.writeFail ? 1 : 0);
    if (wa) return wa;
    const weak = ruleWeak(b) - ruleWeak(a);
    if (weak) return weak;
    const unusedA = (byRuleId.get(a) || []).filter(p => !(S.quiz.qseen || {})[p.id]).length;
    const unusedB = (byRuleId.get(b) || []).filter(p => !(S.quiz.qseen || {})[p.id]).length;
    return unusedB - unusedA;
  });
}
function renderWrite(detailId) {
  const surface = $("#write");
  if (!surface) return;
  if (!isWrittenSubject()) {
    surface.innerHTML = `<div class="terminus"><b>Write is for essay subjects</b>Family Law and MPT use AI-graded essays here. Multiple-choice subjects stay on Quiz.<div class="terminus-actions write-subject-chips"><button type="button" class="chip-btn" data-switch-subject="family">Family Law</button><button type="button" class="chip-btn" data-switch-subject="mpt">MPT</button><a class="btn ghost" href="#quiz">Back to Quiz</a></div></div>`;
    surface.querySelectorAll("[data-switch-subject]").forEach(btn => {
      btn.onclick = () => {
        const sid = btn.getAttribute("data-switch-subject");
        if (sid && subjById[sid]) switchSubject(sid, "write");
      };
    });
    return;
  }
  const prompts = writePromptList();
  if (detailId && byQuiz[detailId]) revealRuleIfHidden(byQuiz[detailId].ruleId);
  let idx = -1;
  if (detailId && byQuiz[detailId]) idx = prompts.findIndex(q => q.id === detailId);
  if (idx < 0) {
    // No deep-link: open next unused in the weakest topic (else first prompt).
    const byRuleId0 = writePromptsByRule(prompts);
    const order0 = writeTopicOrder(byRuleId0);
    const pick0 = order0.length
      ? pickWritePromptInTopic(byRuleId0.get(order0[0]) || [])
      : null;
    idx = pick0 ? prompts.findIndex(q => q.id === pick0.id) : 0;
  }
  if (idx < 0) idx = 0;
  const q = prompts[idx] || (detailId && byQuiz[detailId]) || DB.quiz[0];
  if (!q) {
    surface.innerHTML = `<div class="terminus"><b>No written prompt</b>This subject has no essay bank yet.</div>`;
    return;
  }
  const mpt = q.kind === "mpt";
  const subjectMeta = subjById[store.activeSubject] || {};
  const writeArea = mpt ? "MPT" : (subjectMeta.name || "Family Law");
  const rule = byRule[q.ruleId] || {};
  const library = mpt && q.library ? `<details class="write-details"><summary>Closed-universe library</summary><pre class="write-library">${esc(q.library)}</pre></details>` : "";
  const byRuleId = writePromptsByRule(prompts);
  const ruleOrder = writeTopicOrder(byRuleId);
  const topicPrompts = byRuleId.get(q.ruleId) || [q];
  const topicIdx = Math.max(0, topicPrompts.findIndex(p => p.id === q.id));
  const topicCite = rule.cite || q.ruleId || "Topic";
  const topicPicker = ruleOrder.length > 1
    ? `<div class="write-picker write-picker--topics" role="list" aria-label="Topics">${ruleOrder.map(rid => {
        const cite = (byRule[rid] || {}).cite || rid;
        const bank = byRuleId.get(rid) || [];
        const n = bank.length;
        const unused = bank.filter(p => !(S.quiz.qseen || {})[p.id]).length;
        const active = rid === q.ruleId ? " active" : "";
        const pickId = (pickWritePromptInTopic(bank) || bank[0] || {}).id || "";
        const nLabel = unused && unused < n ? `${unused}/${n}` : String(n);
        return `<button type="button" class="write-pick${active}" data-write-topic="${esc(pickId)}" role="listitem">${esc(cite)} <span class="write-pick__n">${nLabel}</span></button>`;
      }).join("")}</div>`
    : "";
  const withinTopic = topicPrompts.length > 1
    ? `<div class="write-topic-nav">
        <button type="button" class="btn ghost" data-write-prev ${topicIdx <= 0 ? "disabled" : ""}>Prev</button>
        <label class="write-topic-jump">Prompt
          <select data-write-jump>${topicPrompts.map((p, i) =>
            `<option value="${esc(p.id)}"${p.id === q.id ? " selected" : ""}>${i + 1}. ${(p.prompt || p.id).slice(0, 72)}${(p.prompt || "").length > 72 ? "…" : ""}</option>`
          ).join("")}</select>
        </label>
        <button type="button" class="btn ghost" data-write-next ${topicIdx >= topicPrompts.length - 1 ? "disabled" : ""}>Next</button>
      </div>`
    : "";
  const allPrompts = prompts.length > 1
    ? `<details class="write-all-prompts"><summary>All prompts <span class="write-pick__n">${prompts.length}</span></summary>
        <div class="write-picker write-picker--all" role="list" aria-label="All prompts">${prompts.map((p, i) => {
          const cite = (byRule[p.ruleId] || {}).cite || p.ruleId || "";
          const active = p.id === q.id ? " active" : "";
          const seen = (S.quiz.qseen || {})[p.id] ? " write-pick--seen" : "";
          return `<button type="button" class="write-pick${active}${seen}" data-write-all="${esc(p.id)}" role="listitem">${i + 1}. ${esc(cite)}</button>`;
        }).join("")}</div>
      </details>`
    : "";
  surface.innerHTML = `
    <div class="quiz-head write-head">
      <h2>Write</h2>
      <div class="quiz-score">${esc(subjectMeta.name || "")} · ${esc(topicCite)} · ${topicIdx + 1}/${topicPrompts.length}${ruleOrder.length > 1 ? ` · ${ruleOrder.length} topics` : ""}</div>
    </div>
    ${topicPicker}
    ${withinTopic}
    ${allPrompts}
    <div class="qcard write-card">
      <div class="qcount">${mpt ? "MPT task" : "MEE-style prompt"}</div>
      <div class="rule-chip qchip">${esc(rule.cite || "")}</div>
      ${library}
      <div class="written-label">Facts</div>
      <div class="written-facts">${esc(q.facts)}</div>
      <div class="written-label">Call of the question</div>
      <div class="stem write-stem">${esc(q.prompt)}</div>
      <div class="write-setup">Generate a practice model answer (optional), write yours, then Grade. Bank model answers stay hidden unless you Show them. Hosted mode uses Cloudflare Workers AI; Local mode needs <code>python launch.py</code> on this machine (never silent cloud fallback).</div>
      <div class="write-engine" role="group" aria-label="Write engine">
        <button type="button" class="chip-btn${getWriteEngine() === "hosted" ? " active" : ""}" data-write-engine="hosted">Hosted</button>
        <button type="button" class="chip-btn${getWriteEngine() === "local" ? " active" : ""}" data-write-engine="local">Local (Ollama)</button>
      </div>
      <p class="write-heritage">IRAC practice lives here.</p>
      <label class="written-label" for="writeAnswer">Your answer</label>
      <textarea id="writeAnswer" class="written-answer" rows="12" placeholder="${mpt ? "Memo to the partner." : "Issue. Rule. Application. Conclusion."}"></textarea>
      <div class="write-actions">
        <button class="btn ghost" data-write-generate type="button">Generate practice model</button>
        <button class="btn" data-write-grade type="button">Grade with AI</button>
        <button class="btn ghost" data-write-reveal type="button">Show bank model answer</button>
      </div>
      <div class="explainSlot"></div>
      <details class="write-details write-model" data-write-generated hidden>
        <summary>Generated practice model</summary>
        <div class="model-answer" data-write-generated-body></div>
      </details>
      <details class="write-details write-model" data-write-model hidden>
        <summary>Pre-written bank model answer</summary>
        <div class="model-answer">${esc(q.model || "")}</div>
      </details>
    </div>`;
  const gradeBtn = surface.querySelector("[data-write-grade]");
  const generateBtn = surface.querySelector("[data-write-generate]");
  const revealBtn = surface.querySelector("[data-write-reveal]");
  const modelBox = surface.querySelector("[data-write-model]");
  const generatedBox = surface.querySelector("[data-write-generated]");
  const generatedBody = surface.querySelector("[data-write-generated-body]");
  let practiceModel = "";
  surface.querySelectorAll("[data-write-topic]").forEach(btn => {
    btn.onclick = () => { location.hash = "#write/" + btn.dataset.writeTopic; };
  });
  surface.querySelectorAll("[data-write-all]").forEach(btn => {
    btn.onclick = () => { location.hash = "#write/" + btn.dataset.writeAll; };
  });
  const jump = surface.querySelector("[data-write-jump]");
  if (jump) jump.onchange = () => { if (jump.value) location.hash = "#write/" + jump.value; };
  const prevBtn = surface.querySelector("[data-write-prev]");
  const nextBtn = surface.querySelector("[data-write-next]");
  if (prevBtn) prevBtn.onclick = () => {
    if (topicIdx > 0) location.hash = "#write/" + topicPrompts[topicIdx - 1].id;
  };
  if (nextBtn) nextBtn.onclick = () => {
    if (topicIdx < topicPrompts.length - 1) location.hash = "#write/" + topicPrompts[topicIdx + 1].id;
  };
  surface.querySelectorAll("[data-write-engine]").forEach(btn => {
    btn.onclick = () => {
      setWriteEngine(btn.getAttribute("data-write-engine"));
      renderWrite(q.id);
    };
  });
  if (revealBtn && modelBox) {
    revealBtn.onclick = () => {
      const open = !modelBox.hasAttribute("hidden");
      if (open) {
        modelBox.setAttribute("hidden", "");
        modelBox.open = false;
        revealBtn.textContent = "Show bank model answer";
      } else {
        modelBox.removeAttribute("hidden");
        modelBox.open = true;
        revealBtn.textContent = "Hide bank model answer";
      }
    };
  }
  if (generateBtn) {
    generateBtn.onclick = () => {
      if (mpt) {
        const slot = surface.querySelector(".explainSlot");
        slot.innerHTML = `<div class="write-feedback"><div class="explain">Generate is for IRAC essays. MPT stays closed-universe against the bank model.</div></div>`;
        scrollWriteFeedback(slot);
        return;
      }
      const engine = getWriteEngine();
      const slot = surface.querySelector(".explainSlot");
      slot.innerHTML = `<div class="write-feedback"><div class="explain write-grading">Generating…</div></div>`;
      scrollWriteFeedback(slot);
      generateBtn.disabled = true;
      fetch(writeGenerateUrl(engine), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          facts: q.facts || "",
          prompt: q.prompt || "",
          area: writeArea,
          format: "IRREAC",
          format_mode: "IRREAC",
        }),
      })
        .then(async r => {
          const data = await r.json().catch(() => ({}));
          if (!r.ok) throw new Error(data.error || "Generate failed");
          return data;
        })
        .then(data => {
          practiceModel = formatGeneratedProse(data);
          if (generatedBody) generatedBody.textContent = practiceModel;
          if (generatedBox) {
            generatedBox.removeAttribute("hidden");
            generatedBox.open = true;
          }
          slot.innerHTML = `<div class="write-feedback"><div class="explain">Practice model ready. Write your answer, then Grade (still uses the bank model unless you paste the practice model into grading — bank remains the progress reference).</div></div>`;
          scrollWriteFeedback(slot);
        })
        .catch(err => {
          const hint = engine === "local"
            ? " Is the local engine running at http://127.0.0.1:23171? Local mode never falls back to Workers AI."
            : " Is /api/generate deployed?";
          slot.innerHTML = `<div class="write-feedback"><div class="explain">${esc((err && err.message) || "Generate failed.")}${esc(hint)}</div></div>`;
          scrollWriteFeedback(slot);
        })
        .finally(() => { generateBtn.disabled = false; });
    };
  }
  gradeBtn.onclick = () => {
    const essay = (surface.querySelector("textarea").value || "").trim();
    const slot = surface.querySelector(".explainSlot");
    if (!essay) { slot.innerHTML = `<div class="write-feedback"><div class="explain">Write an answer before grading.</div></div>`; scrollWriteFeedback(slot); return; }
    slot.innerHTML = `<div class="write-feedback"><div class="explain write-grading">Grading…</div></div>`;
    scrollWriteFeedback(slot);
    gradeBtn.disabled = true;
    const engine = getWriteEngine();
    const body = {
      prompt: q.prompt || "",
      facts: q.facts || "",
      model: q.model || "",
      answer: essay,
      student_answer: essay,
      area: writeArea,
      kind: mpt ? "mpt" : "essay",
    };
    if (mpt && q.library) body.library = q.library;
    fetch(writeGradeUrl(engine), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(async r => {
        const data = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(data.error || "Grade request failed");
        if (!isCompleteWriteFeedback(data, mpt)) {
          throw new Error(data.error || "Incomplete feedback. Try again.");
        }
        if (engine === "local") data._local = true;
        return data;
      })
      .then(data => {
        recordWriteOutcome(q, data);
        slot.innerHTML = renderGradePayload(data, mpt);
        scrollWriteFeedback(slot);
      })
      .catch(err => {
        const hint = engine === "local"
          ? " Local mode never falls back to Workers AI. Start `python launch.py` in the engine."
          : " Is /api/write-feedback deployed (wrangler pages dev / deploy)?";
        slot.innerHTML = `<div class="write-feedback"><div class="explain">${esc((err && err.message) || "Grade request failed.")}${esc(hint)}</div></div>`;
        scrollWriteFeedback(slot);
      })
      .finally(() => { gradeBtn.disabled = false; });
  };
}

function answer(q, pick, elapsedMs) {
  const t = S.quiz.tally[q.ruleId] || (S.quiz.tally[q.ruleId] = { right: 0, wrong: 0, streak: 0, last: null });
  const correct = pick === q.correct;
  S.quiz.totalAnswered++;
  if (correct) {
    t.right++; t.streak++; t.last = "correct";
    S.quiz.totalCorrect++; S.quiz.streak++; S.quiz.bestStreak = Math.max(S.quiz.bestStreak, S.quiz.streak);
  } else {
    t.wrong++; t.streak = 0; t.last = "wrong"; S.quiz.streak = 0;
  }
  // FSRS schedule (or legacy ladder fallback). Wrong→Again; hesitant/fast correct→Hard/Easy.
  // Mastery still needs streak >= MASTER_STREAK; due dates come from FSRS once mastered.
  bumpDayAnswered();
  // Always schedule through FSRS when available so due→feed routing stays warm before mastery.
  if (globalThis.LDSFsrs) {
    LDSFsrs.applyReview(t, correct, elapsedMs, Date.now());
  } else if (correct && t.streak >= MASTER_STREAK) {
    const SR_STEPS = [1, 3, 7, 14].map(days => days * 864e5);
    t.box = Math.min((t.box || 0) + 1, SR_STEPS.length);
    t.due = Date.now() + SR_STEPS[t.box - 1];
  } else if (!correct) {
    t.box = 0; t.due = null;
  }
  S.quiz.answered[q.id] = pick; // kept for back-compat; no longer used for locking
  (S.quiz.qseen || (S.quiz.qseen = {}))[q.id] = (S.quiz.qseen[q.id] || 0) + 1; // least-seen variant drilling
  (S.quiz.lastModeByRule || (S.quiz.lastModeByRule = {}))[q.ruleId] = q.mode;
  saveSoon();
}
function advanceRound(q, correct) {
  round = round.filter(x => x !== q.id);              // clear the current question
  if (!correct) {                                     // miss: drill the concept, re-ask the rule soon
    const same = round.filter(id => byQuiz[id].topic === q.topic);
    const rest = round.filter(id => byQuiz[id].topic !== q.topic);
    round = same.concat(rest);
    // prefer the least-seen other variant so you relearn the rule, not the fact pattern
    const sib = pickVariant(q.ruleId, round.concat(q.id));
    round.splice(Math.min(2, round.length), 0, sib);
  }
  if (persistMode === "guest") {
    const left = guestWarmupRemaining();
    if (left <= 0) round = [];
    else if (round.length > left) round = round.slice(0, left);
  }
}
function reveal(surface, q, pick) {
  $$(".opt", surface).forEach(b => {
    const i = +b.dataset.opt;
    b.disabled = true;
    if (i === q.correct) { b.classList.add("correct"); b.querySelector(".tick").innerHTML = I.check; }
    if (i === pick && pick !== q.correct) { b.classList.add("wrong"); b.querySelector(".tick").innerHTML = I.x; }
  });
  const box = el("div", "explain");
  let wrongBlock = "";
  if (Array.isArray(q.wrongExplanations)) {
    const items = q.options.map((opt, i) => {
      if (i === q.correct) return "";
      const why = q.wrongExplanations[i];
      if (!why) return "";
      return `<li><span class="wrong-opt">${esc(opt)}</span> — ${esc(why)}</li>`;
    }).filter(Boolean).join("");
    if (items) wrongBlock = `<div class="wrong-expl"><div class="wrong-expl-title">Why the other choices fail</div><ul>${items}</ul></div>`;
  } else if (q.distractorNote) {
    wrongBlock = `<div class="trap">${esc(q.distractorNote)}</div>`;
  }
  const missCta = pick !== q.correct
    ? `<div class="dense-cta"><button type="button" class="btn" data-dense="${q.ruleId}">Drill 10 on this rule</button></div>`
    : "";
  box.innerHTML = `${pick === q.correct ? "<b>Correct.</b> " : "<b>Not quite.</b> "}${esc(q.explanation)}${wrongBlock}${q.distractorNote && Array.isArray(q.wrongExplanations) ? `<div class="trap">⚠ ${esc(q.distractorNote)}</div>` : ""}${missCta}`;
  const nav = el("div", "qnav");
  nav.innerHTML = `<a class="btn ghost" href="#feed/post-${q.linkedPostId}">Study this rule ↗</a>
    <button class="btn" data-next>${round.length ? "Next question →" : "Finish →"}</button>`;
  nav.querySelector("[data-next]").onclick = () => { location.hash = round.length ? "#quiz/" + round[0] : "#quiz/done"; };
  const denseBtn = box.querySelector("[data-dense]");
  if (denseBtn) denseBtn.onclick = () => startDenseDrill(denseBtn.dataset.dense, 10);
  surface.querySelector(".explainSlot").append(box, nav);
  const sc = surface.querySelector(".quiz-score");
  if (sc) { const acc = S.quiz.totalAnswered ? Math.round(100 * S.quiz.totalCorrect / S.quiz.totalAnswered) : 0; sc.innerHTML = `streak <b>${S.quiz.streak}</b> · ${S.quiz.totalCorrect}/${S.quiz.totalAnswered} (${acc}%)`; }
}
function renderQuizDone(surface) {
  clearChainAdvance();
  if (guestWarmupExhausted()) return renderGuestCapGate(surface);
  const acc = S.quiz.totalAnswered ? Math.round(100 * S.quiz.totalCorrect / S.quiz.totalAnswered) : 0;
  const pool = poolRules().length, m = masteredCount(), allDone = m >= pool;
  const day = dayProgress();
  const hasNext = !!(densePack && densePack.chain && densePack.idx + 1 < densePack.chain.length);
  const nextRid = hasNext ? densePack.chain[densePack.idx + 1] : null;
  const nextCite = nextRid && byRule[nextRid] ? byRule[nextRid].cite : "";
  const packDone = densePack && !hasNext;
  let chainBlock = "";
  if (hasNext) {
    chainBlock = `<div class="dense-chain-next" data-auto-chain="1">
      <b>Drill done.</b> Next: <b>${esc(nextCite)}</b> (${densePack.idx + 2}/${densePack.chain.length}).
      <div class="dense-chain-auto">Advancing automatically…</div>
      <div style="margin-top:10px">
        <button type="button" class="btn ghost" data-chain-stop>Stop chain</button>
      </div>
    </div>`;
  } else if (packDone) {
    chainBlock = `<div class="dense-chain-next"><b>Drill set complete.</b> ${densePack.chain.length} drills done. Today ${day.done}/${day.goal}${day.dense ? ` · weak ${day.weakCleared}/${day.weakGoal}` : ""}.</div>`;
    densePack = null;
  }
  const guestActions = persistMode === "guest"
    ? `<a class="btn" href="#quiz" data-restart>Keep going (${guestWarmupRemaining()} left) →</a>
      <button type="button" class="btn ghost" data-act="open-account" style="margin-left:8px">Save progress with a PIN</button>
      <a class="btn ghost" href="#feed" style="margin-left:8px">Back to feed</a>`
    : `<a class="btn" href="#progress">See progress</a>
      <button type="button" class="btn ghost" data-dense-pack style="margin-left:8px">Drill weak rules</button>
      <a class="btn ghost" href="#quiz" data-restart style="margin-left:8px">${allDone ? "Review again" : "Keep drilling →"}</a>`;
  surface.innerHTML = `${guestWarmupBanner()}${quizTopicChip()}<div class="terminus"><b>${allDone ? "Every rule mastered." : "Round done."}</b>
    ${allDone
      ? `All ${pool}${filterLabel() ? ` ${esc(filterLabel())}` : ""} rules mastered.`
      : `${m} / ${pool}${filterLabel() ? ` ${esc(filterLabel())}` : ""} rules mastered so far. The rest come back until you get each one right ${MASTER_STREAK} times in a row.`}
    ${served} question${served === 1 ? "" : "s"} this round. Overall ${S.quiz.totalCorrect}/${S.quiz.totalAnswered} (${acc}%) · best streak ${S.quiz.bestStreak}.
    ${day.dense ? `<div class="dense-day-line">Dense Daily ${day.done}/${day.goal} · weak cleared ${day.weakCleared}/${day.weakGoal}</div>` : ""}
    ${chainBlock}
    <div style="margin-top:14px">
      ${guestActions}
    </div></div>`;
  bindGuestWarmup(surface);
  const restart = surface.querySelector("[data-restart]");
  if (restart) restart.onclick = e => { e.preventDefault(); clearChainAdvance(); densePack = null; startRound(); renderQuiz(); };
  const stop = surface.querySelector("[data-chain-stop]");
  if (stop) stop.onclick = () => { clearChainAdvance(); densePack = null; renderQuizDone(surface); };
  const packBtn = surface.querySelector("[data-dense-pack]");
  if (packBtn) packBtn.onclick = () => startDenseDailyPack();
  if (hasNext) {
    chainAdvanceTimer = setTimeout(() => {
      chainAdvanceTimer = null;
      if (guestWarmupExhausted()) {
        densePack = null;
        renderGuestCapGate(surface);
        return;
      }
      if (!continueDenseChain()) {
        densePack = null;
        startRound();
        renderQuiz();
      }
    }, CHAIN_AUTO_MS);
  }
}

/* ---------- recall: one rule at a time, closed book, self-marked ---------- */
const RECALL_SKIP_HEADING = /^(exam trap|cold-call)\b/i;
const RECALL_BRIEF_HEADING = /^(hold|apply|watch)$/i;
const RECALL_HOW_HEADING = /^how it works\b/i;
const RECALL_MIN_HOW_WORDS = 8;
function recallWordCount(s) { return String(s || "").trim().split(/\s+/).filter(Boolean).length; }
function recallHeadingTail(heading) {
  const s = String(heading || "").trim();
  const cut = s.lastIndexOf("·");
  return (cut >= 0 ? s.slice(cut + 1) : s).trim();
}
function recallLines(items) {
  return (items || []).filter(c => {
    if (!c || !String(c.body || "").trim()) return false;
    const tail = recallHeadingTail(c.heading);
    if (RECALL_SKIP_HEADING.test(tail) || RECALL_BRIEF_HEADING.test(tail)) return false;
    if (RECALL_HOW_HEADING.test(tail) && recallWordCount(c.body) < RECALL_MIN_HOW_WORDS) return false;
    return true;
  })    .map(c => {
      const heading = String(c.heading || "").trim();
      const body = String(c.body).trim();
      if (!heading || recallHeadingTail(heading) === "Blackletter") return body;
      return heading + "\n" + body;
    });
}
function indexBlackletter() {
  byRuleBlackletter = {};
  const grouped = {};
  for (const p of DB.posts.filter(Boolean)) {
    if (!p.ruleId) continue;
    (grouped[p.ruleId] ||= []).push(p);
  }
  for (const [id, list] of Object.entries(grouped)) {
    list.sort((a, b) => (a.createdOrder || 0) - (b.createdOrder || 0));
    let text = "";
    let source = "";
    for (const p of list) {
      const card = (p.cards || []).find(c => c && c.heading === "Blackletter" && String(c.body || "").trim());
      if (card) { text = String(card.body).trim(); source = "blackletter"; break; }
    }
    if (!text) {
      for (const p of list) {
        const lines = recallLines(p.cards);
        if (lines.length) { text = lines.join("\n\n"); source = "cards"; break; }
      }
    }
    if (!text) {
      for (const p of list) {
        const lines = recallLines(p.media && p.media.steps);
        if (lines.length) { text = lines.join("\n\n"); source = "steps"; break; }
      }
    }
    if (text) byRuleBlackletter[id] = { text, source };
  }
}
function blackletterFor(ruleId) { return (byRuleBlackletter[ruleId] || {}).text || ""; }
function recallSource(ruleId) { return (byRuleBlackletter[ruleId] || {}).source || ""; }
function recallCandidates() {
  let rules = DB.rules.filter(r => r && isVisibleRule(r.id));
  const layout = subjectLayout();
  if (layout && S.block) rules = rules.filter(r => ruleBlockId(r.id) === S.block);
  else if (!layout && S.unit) rules = rules.filter(r => r.unit === S.unit);
  return rules;
}
function recallPool() { return recallCandidates().filter(r => blackletterFor(r.id)); }
function recallSkipped() { return recallCandidates().filter(r => !blackletterFor(r.id)).length; }
function recallOrder(includeGot) {
  const unmarked = [], gaps = [], got = [];
  for (const r of recallPool()) {
    const mark = (S.recall[r.id] || {}).mark;
    if (mark === "got") got.push(r.id);
    else if (mark === "gap") gaps.push(r.id);
    else unmarked.push(r.id);
  }
  return includeGot ? unmarked.concat(gaps, got) : unmarked.concat(gaps);
}
function beginRecall(includeGot) {
  recallIncludeGot = !!includeGot;
  recallQueue = recallOrder(recallIncludeGot);
  recallSetIds = recallQueue.slice();
  const surface = $("#recall");
  if (!recallQueue.length) return renderRecallStart(surface);
  location.hash = "#recall/" + recallQueue[0];
}
function finishRecall(ruleId, mark) {
  S.recall[ruleId] = { mark, at: Date.now() };
  saveSoon();
  recallQueue = (recallQueue || []).filter(id => id !== ruleId);
  if (mark === "gap") recallQueue.push(ruleId);
  if (!recallSetIds.includes(ruleId)) recallSetIds.push(ruleId);
  const nextId = recallQueue[0];
  const next = nextId ? "#recall/" + nextId : "#recall/done";
  if (location.hash === next) renderRecall(nextId || "done");
  else location.hash = next;
}
function renderRecall(detailId) {
  const surface = $("#recall");
  if (!surface) return;
  if (!detailId) {
    recallQueue = null;
    recallSetIds = [];
    recallIncludeGot = false;
    return renderRecallStart(surface);
  }
  if (detailId === "done") {
    if (!recallSetIds.length) return renderRecallStart(surface);
    return renderRecallDone(surface);
  }
  const rule = byRule[detailId];
  const body = blackletterFor(detailId);
  if (!rule || !body) {
    history.replaceState(null, "", "#recall");
    return renderRecall(null);
  }
  if (!recallQueue) {
    recallQueue = recallOrder(recallIncludeGot);
    recallSetIds = recallQueue.slice();
    if (!recallSetIds.includes(detailId)) recallSetIds.unshift(detailId);
    recallQueue = [detailId, ...recallQueue.filter(id => id !== detailId)];
  }
  renderRecallCard(surface, rule, body);
}
function renderRecallStart(surface) {
  if (!surface) return;
  const pool = recallPool();
  const got = pool.filter(r => (S.recall[r.id] || {}).mark === "got").length;
  const skipped = recallSkipped();
  const filter = filterLabel();
  const ready = pool.length - got;
  const where = filter ? ` · ${esc(filter)}` : "";
  surface.innerHTML = `
    <div class="quiz-head">
      <h2>Recall</h2>
      <div class="quiz-score"><b>${got}</b> got it</div>
    </div>
    <div class="qcard recall-start">
      <p class="recall-lead"><b>${pool.length}</b> ${pool.length === 1 ? "rule" : "rules"}${where}. <b>${got}</b> marked Got it.</p>
      ${skipped ? `<p class="recall-note">${skipped} skipped, no rule text.</p>` : ""}
      ${!pool.length ? `<p class="recall-note">No rule text in this topic.</p>` : ""}
      ${pool.length && !ready ? `<p class="recall-note">Every rule in this topic is marked Got it.</p>` : ""}
      <div class="recall-actions">
        ${ready ? `<button type="button" class="btn" data-recall-start>Start</button>` : ""}
        ${got ? `<button type="button" class="btn ghost" data-recall-again>Recall this topic again</button>` : ""}
      </div>
    </div>`;
  const start = surface.querySelector("[data-recall-start]");
  if (start) start.onclick = () => beginRecall(false);
  const again = surface.querySelector("[data-recall-again]");
  if (again) again.onclick = () => beginRecall(true);
}
function renderRecallCard(surface, rule, body) {
  const left = (recallQueue || []).length;
  surface.innerHTML = `
    <div class="quiz-head">
      <h2>Recall</h2>
      <div class="quiz-score">${left} left</div>
    </div>
    <div class="qcard" data-rule="${esc(rule.id)}">
      <div class="rule-chip qchip recall-cite">${esc(rule.cite)}</div>
      <div class="stem">${esc(rule.short || rule.cite)}</div>
      <p class="recall-prompt">State the test. Elements, thresholds, exceptions. Leave out the teaching story.</p>
      <label class="written-label" for="recallAnswer">From memory</label>
      <textarea id="recallAnswer" class="written-answer" rows="8" placeholder="Write the rule."></textarea>
      <div class="recall-actions">
        <button type="button" class="btn" data-recall-check>Check</button>
      </div>
      <div class="recall-key" hidden></div>
    </div>`;
  const ta = surface.querySelector("#recallAnswer");
  const key = surface.querySelector(".recall-key");
  surface.querySelector("[data-recall-check]").onclick = () => {
    const text = ta.value;
    const blank = !String(text).trim();
    ta.readOnly = true;
    surface.querySelector("[data-recall-check]").remove();
    key.hidden = false;
    const source = recallSource(rule.id);
    const keyTitle = source === "blackletter" ? "Blackletter" : "Rule";
    const keyNote = source === "blackletter"
      ? "The story is an illustration, not the thing to memorize."
      : "This is the line already in the bank.";
    key.innerHTML = `
      <h3>Your recall</h3>
      <div class="recall-yours">${esc(String(text).trim() || "(blank)")}</div>
      <h3>${keyTitle}</h3>
      <p class="recall-note">${keyNote}</p>
      <div class="model-answer">${esc(body)}</div>
      <div class="recall-actions">
        <button type="button" class="btn ghost" data-recall-gap>Gaps</button>
        <button type="button" class="btn" data-recall-got${blank ? " disabled" : ""}>Got it</button>
      </div>`;
    key.querySelector("[data-recall-gap]").onclick = () => finishRecall(rule.id, "gap");
    const gotBtn = key.querySelector("[data-recall-got]");
    if (!blank) gotBtn.onclick = () => finishRecall(rule.id, "got");
  };
}
function renderRecallDone(surface) {
  const got = recallSetIds.filter(id => (S.recall[id] || {}).mark === "got").length;
  const gap = recallSetIds.length - got;
  surface.innerHTML = `
    <div class="terminus">
      <b>${got} got it. ${gap} still ${gap === 1 ? "gap" : "gaps"}.</b>
      <div class="terminus-actions">
        <a class="btn" href="#recall">Back to Recall</a>
      </div>
    </div>`;
}

/* ---------- learn: teach a topic's rules, then closed-book recall with spaced repetition ----------
   Lesson text, scheduling and the gate live in learn-core.js (LDSLearn). The recall card below is the Recall mode from
   wip/mac-2026-10-11 (22d5094), moved inside Learn: closed-book answer box, Check, then the bank's own rule text as the key. */
const LEARN_KEY = "lds.learn.v1";
function quizTopicFromHash(detail) {
  if (detail && detail.startsWith("topic-")) {
    const rid = detail.slice(6);
    if (byRule[rid] && quizTopic !== rid) { quizTopic = rid; round = null; }
    return null;
  }
  if (detail === "all") {
    if (quizTopic) { quizTopic = null; round = null; }
    return null;
  }
  return detail || null;
}
function quizTopicChip() {
  if (!quizTopic || !byRule[quizTopic]) return "";
  return `<div class="quiz-topic-chip" data-quiz-topic="${esc(quizTopic)}">Topic: <b>${esc(byRule[quizTopic].cite)}</b>
    <a href="#learn/${esc(quizTopic)}">Learn</a><a href="#quiz/all">All topics</a></div>`;
}
function learnApi() { return globalThis.LDSLearn || null; }
/* Rule text for topics with no rule card (learn-filled-rules.json, built by scripts/build/build-learn-filled.mjs). */
let learnFilled = null, learnFilledLoading = null;
function learnFilledFor() {
  return (learnFilled && learnFilled.subjects && learnFilled.subjects[store.activeSubject]) || null;
}
function loadLearnFilled() {
  if (learnFilled || learnFilledLoading) return learnFilledLoading;
  learnFilledLoading = fetch("learn-filled-rules.json", { cache: "no-cache" })
    .then(r => (r && r.ok !== false ? r.json() : null))
    .catch(() => null)
    .then(data => { learnFilled = data && typeof data === "object" ? data : { subjects: {} }; });
  return learnFilledLoading;
}
/* Where Learn progress lives. Guests: localStorage LEARN_KEY (the owner's pick (b), unchanged). PIN accounts: store.learn, which is
   inside the account blob that persistPin() AES-GCM-encrypts with the PIN-derived key, so it is never written in plaintext.
   Shape in both places: { [subjectId]: { [itemId]: card } } with cards from LDSLearn.schedule. */
function learnAll() {
  if (persistMode === "pin") {
    if (!store.learn || typeof store.learn !== "object") store.learn = {};
    return store.learn;
  }
  try {
    const all = JSON.parse(localStorage.getItem(LEARN_KEY) || "{}");
    return all && typeof all === "object" ? all : {};
  } catch { return {}; }
}
function writeLearnAll(all) {
  if (persistMode === "pin") { store.learn = all; saveSoon(); return; }
  try { localStorage.setItem(LEARN_KEY, JSON.stringify(all)); } catch { }
}
/* PIN unlock / create: fold any plaintext Learn progress on this device into the encrypted account, then drop the plaintext.
   Per card the more recently graded one wins (card.at). The plaintext key is removed only after the encrypted write. */
async function migrateLearnPlaintext() {
  if (persistMode !== "pin") return;
  const raw = localStorage.getItem(LEARN_KEY);
  if (raw == null) return;
  let plain; try { plain = JSON.parse(raw); } catch { plain = null; }
  const dest = learnAll();
  if (plain && typeof plain === "object") {
    for (const [sid, cards] of Object.entries(plain)) {
      if (!cards || typeof cards !== "object") continue;
      const mine = dest[sid] && typeof dest[sid] === "object" ? dest[sid] : (dest[sid] = {});
      for (const [id, c] of Object.entries(cards)) {
        if (!c || typeof c !== "object") continue;
        if (!mine[id] || (Number(c.at) || 0) > (Number(mine[id].at) || 0)) mine[id] = c;
      }
    }
  }
  await persistPin();
  localStorage.removeItem(LEARN_KEY);
}
function learnCards() {
  const mine = learnAll()[store.activeSubject];
  return mine && typeof mine === "object" ? mine : {};
}
function saveLearnCard(itemId, card) {
  const all = learnAll();
  const mine = all[store.activeSubject] && typeof all[store.activeSubject] === "object" ? all[store.activeSubject] : {};
  mine[itemId] = card;
  all[store.activeSubject] = mine;
  writeLearnAll(all);
}
/* Progress > Reset clears this subject's Learn progress too, so one reset button still means a clean slate. */
function clearLearnProgress() {
  const all = learnAll();
  delete all[store.activeSubject];
  writeLearnAll(all);
  learnSession = null;
}
function learnTopics() {
  const L = learnApi();
  return DB.rules.filter(r => r && isVisibleRule(r.id)).map(r => ({ rule: r, items: L ? L.topicLesson(DB, r.id, learnFilledFor()) : [] }));
}
function learnGroupLabel(rid) {
  const layout = subjectLayout();
  if (layout) {
    const bid = ruleBlockId(rid);
    const b = (layout.course || []).concat(layout.bar || []).find(x => x.id === bid);
    return b ? b.label : "";
  }
  const r = byRule[rid];
  return r && r.unit != null ? unitLabel(r.unit) : "";
}
function renderLearn(ruleId, sub) {
  const surface = $("#learn");
  if (!surface) return;
  const L = learnApi();
  if (!L || !learnFilled) {
    surface.innerHTML = `<div class="quiz-head"><h2>Learn</h2></div><div class="qcard"><p class="recall-note">Loading…</p></div>`;
    const again = () => { if (document.body.dataset.view === "learn" && learnApi() && learnFilled) renderLearn(ruleId, sub); };
    if (!learnFilled) loadLearnFilled().then(again);
    if (!L) setTimeout(again, 300);
    return;
  }
  if (!ruleId) return renderLearnTopics(surface);
  const rule = byRule[ruleId];
  const items = rule ? L.topicLesson(DB, ruleId, learnFilledFor()) : [];
  if (!rule || !items.length) { history.replaceState(null, "", "#learn"); return renderLearnTopics(surface); }
  revealRuleIfHidden(ruleId);
  if (sub === "recall") return renderLearnRecall(surface, rule, items);
  learnSession = null;
  renderLearnTeach(surface, rule, items);
}
function renderLearnTopics(surface) {
  const L = learnApi();
  const cards = learnCards();
  const topics = learnTopics();
  const withText = topics.filter(t => t.items.length);
  const without = topics.filter(t => !t.items.length);
  const subject = subjById[store.activeSubject];
  let lastGroup = null;
  const rows = withText.map(t => {
    const g = L.gateStatus(t.items, cards);
    const group = learnGroupLabel(t.rule.id);
    const head = group && group !== lastGroup ? `<li class="learn-group">${esc(group)}</li>` : "";
    lastGroup = group;
    return head + `<li><a class="learn-topic${g.ready ? " is-ready" : ""}" href="#learn/${esc(t.rule.id)}" data-topic="${esc(t.rule.id)}">
      <span class="learn-topic-name">${esc(t.rule.cite)}</span>
      <span class="learn-topic-short">${esc(t.rule.short || "")}</span>
      <span class="learn-topic-meta">${g.ready ? "Ready for quiz" : `${g.correct}/${g.total} recalled`}</span>
    </a></li>`;
  }).join("");
  surface.innerHTML = `
    <div class="quiz-head">
      <h2>Learn</h2>
      <div class="quiz-score">${esc(subject.name)}</div>
    </div>
    <p class="learn-lead">Pick a topic. Read the rule, then recall it from memory until every rule in the topic sticks. Quiz is one tap away.</p>
    <ul class="learn-topics">${rows}</ul>
    ${without.length ? `<p class="recall-note learn-missing">No rule text in the bank yet for: ${without.map(t => esc(t.rule.cite)).join(", ")}.</p>` : ""}`;
}
function learnGateHtml(rule, gate) {
  const quizHref = `#quiz/topic-${esc(rule.id)}`;
  if (gate.ready) {
    return `<div class="learn-gate is-ready" data-learn-gate="ready">
      <div class="learn-gate-title">Ready for quiz</div>
      <p>All ${gate.total} ${gate.total === 1 ? "rule" : "rules"} in ${esc(rule.cite)} recalled.</p>
      <div class="recall-actions">
        <a class="btn" href="${quizHref}" data-learn-quiz>Quiz: ${esc(rule.cite)}</a>
        <button type="button" class="btn ghost" data-learn-start="all">Recall again</button>
      </div>
    </div>`;
  }
  return `<div class="learn-gate" data-learn-gate="open">
    <div class="learn-gate-title">${gate.correct} of ${gate.total} recalled</div>
    <p>Recall each rule (Good or Easy) to reach Ready for quiz.</p>
    <div class="recall-actions">
      <button type="button" class="btn" data-learn-start>${gate.correct ? "Keep recalling" : "Start recall"}</button>
      <a class="btn ghost" href="${quizHref}" data-learn-quiz>Quiz anyway</a>
    </div>
  </div>`;
}
function learnItemHtml(item, idx, total, card) {
  const L = learnApi();
  const status = L.recalledCorrectly(card) ? `<span class="learn-badge is-good">Recalled</span>`
    : card && card.views ? `<span class="learn-badge">Again</span>` : "";
  const list = (arr, ordered) => `<${ordered ? "ol" : "ul"} class="learn-steps">${arr.map(x => `<li>${x}</li>`).join("")}</${ordered ? "ol" : "ul"}>`;
  const elems = item.elements.length > 1
    ? `<h4>Elements, step by step</h4>${list(item.elements.map(e => (e.label ? `<b>${esc(e.label)}</b> ` : "") + esc(e.text)), true)}` : "";
  return `<article class="learn-item" data-item="${esc(item.id)}">
    <div class="learn-n">Rule ${idx + 1} of ${total} ${status}</div>
    ${item.title ? `<h3>${esc(item.title)}</h3>` : ""}
    <h4>${item.source === "blackletter" ? "Blackletter" : "Rule"}</h4>
    <div class="learn-rule">${esc(item.rule)}</div>
    ${elems}
    ${item.how ? `<h4>How it works</h4><p>${esc(item.how)}</p>` : ""}
    ${item.order.length > 1 ? `<h4>Issue order</h4>${list(item.order.map(esc), true)}` : ""}
    ${item.extra.map(x => `<h4>${esc(x.heading)}</h4><p>${esc(x.body)}</p>`).join("")}
    ${item.traps.length ? `<h4>Traps</h4>${list(item.traps.map(esc), false)}` : ""}
  </article>`;
}
function renderLearnTeach(surface, rule, items) {
  const L = learnApi();
  const cards = learnCards();
  const gate = L.gateStatus(items, cards);
  const subject = subjById[store.activeSubject];
  surface.innerHTML = `
    <div class="quiz-head">
      <h2>Learn</h2>
      <div class="quiz-score"><b>${gate.correct}</b>/${gate.total} recalled</div>
    </div>
    <nav class="learn-crumb" aria-label="Topic"><a href="#learn">${esc(subject.name)}</a> <span aria-hidden="true">›</span> <b>${esc(rule.cite)}</b></nav>
    ${rule.short ? `<p class="learn-lead">${esc(rule.short)}</p>` : ""}
    ${learnGateHtml(rule, gate)}
    ${items.map((it, i) => learnItemHtml(it, i, items.length, cards[it.id])).join("")}
    ${items.length > 2 ? learnGateHtml(rule, gate) : ""}`;
  surface.querySelectorAll("[data-learn-start]").forEach(b => {
    b.onclick = () => startLearnRecall(rule.id, items, b.dataset.learnStart === "all");
  });
}
function startLearnRecall(ruleId, items, everything) {
  const L = learnApi();
  const queue = everything ? items.map(it => it.id) : L.studyQueue(items, learnCards(), Date.now());
  learnSession = { ruleId, queue: queue.length ? queue : items.map(it => it.id), mode: {} };
  const next = "#learn/" + ruleId + "/recall";
  if (location.hash === next) route(); else location.hash = next;
}
function finishLearnItem(rule, items, item, grade) {
  const L = learnApi();
  const card = L.schedule(learnCards()[item.id], grade, Date.now());
  saveLearnCard(item.id, card);
  learnSession.queue = learnSession.queue.filter(id => id !== item.id);
  delete learnSession.mode[item.id];
  if (grade === "again") learnSession.queue.push(item.id);   // missed: comes back at the end of this pass
  if (learnSession.queue.length) return renderLearnRecall($("#learn"), rule, items);
  learnSession = null;
  location.hash = "#learn/" + rule.id;
}
function renderLearnRecall(surface, rule, items) {
  const L = learnApi();
  if (!learnSession || learnSession.ruleId !== rule.id) {
    const queue = L.studyQueue(items, learnCards(), Date.now());
    learnSession = { ruleId: rule.id, queue: queue.length ? queue : items.map(it => it.id), mode: {} };
  }
  const item = items.find(it => it.id === learnSession.queue[0]);
  if (!item) { learnSession = null; history.replaceState(null, "", "#learn/" + rule.id); return renderLearnTeach(surface, rule, items); }
  const card = learnCards()[item.id];
  const canHideOne = item.elements.length > 1;
  let mode = learnSession.mode[item.id] || (canHideOne && card && card.views ? "element" : "rule");
  if (!canHideOne) mode = "rule";
  learnSession.mode[item.id] = mode;
  const hideIdx = mode === "element" ? L.hiddenElementIndex(card, item.elements.length) : -1;
  const idx = items.indexOf(item);
  const left = learnSession.queue.length;
  const shownElements = mode === "element"
    ? `<ol class="learn-steps learn-cloze">${item.elements.map((e, i) => i === hideIdx
      ? `<li class="learn-blank" data-hidden-element="${i}">Element ${i + 1} is hidden. Recall it.</li>`
      : `<li>${e.label ? `<b>${esc(e.label)}</b> ` : ""}${esc(e.text)}</li>`).join("")}</ol>` : "";
  surface.innerHTML = `
    <div class="quiz-head">
      <h2>Learn · Recall</h2>
      <div class="quiz-score">${left} left</div>
    </div>
    <nav class="learn-crumb" aria-label="Topic"><a href="#learn">${esc(subjById[store.activeSubject].name)}</a> <span aria-hidden="true">›</span> <a href="#learn/${esc(rule.id)}">${esc(rule.cite)}</a></nav>
    <div class="qcard" data-rule="${esc(rule.id)}" data-item="${esc(item.id)}" data-mode="${mode}">
      <div class="rule-chip qchip recall-cite">${esc(rule.cite)} · Rule ${idx + 1} of ${items.length}</div>
      ${canHideOne ? `<div class="learn-mode" role="group" aria-label="What to hide">
        <button type="button" data-learn-mode="rule" class="${mode === "rule" ? "active" : ""}" aria-pressed="${mode === "rule"}">Hide whole rule</button>
        <button type="button" data-learn-mode="element" class="${mode === "element" ? "active" : ""}" aria-pressed="${mode === "element"}">Hide one element</button>
      </div>` : ""}
      <p class="recall-prompt">${mode === "element" ? "Fill in the hidden element." : "State the rule from memory: each element, in order."}</p>
      ${shownElements}
      <label class="written-label" for="recallAnswer">From memory</label>
      <textarea id="recallAnswer" class="written-answer" rows="${mode === "element" ? 3 : 6}" placeholder="Type it, or say it in your head, then Check."></textarea>
      <div class="recall-actions">
        <button type="button" class="btn" data-recall-check>Check</button>
      </div>
      <div class="recall-key" hidden></div>
    </div>`;
  surface.querySelectorAll("[data-learn-mode]").forEach(b => {
    b.onclick = () => { learnSession.mode[item.id] = b.dataset.learnMode; renderLearnRecall(surface, rule, items); };
  });
  const ta = surface.querySelector("#recallAnswer");
  const key = surface.querySelector(".recall-key");
  let revealed = false;
  surface.querySelector("[data-recall-check]").onclick = () => {
    if (revealed) return; // reveal once per card; a second Check click does nothing
    revealed = true;
    const text = String(ta.value).trim();
    ta.readOnly = true;
    surface.querySelector("[data-recall-check]").hidden = true;
    surface.querySelectorAll("[data-learn-mode]").forEach(b => { b.disabled = true; });
    const blank = surface.querySelector(".learn-blank");
    if (blank) {
      const e = item.elements[hideIdx];
      blank.classList.add("is-revealed");
      blank.innerHTML = (e.label ? `<b>${esc(e.label)}</b> ` : "") + esc(e.text);
    }
    const now = Date.now();
    key.hidden = false;
    key.innerHTML = `
      <h3>Your recall</h3>
      <div class="recall-yours">${text ? esc(text) : "(recalled in your head)"}</div>
      <h3>${mode === "element" ? `Element ${hideIdx + 1}` : (item.source === "blackletter" ? "Blackletter" : "Rule")}</h3>
      <div class="model-answer">${esc(mode === "element" ? item.elements[hideIdx].text : item.rule)}</div>
      <p class="recall-note">How well did you have it?</p>
      <div class="recall-actions learn-grades">
        ${L.GRADES.map(g => `<button type="button" class="btn${g === "good" ? "" : " ghost"}" data-grade="${g}">${g[0].toUpperCase() + g.slice(1)} <span class="learn-ivl">${L.previewLabel(card, g, now)}</span></button>`).join("")}
      </div>`;
    key.querySelectorAll("[data-grade]").forEach(b => { b.onclick = () => finishLearnItem(rule, items, item, b.dataset.grade); });
    // The Check button just disappeared; keep keyboard focus in the grade row instead of dropping to <body>.
    key.querySelector('[data-grade="good"]').focus();
  };
}
/* About: the FAQ ships as static HTML inside #about (index.html) so crawlers still read it; nothing to render. */
function renderAbout() { }

/* ---------- progress ---------- */
function renderHome() {
  const box = $("#home");
  if (!box) return;
  syncGate();
  if (!hasEntered()) {
    box.replaceChildren();
    box.insertAdjacentHTML("afterbegin", `<div class="dash dash--home dash--gate">
      <div class="home-gate">
        <h2 class="home-gate-title">Scroll PR like a feed</h2>
        <p class="dash-lead home-gate-promise">Rules as posts. <b>@rulemachine</b> states it. <b>@WrongAnswerEnergy</b> tries to trip you.</p>
        <p class="home-gate-paths">Use a PIN to save progress, or try ${GUEST_WARMUP_CAP} questions as a guest.</p>
        <div class="home-auth">
          <div class="home-auth-card">
            <h3>Use a PIN</h3>
            <div class="pin-row">
              <label class="pin-field-label" for="homePinInput">PIN</label>
              <input id="homePinInput" type="password" inputmode="numeric" autocomplete="off" placeholder="4-8 digits" aria-describedby="homePinHint">
              <button type="button" class="btn" data-home-pin>Continue with PIN</button>
            </div>
            <p class="pin-hint" id="homePinHint">New PIN creates an account; an existing PIN opens yours. Use 4 to 8 digits. Forgotten PINs can't be recovered.</p>
          </div>
          <div class="home-auth-card">
            <h3>Try as a guest</h3>
            <p>${GUEST_WARMUP_CAP} free questions. Nothing is saved after you close this tab.</p>
            <ul class="home-guest-gets" aria-label="What you get">
              <li>${GUEST_WARMUP_CAP}-question free sample</li>
              <li>Same feed &amp; quiz UI</li>
              <li>Nothing saved across tabs</li>
            </ul>
            <button type="button" class="btn ghost" data-guest>Continue as guest</button>
          </div>
        </div>
      </div>
    </div>`);
    box.onclick = e => {
      if (e.target.closest("[data-guest]")) {
        markGuestEntered();
        renderHome();
        return;
      }
      if (e.target.closest("[data-home-pin]")) {
        submitPin(box.querySelector("#homePinInput"), box.querySelector("#homePinHint"));
      }
    };
    return;
  }
  const active = store.activeSubject;
  box.replaceChildren();
  const guestNote = persistMode === "guest"
    ? `<div class="sample-banner sample-banner--progress" role="status">
        <div class="sample-banner-kicker">Free sample · ${GUEST_WARMUP_CAP} questions as a guest</div>
        <p>A PIN saves your progress and opens every question.</p>
        <div class="pin-row">
          <input id="dashPinInput" type="password" inputmode="numeric" autocomplete="off" placeholder="PIN (4-8 digits)">
          <button type="button" class="btn" data-dash-pin>Continue with PIN</button>
        </div>
        <p class="pin-hint" id="dashPinHint">New PIN creates an account; an existing PIN opens yours. Use 4 to 8 digits.</p>
      </div>`
    : `<p class="dash-lead">Signed in with PIN. Pick a subject to open its feed.</p>`;
  const st = stats();
  const today = dayProgress();
  const progressCard = `<a class="home-progress" href="#progress" data-home-progress>
      <span class="home-progress__title">Your progress</span>
      <span class="home-progress__meta">Today ${today.done} / ${today.goal} · ${st.mastered} of ${st.masterDenom} rules mastered${st.reviewCount ? ` · ${st.reviewCount} to review` : ""}</span>
      <svg class="home-progress__go" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>
    </a>`;
  box.insertAdjacentHTML("afterbegin", `<div class="dash dash--home">
    <h2>Dashboard</h2>
    ${progressCard}
    ${guestNote}
    <p class="dash-lead" style="margin-top:12px">Pick a subject. Family Law and MPT essays are graded in <b>Write</b>.</p>
    <div class="home-grid">${SUBJECTS.map(x => {
      const written = x.quizType === "written" ? " · essays graded in Write" : "";
      return `<button type="button" class="acct-item${x.id === active ? " on" : ""}" data-subj="${x.id}">
        ${subjBadge(x)}
        <span class="acct-meta"><span class="acct-name">${esc(x.name)}</span><span class="acct-blurb">${esc(x.tag)}${written}</span></span>
        ${x.id === active ? '<span class="acct-check">Continue</span>' : ""}
      </button>`;
    }).join("")}</div>
  </div>`);
  box.onclick = e => {
    if (e.target.closest("[data-dash-pin]")) {
      submitPin(box.querySelector("#dashPinInput"), box.querySelector("#dashPinHint"));
      return;
    }
    const b = e.target.closest("[data-subj]");
    if (b) switchSubject(b.dataset.subj, "feed");
  };
}
function stats() {
  const visiblePosts = DB.posts.filter(p => isVisibleRule(p.ruleId));
  const seenPosts = visiblePosts.filter(p => S.seen[p.id]);
  const rulesSeen = uniq(seenPosts.map(p => p.ruleId)).length;
  const totalRules = uniq(visiblePosts.map(p => p.ruleId)).length;
  const quizRules = uniq(quizPool().map(q => q.ruleId));
  const mastered = quizRules.filter(ruleMastered).length;
  const acc = S.quiz.totalAnswered ? Math.round(100 * S.quiz.totalCorrect / S.quiz.totalAnswered) : 0;
  return { rulesSeen, totalRules, mastered, masterDenom: quizRules.length, acc, reviewCount: reviewCount(), gotItCount: Object.values(S.gotIt).filter(Boolean).length };
}
function bar(label, val, max, cls) {
  const pct = max ? Math.round(100 * val / max) : 0;
  return `<div class="stat"><div class="lab"><span>${label}</span><b>${val} / ${max}</b></div><div class="bar ${cls || ""}"><i style="width:${pct}%"></i></div></div>`;
}
function unitBars() {
  const layout = subjectLayout();
  if (layout) {
    return layoutBlocks().map(b => {
      const ruleIds = new Set(b.rules);
      const seen = uniq(DB.posts.filter(p => S.seen[p.id] && ruleIds.has(p.ruleId)).map(p => p.ruleId)).length;
      const quizRules = uniq(DB.quiz.map(q => q.ruleId)).filter(rid => ruleIds.has(rid));
      return bar(`${esc(b.label)} · rules seen`, seen, ruleIds.size, "") +
        bar(`${esc(b.label)} · mastered`, quizRules.filter(ruleMastered).length, quizRules.length, "good");
    }).join("");
  }
  const units = uniq(DB.rules.map(r => r.unit).filter(Boolean)).sort((a, b) => Number(a) - Number(b));
  if (units.length < 2) return "";
  return units.map(u => {
    const ruleIds = new Set(DB.rules.filter(r => r.unit === u).map(r => r.id));
    const seen = uniq(DB.posts.filter(p => S.seen[p.id] && ruleIds.has(p.ruleId)).map(p => p.ruleId)).length;
    const quizRules = uniq(DB.quiz.map(q => q.ruleId)).filter(rid => ruleIds.has(rid));
    return bar(`${unitLabel(u)} · rules seen`, seen, ruleIds.size, "") +
      bar(`${unitLabel(u)} · mastered`, quizRules.filter(ruleMastered).length, quizRules.length, "good");
  }).join("");
}
function renderProgress() {
  const s = stats();
  const day = dayProgress();
  const weak = weakRulesRanked(5);
  const weakBlock = weak.length
    ? `<div class="weak-scorecard"><h3>Top weak rules</h3>${weak.map(w => {
        const r = byRule[w.rid];
        const post = DB.posts.find(p => p.ruleId === w.rid);
        const acc = ruleAccuracy(w.rid);
        return `<div class="weak-row">
          <div class="weak-main"><div class="weak-cite">${esc(r.cite)}</div><div class="weak-short">${esc(r.short)}</div>
          <div class="weak-meta">missed ${w.wrong}×${acc ? ` · ${acc.pct}%` : ""}${w.due ? " · due" : ""}${w.writeFail ? " · write miss" : ""}</div></div>
          <div class="weak-actions">
            <button type="button" class="btn" data-dense="${w.rid}">Drill</button>
            ${post ? `<a class="btn ghost" href="#feed/post-${post.id}">Feed</a>` : ""}
          </div>
        </div>`;
      }).join("")}</div>`
    : `<div class="weak-scorecard"><h3>Top weak rules</h3><p class="weak-empty">No weak rules yet — take a quiz round and misses will land here.</p></div>`;
  const goalChoices = DENSE_GOAL_CHOICES.map(n =>
    `<option value="${n}"${S.denseGoal === n ? " selected" : ""}>${n} questions a day</option>`
  ).join("");
  const denseBlock = `<div class="dense-pack-panel">
    <h3>Dense Daily</h3>
    <p>${day.dense
      ? `On — goal <b>${day.done}/${day.goal}</b> · weak cleared <b>${day.weakCleared}/${day.weakGoal}</b>. Start drills here or from Test me in the feed.`
      : `For the final weeks before the exam. Raises your daily goal, tracks the weak rules you clear, and runs 10-question drills back to back.`}</p>
    <label class="goal-select">Daily goal <select data-dense-goal-select>${goalChoices}</select></label>
    <div class="dense-daily-actions">
      ${day.dense
        ? `<button type="button" class="btn" data-act="dense-pack">Start drills</button>
           <button type="button" class="btn ghost" data-act="dense-off">Back to casual (${DAILY_GOAL}/day)</button>`
        : `<button type="button" class="btn" data-act="dense-on">Enable Dense Daily</button>
           <button type="button" class="btn ghost" data-act="dense-pack">Try a drill set</button>`}
    </div>
  </div>`;
  const guestLeft = guestWarmupRemaining();
  const guestUsed = Math.min(GUEST_WARMUP_CAP, guestAnsweredCount());
  const guestBlock = persistMode === "guest"
    ? `<div class="sample-banner sample-banner--progress${guestWarmupExhausted() ? " sample-banner--locked" : ""}" role="status">
        <div class="sample-banner-kicker">${guestWarmupExhausted() ? `Warm-up complete · ${GUEST_WARMUP_CAP}/${GUEST_WARMUP_CAP}` : `Free sample · ${guestLeft} of ${GUEST_WARMUP_CAP} left`}</div>
        <p>${guestWarmupExhausted()
          ? "Your free questions are used up and nothing was saved. Save progress with a PIN to keep going."
          : `A PIN saves your progress and opens every question.`}</p>
        <button type="button" class="btn" data-act="open-account">Save progress with a PIN</button>
      </div>` : "";
  $("#progress").innerHTML = `<div class="dash">
    <p class="learn-crumb"><a href="#home">Dashboard</a> / Progress</p>
    <h2>Your progress</h2>
    ${guestBlock}
    <div class="daily-goal-chip daily-goal-chip--dash${day.dense ? " daily-goal-chip--dense" : ""}">${day.dense ? "Dense" : "Today"} <b>${day.done}</b> / ${day.goal}${day.dense ? ` · weak <b>${day.weakCleared}</b> / ${day.weakGoal}` : ""}</div>
    ${denseBlock}
    ${bar("Rules seen", s.rulesSeen, s.totalRules, "")}
    ${bar("Rules mastered (quiz)", s.mastered, s.masterDenom, "good")}
    ${bar("Quiz accuracy", s.acc, 100, "etip")}
    ${unitBars()}
    ${weakBlock}
    <div class="grid2">
      <div class="kpi"><div class="v">${S.quiz.streak}</div><div class="k">current streak</div></div>
      <div class="kpi"><div class="v">${S.quiz.bestStreak}</div><div class="k">best streak</div></div>
      <div class="kpi"><div class="v">${s.reviewCount}</div><div class="k">in review</div></div>
      <div class="kpi"><div class="v">${s.gotItCount}</div><div class="k">marked "got it"</div></div>
    </div>
    <div class="reset"><button data-weaksheet>Print weak-rules sheet</button> <button data-reset>Reset all progress</button></div>
  </div>`;
  $$("[data-act=open-account]", $("#progress")).forEach(b => { b.onclick = () => openAccountMenu(); });
  $("[data-weaksheet]").onclick = openWeakSheet;
  $("[data-reset]").onclick = () => { if (confirm("Reset progress for this account (" + subjById[store.activeSubject].name + ")?")) { clearLearnProgress(); store.subjects[store.activeSubject] = freshSubjectState(); useSubject(store.activeSubject); round = null; densePack = null; saveSoon(); renderProgress(); renderSidebar(); } };
  $$("[data-dense]", $("#progress")).forEach(b => {
    b.onclick = () => startDenseDrill(b.dataset.dense, DENSE_DRILL_SIZE, { solo: !S.denseDaily });
  });
  $$("[data-dense-goal-select]", $("#progress")).forEach(b => {
    b.onchange = () => {
      S.denseGoal = +b.value;
      S.denseDaily = true;
      saveSoon();
      renderProgress();

    };
  });
  const openAcct = $("#progress [data-act=open-account]");
  if (openAcct) openAcct.onclick = () => { const chip = document.querySelector(".acct-chip"); if (chip) chip.click(); };
}

/* weak-rules sheet: a printable one-pager of the rules you keep missing, worst first */
function openWeakSheet() {
  const scored = DB.rules
    .map(r => ({ r, t: S.quiz.tally[r.id] }))
    .filter(x => isVisibleRule(x.r.id) && x.t && x.t.wrong > 0 && !ruleMastered(x.r.id))
    .sort((a, b) => (b.t.wrong - b.t.right) - (a.t.wrong - a.t.right));
  const subj = subjById[store.activeSubject];
  const rows = scored.map(({ r, t }) => {
    const post = DB.posts.find(p => p.ruleId === r.id);
    const gist = post ? (post.cards ? post.cards.map(cd => `<li>${esc(cd.heading)}: ${esc(cd.body)}</li>`).join("") : `<li>${esc(post.body)}</li>`) : "";
    return `<section><h2>${esc(r.short)}${r.unit ? ` <small>(${unitLabel(r.unit)})</small>` : ""}</h2>
      <p class="cite">${esc(r.cite)} · missed ${t.wrong}× / right ${t.right}×</p><ul>${gist}</ul></section>`;
  }).join("");
  const w = window.open("", "_blank");
  if (!w) { alert("Allow pop-ups to print the weak-rules sheet."); return; }
  w.document.write(`<!doctype html><title>${esc(subj.name)} — weak rules</title><style>
    body{font:14px/1.5 Georgia,serif;max-width:720px;margin:32px auto;padding:0 16px;color:#111}
    h1{font-size:22px} h2{font-size:16px;margin:18px 0 2px} small{color:#666;font-weight:normal}
    .cite{color:#555;font-size:12px;margin:0 0 4px} ul{margin:4px 0 0 18px;padding:0} li{margin:2px 0}
    @media print{body{margin:8px auto}}
  </style><h1>${esc(subj.name)} — rules to review (${scored.length})</h1>
  ${rows || "<p>Nothing here — no unmastered rules with misses. Go take a quiz round.</p>"}`);
  w.document.close();
}

/* ---------- sidebar (wide desktop) ---------- */
function renderSidebar() {
  const visiblePosts = DB.posts.filter(p => isVisibleRule(p.ruleId));
  const cast = new Set(visiblePosts.map(p => p.authorId));
  visiblePosts.forEach(p => (p.comments || []).forEach(c => cast.add(c.authorId)));
  const people = $("#sidePeople");
  const trending = $("#sideTrending");
  if (people && trending && people.previousElementSibling !== trending && trending.parentNode === people.parentNode) {
    // cast reads first: move people before trending if needed
  }
  if (people && trending && trending.compareDocumentPosition(people) & Node.DOCUMENT_POSITION_FOLLOWING) {
    trending.parentNode.insertBefore(people, trending);
  }
  const rows = DB.personas.filter(p => cast.has(p.id)).map(p => {
    const photo = p.avatar.src
      ? `<img src="${esc(avatarUrl(p.avatar.src))}" alt="" data-orig="${esc(p.avatar.src)}" onerror="if(this.dataset.fb!=='1'&&this.dataset.orig){this.dataset.fb='1';this.src=this.dataset.orig;}else this.remove()">`
      : "";
    return `<button class="row" data-author="${p.id}"><span class="avatar avatar--sm" style="background:${p.avatar.color}">${p.avatar.initials}${photo}</span><span class="who"><span class="name">${esc(displayHandle(p))}</span></span></button>`;
  });
  people.innerHTML = `<h3>The cast</h3>` + rows.slice(0, 5).join("") +
    (rows.length > 5 ? `<details class="cast-more"><summary>Show all <span class="cast-count">${rows.length}</span></summary>${rows.slice(5).join("")}</details>` : "");
  people.onclick = e => { const b = e.target.closest("[data-author]"); if (!b) return; S.author = b.dataset.author; saveSoon(); location.hash = "#feed"; renderFeed(true); };
  const withPost = DB.rules.filter(r => isVisibleRule(r.id) && DB.posts.some(p => p.ruleId === r.id)).slice(0, 5);
  trending.innerHTML = `<h3>Trending rules</h3>` + withPost.map(r => {
    const post = DB.posts.find(p => p.ruleId === r.id);
    return `<a class="trend" href="#feed/post-${post ? post.id : ""}"><div class="t">${esc(r.cite)}</div><div class="r">${esc(r.short)}</div></a>`;
  }).join("");
  trending.classList.add("widget--trending");
}
/* ---------- pull-to-refresh: drag down from the very top of the feed to reshuffle ---------- */
(() => {
  const THRESHOLD = 70;
  let startY = 0, pulling = false, ptr;
  const bar = () => {
    if (!ptr) {
      ptr = el("div"); ptr.id = "ptr";
      ptr.style.cssText = "position:fixed;top:calc(env(safe-area-inset-top) + 10px);left:50%;z-index:70;width:32px;height:32px;border-radius:50%;background:var(--surface);border:1px solid var(--border);box-shadow:0 4px 16px rgba(0,0,0,.4);display:grid;place-items:center;color:var(--accent);opacity:0;transform:translateX(-50%) scale(.6);transition:opacity .15s";
      ptr.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v13M6 12l6 6 6-6"/></svg>';
      document.body.appendChild(ptr);
    }
    return ptr;
  };
  document.addEventListener("touchstart", e => {
    pulling = document.body.dataset.view === "feed" && window.scrollY <= 0;
    if (pulling) startY = e.touches[0].clientY;
  }, { passive: true });
  document.addEventListener("touchmove", e => {
    if (!pulling) return;
    const p = Math.min(1, (e.touches[0].clientY - startY) / THRESHOLD);
    if (p <= 0) return;
    const b = bar();
    b.style.opacity = p;
    b.style.transform = `translateX(-50%) scale(${0.6 + 0.4 * p}) rotate(${p * 180}deg)`;
  }, { passive: true });
  document.addEventListener("touchend", e => {
    if (!pulling) return;
    pulling = false;
    if (ptr) { ptr.style.opacity = "0"; ptr.style.transform = "translateX(-50%) scale(.6)"; }
    if (e.changedTouches[0].clientY - startY >= THRESHOLD && window.scrollY <= 0) {
      renderFeed(true); window.scrollTo({ top: 0 });
    }
  }, { passive: true });
})();

boot();
