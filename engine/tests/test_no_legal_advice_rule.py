"""2026-10-13: the outline prompt carries no "No legal advice" rule; the other outline rules stay."""
import irac_engine


def test_outline_prompt_has_no_legal_advice_rule():
    p = irac_engine.DEFAULT_OUTLINE_SYSTEM
    assert "legal advice" not in p.lower()
    assert "- No practice questions, no long case explanations, no treatise history." in p
    assert "- No invented cases or citations." in p
