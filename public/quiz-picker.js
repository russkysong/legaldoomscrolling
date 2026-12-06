(function (global) {
  function pickQuestionId(questions, seen = {}, previousMode = null, random = Math.random) {
    const alternatives = previousMode
      ? questions.filter(q => q.mode !== previousMode)
      : questions;
    const eligible = alternatives.length ? alternatives : questions;
    let lowest = Infinity;
    for (const q of eligible) lowest = Math.min(lowest, seen[q.id] || 0);
    const tied = eligible.filter(q => (seen[q.id] || 0) === lowest);
    return tied[Math.floor(random() * tied.length)].id;
  }

  global.pickQuestionId = pickQuestionId;
  if (typeof module !== "undefined" && module.exports) module.exports = { pickQuestionId };
})(globalThis);
