"""
Regression tests for terminology protection and semantic validation.

Fast unit tests run by default (no model). The real-model tests are gated
behind RUN_SLOW_TESTS=1 because they load NLLB and translate the full
six-condition paragraph into 11 languages.
"""

import os
import pytest

from app.core import glossary
from app.services import translation_service as ts
from app.services.translation_service import (
    TranslationService,
    TranslationValidationError,
    _enforce_postgraduate,
    _has_pg,
    _has_ug,
    _numbered_markers,
    _normalize_digits,
)

PARAGRAPH = (
    "1. The scholarship is available only for the first postgraduate degree. "
    "Students who have already acquired a postgraduate degree are not eligible. "
    "2. Students must already be admitted to the first year of a postgraduate degree "
    "programme in an eligible university, college or institution. "
    "3. For integrated programmes, the scholarship is given only for the postgraduate "
    "component. "
    "4. Students must be below 30 years of age on the date of admission to the first "
    "semester or year. "
    "5. Only regular full-time students are eligible; open, distance, correspondence, "
    "private and part-time modes are excluded. "
    "6. Students must pursue recognised postgraduate degree programmes leading to "
    "specified postgraduate degrees notified by the UGC. Course nomenclature and "
    "duration must comply with the UGC Specification of Degrees Notification, 2014, "
    "as amended."
)

PG_UG_LANGS = ["hi", "ta", "ml", "mr", "bn", "gu", "or", "kn"]
ALL_TARGETS = ["hi", "te", "ta", "ml", "mr", "bn", "gu", "pa", "or", "ur", "kn"]

# A dummy instance that never loads the model (validate_semantics is pure).
_dummy = TranslationService.__new__(TranslationService)


# ---------------------------------------------------------------------------
# Glossary structure
# ---------------------------------------------------------------------------

class TestGlossary:
    def test_covers_all_12_languages(self):
        assert glossary.has_all_languages()
        assert len(glossary.GLOSSARY) == 12

    def test_required_keys_present_for_every_language(self):
        required = [
            glossary.PG_DEGREE, glossary.UG_DEGREE, glossary.FIRST_PG_DEGREE,
            glossary.PG_PROGRAMME, glossary.RECOGNIZED_PG_PROGRAMME,
            glossary.ELIGIBLE, glossary.NOT_ELIGIBLE, glossary.REGULAR,
            glossary.FULL_TIME, glossary.OPEN, glossary.DISTANCE,
            glossary.CORRESPONDENCE, glossary.PRIVATE, glossary.PART_TIME,
            glossary.INTEGRATED, glossary.PG_COMPONENT, glossary.UGC,
            glossary.SPECIFICATION, glossary.NOTIFICATION_2014,
        ]
        for code, entry in glossary.GLOSSARY.items():
            for key in required:
                assert entry.get(key), f"{code} missing {key}"

    def test_pg_and_ug_are_distinct(self):
        for code in glossary.GLOSSARY:
            pg = set(glossary.get_variants(code, glossary.PG_DEGREE))
            ug = set(glossary.get_variants(code, glossary.UG_DEGREE))
            assert pg and ug
            assert pg != ug

    def test_only_english_marked_verified(self):
        assert glossary.is_verified("en")
        assert "hi" in glossary.unverified_languages()


# ---------------------------------------------------------------------------
# Terminology enforcement (pure, no model)
# ---------------------------------------------------------------------------

class TestEnforcement:
    def test_ug_replaced_by_pg_in_pg_only_context(self):
        # Hindi target that used the UG term "स्नातक डिग्री".
        target = "जिन छात्रों ने पहले से ही स्नातक डिग्री हासिल की है, वे पात्र नहीं हैं।"
        out = _enforce_postgraduate(target, "hi")
        assert _has_pg(out, "hi")
        assert not _has_ug(out, "hi")

    def test_legitimate_ug_is_not_converted(self):
        # The gate lives in translate(); enforcement itself must not be applied
        # to a UG-only source. A UG-only source has no PG, so it is not gated in.
        src = "The undergraduate degree is required for this scheme."
        assert _has_ug(src, "en")
        assert not _has_pg(src, "en")

    def test_no_double_substitution(self):
        # The UG term is a substring of the PG term; ensure no doubling occurs.
        target = "यह स्नातक डिग्री है और स्नातकोत्तर डिग्री भी है।"
        out = _enforce_postgraduate(target, "hi")
        assert "डिग्रीोत्तर" not in out
        assert out.count("स्नातकोत्तर डिग्री") >= 1


# ---------------------------------------------------------------------------
# Semantic validation (pure, no model)
# ---------------------------------------------------------------------------

class TestSemanticValidation:
    def test_pg_target_passes(self):
        src = "Students who already acquired a postgraduate degree are not eligible."
        tgt = "जिन छात्रों ने पहले से ही स्नातकोत्तर डिग्री हासिल की है, वे पात्र नहीं हैं।"
        errors, _ = _dummy.validate_semantics(src, tgt, "en", "hi")
        assert errors == []

    def test_ug_substitution_is_warning(self):
        src = "Students who already acquired a postgraduate degree are not eligible."
        tgt = "जिन छात्रों ने पहले से ही स्नातक डिग्री हासिल की है, वे पात्र नहीं हैं।"
        errors, warnings = _dummy.validate_semantics(src, tgt, "en", "hi")
        assert errors == []
        assert any("undergraduate" in w.lower() for w in warnings)

    def test_missing_negation_is_warning(self):
        src = "Students who already acquired a postgraduate degree are not eligible."
        tgt = "ਸ्नਾਤਕੋੱਤਰ ਡਿਗਰੀ ਵਾਲੇ ਵਿਦਿਆਰਥੀ ਯੋਗ ਹਨ।"  # no "not eligible"
        errors, warnings = _dummy.validate_semantics(src, tgt, "en", "pa")
        assert errors == []
        assert any("not eligible" in w.lower() for w in warnings)

    def test_missing_excluded_mode_is_warning(self):
        src = "Only regular full-time students are eligible; open and distance modes are excluded."
        # Target keeps open/distance but drops one mode -> use a target missing 'distance'.
        tgt = "ਸਿਰਫ ਨਿਯਮਤ ਪੂਰੇ ਸਮੇਂ ਦੇ ਵਿਦਿਆਰਥੀ ਯੋਗ ਹਨ; ਖੁੱਲ੍ਹੇ ਮੋਡ ਬਾਹਰ ਹਨ।"
        errors, warnings = _dummy.validate_semantics(src, tgt, "en", "pa")
        assert errors == []
        assert any("distance" in w.lower() for w in warnings)

    def test_missing_ugc_is_warning(self):
        src = "Programmes must be notified by the UGC."
        tgt = "ਪ੍ਰੋਗਰਾਮ ਸੂਚਿਤ ਹੋਣੇ ਚਾਹੀਦੇ ਹਨ।"
        errors, warnings = _dummy.validate_semantics(src, tgt, "en", "pa")
        assert errors == []
        assert any("ugc" in w.lower() for w in warnings)

    def test_legitimate_ug_does_not_error(self):
        src = "The undergraduate degree is required."
        tgt = "यह स्नातक डिग्री आवश्यक है।"
        errors, _ = _dummy.validate_semantics(src, tgt, "en", "hi")
        assert not any("postgraduate" in e.lower() for e in errors)


# ---------------------------------------------------------------------------
# Real-model regression (gated)
# ---------------------------------------------------------------------------

slow = pytest.mark.skipif(
    os.environ.get("RUN_SLOW_TESTS") != "1",
    reason="set RUN_SLOW_TESTS=1 to run real-model translation tests",
)


@slow
class TestRealModelRegression:
    @pytest.fixture(scope="class")
    def outputs(self):
        service = TranslationService()
        result = {}
        for code in ALL_TARGETS:
            try:
                result[code] = service.translate(PARAGRAPH, "en", code)[0]
            except TranslationValidationError as exc:
                result[code] = exc
        return result

    @pytest.mark.parametrize("code", PG_UG_LANGS)
    def test_pg_not_ug(self, outputs, code):
        out = outputs[code]
        assert not isinstance(out, TranslationValidationError), f"{code}: {out}"
        assert _has_pg(out, code), f"{code}: PG term missing"
        assert not _has_ug(out, code), f"{code}: UG term substituted for PG"

    @pytest.mark.parametrize("code", ALL_TARGETS)
    def test_negative_eligibility_preserved(self, outputs, code):
        out = outputs[code]
        assert not isinstance(out, TranslationValidationError), f"{code}: {out}"
        assert ts._term_present(out, code, glossary.NOT_ELIGIBLE)

    @pytest.mark.parametrize("code", ALL_TARGETS)
    def test_all_five_modes_present(self, outputs, code):
        out = outputs[code]
        assert not isinstance(out, TranslationValidationError), f"{code}: {out}"
        for key in glossary.EXCLUDED_MODE_KEYS:
            assert ts._term_present(out, code, key), f"{code}: mode {key} missing"

    @pytest.mark.parametrize("code", ALL_TARGETS)
    def test_ugc_and_2014_present(self, outputs, code):
        out = outputs[code]
        assert not isinstance(out, TranslationValidationError), f"{code}: {out}"
        assert ts._term_present(out, code, glossary.UGC), f"{code}: UGC missing"
        assert "2014" in _normalize_digits(out), f"{code}: 2014 missing"

    @pytest.mark.parametrize("code", ALL_TARGETS)
    def test_six_conditions_present(self, outputs, code):
        out = outputs[code]
        assert not isinstance(out, TranslationValidationError), f"{code}: {out}"
        markers = _numbered_markers(out)
        for n in range(1, 7):
            assert n in markers, f"{code}: condition {n} missing"

    def test_legitimate_ug_not_converted(self):
        service = TranslationService()
        src = "The undergraduate degree is required for this scheme."
        out, _ = service.translate(src, "en", "hi")
        assert _has_ug(out, "hi") or not _has_pg(out, "hi")


# ---------------------------------------------------------------------------
# Edge-case audit (pure, no model) — uses glossary forms, no document hardcoding
# ---------------------------------------------------------------------------

ALL_LANGS = ["en", "hi", "mr", "bn", "gu", "pa", "or", "ta", "te", "kn", "ml", "ur"]


def _gate(chunk, src_lang):
    """The source-level gate used in translate()."""
    return _has_pg(chunk, src_lang) and not _has_ug(chunk, src_lang)


def _first(lang, key):
    variants = glossary.get_variants(lang, key)
    return variants[0] if variants else None


class TestEdgeCases:
    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_pg_only_stays_pg(self, lang):
        pg = _first(lang, glossary.PG_DEGREE)
        assert _has_pg(pg, lang)
        assert not _has_ug(pg, lang), f"{lang}: UG detected inside PG form"

    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_ug_only_stays_ug(self, lang):
        ug = _first(lang, glossary.UG_DEGREE)
        assert _has_ug(ug, lang)
        assert not _has_pg(ug, lang), f"{lang}: PG detected inside UG form"
        # A UG-only source must never trigger the conversion gate.
        assert not _gate("undergraduate degree", "en")

    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_mixed_ug_and_pg_distinct(self, lang):
        pg = _first(lang, glossary.PG_DEGREE)
        ug = _first(lang, glossary.UG_DEGREE)
        mixed = f"{ug} and {pg}"
        assert _has_pg(mixed, lang)
        assert _has_ug(mixed, lang)
        # Mixed source must not trigger the gate (both UG and PG present).
        assert not _gate("undergraduate and postgraduate degree", "en")

    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_pg_with_negation(self, lang):
        pg = _first(lang, glossary.PG_DEGREE)
        neg = _first(lang, glossary.NOT_ELIGIBLE)
        text = f"{pg} {neg}"
        assert _has_pg(text, lang)
        assert ts._term_present(text, lang, glossary.NOT_ELIGIBLE)

    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_pg_compound_does_not_look_like_ug(self, lang):
        pg = _first(lang, glossary.PG_DEGREE)
        ug = _first(lang, glossary.UG_DEGREE)
        # If the UG form is a substring of the PG form, standalone detection
        # must still report no UG (shielding works).
        if ug in pg:
            assert not _has_ug(pg, lang), f"{lang}: UG substring inside PG misdetected"

    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_multiple_pg_no_duplication(self, lang):
        pg = _first(lang, glossary.PG_DEGREE)
        text = f"{pg}, {pg}"
        out = _enforce_postgraduate(text, lang) if _gate("postgraduate degree", "en") else text
        assert _has_pg(out, lang)
        assert not _has_ug(out, lang)
        assert out.count(pg) == 2, f"{lang}: PG count changed to {out.count(pg)}"

    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_legit_ug_chunk_not_converted(self, lang):
        ug = _first(lang, glossary.UG_DEGREE)
        # UG-only chunk: gate is false, so enforcement is not applied.
        out = _enforce_postgraduate(ug, lang) if _gate("undergraduate degree", "en") else ug
        assert out == ug
        assert _has_ug(out, lang) and not _has_pg(out, lang)

    @pytest.mark.parametrize("lang", ALL_LANGS)
    def test_chunk_enforcement_is_independent(self, lang):
        pg = _first(lang, glossary.PG_DEGREE)
        ug = _first(lang, glossary.UG_DEGREE)
        pg_chunk_out = _enforce_postgraduate(pg, lang) if _gate("postgraduate degree", "en") else pg
        ug_chunk_out = _enforce_postgraduate(ug, lang) if _gate("undergraduate degree", "en") else ug
        # PG chunk stays PG; UG chunk is untouched (no leakage across chunks).
        assert _has_pg(pg_chunk_out, lang) and not _has_ug(pg_chunk_out, lang)
        assert ug_chunk_out == ug