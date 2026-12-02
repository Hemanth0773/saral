"""
Acceptance tests for long-input translation (NLLB TranslationService).

Runs the eligibility-paragraph fixture through translate() for every target
language and asserts that factual content survives long inputs.

These are real-model tests: they load facebook/nllb-200-distilled-600M and
run CPU inference, so they are slow. If the model cannot be loaded (no
network / no weights cached) the module skips instead of failing.
"""

import re

import pytest

from app.core import glossary
from app.core.languages import get_supported_language_codes
from app.services.translation_service import (
    TranslationService,
    TranslationValidationError,
    _normalize_digits,
    _split_sentences,
    _term_present,
)

PARAGRAPH = (
    "This scholarship is for students who are getting their first PG Degree. "
    "If you already have a postgraduate degree, you cannot apply.Only students who are already accepted into the first year of a PG degree program at a qualified university, college, or institution can apply. We will call these places 'Institutions'.If your program combines different parts (integrated programs), the scholarship is only for the PG part.You must be younger than 30 years old on the day you start your first semester or year of a PG program to apply.The scholarship is only for students who are in a 'Regular/Full Time' PG degree program. If you are doing a PG program online, by mail, privately, or part-time, you cannot apply.The scholarship is only for students in PG degree programs that UGC (University Grants Commission) officially recognizes. This means the name and length of your course must match what UGC said in its 'Notification on Specification of Degrees, 2014,' and any changes made since then."
)

LONG_INPUT = PARAGRAPH * 5  # ~5000 characters

# Source-language words for each excluded-mode concept, used as a fallback
# when the target keeps English loanwords instead of translating them.
_MODE_LITERALS = {
    glossary.PART_TIME: ["part-time", "part time"],
    glossary.OPEN: ["online"],
    glossary.CORRESPONDENCE: ["mail"],
    glossary.PRIVATE: ["private", "privately"],
}

TARGETS = [code for code in get_supported_language_codes() if code != "en"]

SLOW_LONG_CODES = ["hi", "kn", "ta", "ur"]


def _number_represented(out: str) -> bool:
    norm = _normalize_digits(out)
    return bool(re.search(r"\b30\b", norm)) and "2014" in norm


def _modes_represented(out: str, lang: str) -> bool:
    norm = _normalize_digits(out)
    for key, literals in _MODE_LITERALS.items():
        ok = _term_present(out, lang, key)
        if not ok:
            ok = any(re.search(rf"\b{re.escape(lit)}\b", norm, re.IGNORECASE) for lit in literals)
        if not ok:
            return False
    return True


def _full_time_represented(out: str, lang: str) -> bool:
    if _term_present(out, lang, glossary.FULL_TIME):
        return True
    norm = _normalize_digits(out)
    return bool(re.search(r"\bfull.?time\b", norm, re.IGNORECASE))


def _make_service():
    try:
        return TranslationService()
    except Exception:  # model weights unavailable in this environment
        return None


# ---------------------------------------------------------------------------
# Unit-level checks: sentence splitting (no model)
# ---------------------------------------------------------------------------

class TestSentenceSplitter:
    def test_handles_run_on_period(self):
        assert _split_sentences("apply.Only students") == ["apply.", "Only students"]

    def test_keeps_regular_full_time_intact(self):
        out = _split_sentences(PARAGRAPH)
        assert any("'Regular/Full Time'" in s for s in out), out

    def test_keeps_parenthesised_phrase_intact(self):
        out = _split_sentences(PARAGRAPH)
        assert any("(University Grants Commission)" in s for s in out), out

    def test_keeps_decimals_intact(self):
        out = _split_sentences("Version 3.14 is out. Next sentence.")
        assert "Version 3.14 is out." in out, out

    def test_keeps_numbered_marker_with_sentence(self):
        out = _split_sentences("1. First condition. 2. Second condition.")
        assert "1. First condition." in out, out


# ---------------------------------------------------------------------------
# Acceptance: real model, every target language
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def service():
    svc = _make_service()
    if svc is None:
        pytest.skip("NLLB model weights not available in this environment")
    return svc


@pytest.mark.parametrize("code", TARGETS)
def test_paragraph_translates_without_exception(service, code):
    out, metadata = service.translate(PARAGRAPH, "en", code)
    assert not isinstance(out, TranslationValidationError), f"{code}: {out}"
    assert out and out.strip(), f"{code}: empty translation"
    assert _number_represented(out), f"{code}: 2014/30 missing"
    assert _modes_represented(out, code), f"{code}: excluded modes missing"
    assert _full_time_represented(out, code), f"{code}: Regular/Full Time missing"
    assert len(out) <= len(PARAGRAPH) * 3, f"{code}: output {len(out)} chars > 3x source"


@pytest.mark.parametrize("code", SLOW_LONG_CODES)
def test_long_input_translates(service, code):
    out, metadata = service.translate(LONG_INPUT, "en", code)
    assert not isinstance(out, TranslationValidationError), f"{code}: {out}"
    assert out and out.strip(), f"{code}: empty translation"
    assert _number_represented(out), f"{code}: 2014/30 missing in long input"
    assert _modes_represented(out, code), f"{code}: excluded modes missing in long input"
    assert _full_time_represented(out, code), f"{code}: Regular/Full Time missing in long input"
    assert len(out) <= len(LONG_INPUT) * 3, f"{code}: output {len(out)} chars > 3x source"
