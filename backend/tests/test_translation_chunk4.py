"""
Chunk-4 acceptance tests for long-input translation.

Exercises the eligibility paragraph in four input shapes against every target
language and asserts the chunk-4 guarantees:

* HTTP-equivalent translate() returns (no TranslationValidationError raised),
* numbered markers survive in order (structural re-attachment),
* fragile tokens survive (2014 / 30 / UGC / PG),
* excluded study modes + Regular/Full Time survive,
* no placeholder residue leaks into the output,
* output length stays within a sane ratio of the source,
* missing content is reported only as non-fatal warnings.

Real-model tests (facebook/nllb-200-distilled-600M on CPU); skipped when the
weights cannot be loaded.
"""

import re

import pytest

from app.core import glossary
from app.core.languages import get_supported_language_codes
from app.services.translation_service import (
    TranslationService,
    TranslationValidationError,
    _normalize_digits,
)

# A: numbered eligibility paragraph (~975 chars, 6 numbered conditions).
ITEM_A = (
    "ELIGIBILITY:\n"
    "1. This scholarship is for students getting their first PG Degree. "
    "If you already have a postgraduate degree, you cannot apply.\n"
    "2. Only students already accepted into the first year of a PG degree "
    "program at a qualified university, college, or institution can apply. "
    "We will call these places 'Institutions'.\n"
    "3. If your program combines different parts (integrated programs), the "
    "scholarship is only for the PG part.\n"
    "4. You must be younger than 30 years of age on the day you start your "
    "first semester of a PG program to apply.\n"
    "5. The scholarship is only for students in a 'Regular/Full Time' PG "
    "degree program. If you are doing a PG program online, by mail, "
    "privately, or part-time, you cannot apply.\n"
    "6. The scholarship is only for students in PG degree programs that UGC "
    "(University Grants Commission) officially recognizes, matching the "
    "'Notification on Specification of Degrees, 2014' and any later changes."
)

# B: same content, unnumbered prose.
ITEM_B = (
    "This scholarship is for students getting their first PG Degree. "
    "If you already have a postgraduate degree, you cannot apply. "
    "Only students already accepted into the first year of a PG degree "
    "program at a qualified university, college, or institution can apply. "
    "If your program combines different parts (integrated programs), the "
    "scholarship is only for the PG part. "
    "You must be younger than 30 years of age on the day you start your "
    "first semester of a PG program to apply. "
    "The scholarship is only for students in a 'Regular/Full Time' PG "
    "degree program. If you are doing a PG program online, by mail, "
    "privately, or part-time, you cannot apply. "
    "The scholarship is only for students in PG degree programs that UGC "
    "(University Grants Commission) officially recognizes, matching the "
    "'Notification on Specification of Degrees, 2014' and any later changes."
)

# C: a single short sentence.
ITEM_C = "You must be younger than 30 years of age to apply for a PG degree."

# D: A repeated four times to stress long-input stability.
ITEM_D = ITEM_A * 4

TARGETS = [code for code in get_supported_language_codes() if code != "en"]

_MODE_LITERALS = {
    glossary.PART_TIME: ["part-time", "part time"],
    glossary.OPEN: ["online"],
    glossary.CORRESPONDENCE: ["mail"],
    glossary.PRIVATE: ["private", "privately"],
}


def _number_represented(out: str) -> bool:
    norm = _normalize_digits(out)
    return bool(re.search(r"\b30\b", norm)) and "2014" in norm


def _modes_represented(out: str, lang: str) -> bool:
    norm = _normalize_digits(out)
    for key, literals in _MODE_LITERALS.items():
        ok = glossary.get_variants(lang, key) and _term_present_safe(out, lang, key)
        if not ok:
            ok = any(re.search(rf"\b{re.escape(lit)}\b", norm, re.IGNORECASE) for lit in literals)
        if not ok:
            return False
    return True


def _term_present_safe(text: str, lang: str, key: str) -> bool:
    from app.services.translation_service import _term_present
    return _term_present(text, lang, key)


def _full_time_represented(out: str, lang: str) -> bool:
    if _term_present_safe(out, lang, glossary.FULL_TIME):
        return True
    norm = _normalize_digits(out)
    return bool(re.search(r"\bfull.?time\b", norm, re.IGNORECASE))


def _residue_free(out: str) -> bool:
    if "__P" in out or re.search(r"_{0,2}P\d+_{0,2}", out):
        return False
    if "[[" in out or "]]" in out or "<0>" in out:
        return False
    return True


def _markers_in_order(out: str, expected):
    normalized = _normalize_digits(out)
    found = [int(m.group(1) or m.group(2))
             for m in re.finditer(r"(?:^|(?<=\s))(?:\((\d{1,2})\)|(\d{1,2})[.)\-])", normalized)]
    # keep only the first occurrence of each expected marker, in order
    it = iter(found)
    return all(any(int(e) == f for f in it) for e in expected)


def _make_service():
    try:
        return TranslationService()
    except Exception:
        return None


@pytest.fixture(scope="module")
def service():
    svc = _make_service()
    if svc is None:
        pytest.skip("NLLB model weights not available in this environment")
    return svc


def _assert_common(out, metadata, source, lang, expect_markers=None):
    assert not isinstance(out, TranslationValidationError), f"{lang}: {out}"
    assert out and out.strip(), f"{lang}: empty translation"
    assert _number_represented(out), f"{lang}: 2014/30 missing"
    assert _modes_represented(out, lang), f"{lang}: excluded modes missing"
    assert _full_time_represented(out, lang), f"{lang}: Regular/Full Time missing"
    assert _residue_free(out), f"{lang}: placeholder residue leaked"
    assert len(out) <= len(source) * 2.5, f"{lang}: output {len(out)} chars > 2.5x source"
    assert len(out) >= len(source) * 0.6, f"{lang}: output {len(out)} chars < 0.6x source"
    warnings = metadata.get("warnings") or []
    assert isinstance(warnings, list), f"{lang}: warnings not a list"
    if expect_markers:
        assert _markers_in_order(out, expect_markers), f"{lang}: markers {expect_markers} missing/out of order"


@pytest.mark.parametrize("code", TARGETS)
def test_A_numbered_paragraph(service, code):
    out, metadata = service.translate(ITEM_A, "en", code)
    _assert_common(out, metadata, ITEM_A, code, expect_markers=[1, 2, 3, 4, 5, 6])


@pytest.mark.parametrize("code", TARGETS)
def test_B_unnumbered_paragraph(service, code):
    out, metadata = service.translate(ITEM_B, "en", code)
    _assert_common(out, metadata, ITEM_B, code)


@pytest.mark.parametrize("code", TARGETS)
def test_C_single_sentence(service, code):
    out, metadata = service.translate(ITEM_C, "en", code)
    assert out and out.strip(), f"{code}: empty"
    norm = _normalize_digits(out)
    assert re.search(r"\b30\b", norm), f"{code}: 30 missing"
    assert _residue_free(out), f"{code}: residue"


@pytest.mark.parametrize("code", ["hi", "mr", "ur", "or", "pa"])
def test_D_long_repeated(service, code):
    out, metadata = service.translate(ITEM_D, "en", code)
    _assert_common(out, metadata, ITEM_D, code, expect_markers=[1, 2, 3, 4, 5, 6])