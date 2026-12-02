"""Regression tests for Hindi postgraduate/undergraduate validation.

These lock in the fix for the substring collision where the undergraduate
term "स्नातक" is contained inside the postgraduate term "स्नातकोत्तर".
"""

from app.core import glossary
from app.services.translation_service import (
    _has_pg,
    _has_ug,
    _number_key,
    _numbers,
    _term_present,
    TranslationService,
)


def _validate(src: str, tgt: str):
    return TranslationService.validate_semantics(
        TranslationService.__new__(TranslationService), src, tgt, "en", "hi"
    )


def test_unlisted_postgraduate_programme_is_not_undergraduate():
    text = "आवेदक के पास स्नातकोत्तर पाठ्यक्रम होना चाहिए।"
    assert _has_pg(text, "hi") is True
    assert _has_ug(text, "hi") is False


def test_postgraduate_degree_form_passes_validation():
    src = "The applicant must hold a postgraduate degree."
    tgt = "आवेदक के पास स्नातकोत्तर की डिग्री होनी चाहिए।"
    errors, _ = _validate(src, tgt)
    assert errors == []


def test_genuine_undergraduate_is_still_detected():
    assert _has_ug("आवेदक के पास स्नातक डिग्री है।", "hi") is True
    src = "The applicant must hold a postgraduate degree."
    tgt = "आवेदक के पास स्नातक डिग्री है।"
    errors, _ = _validate(src, tgt)
    assert any("undergraduate" in e.lower() for e in errors)


def test_specification_variant_accepted():
    assert _term_present("डिग्री विनिर्देश", "hi", glossary.SPECIFICATION) is True
    assert _term_present("डिग्री अधिसूचना", "hi", glossary.SPECIFICATION) is True


def test_ugc_variant_accepted():
    text = "पात्रता विश्वविद्यालय अनुदान आयोग द्वारा विनियमित है।"
    assert _term_present(text, "hi", glossary.UGC) is True
    errors, _ = _validate("governed by the University Grants Commission", text)
    assert not any("ugc" in e.lower() for e in errors)


def test_regular_full_time_variants_in_context():
    assert _term_present("नियमित छात्र", "hi", glossary.REGULAR) is True
    assert _term_present("सामान्य छात्र", "hi", glossary.REGULAR) is True
    assert _term_present("पूर्णकालिक छात्र", "hi", glossary.FULL_TIME) is True
    assert _term_present("पूर्ण समय छात्र", "hi", glossary.FULL_TIME) is True


def test_postgraduate_and_undergraduate_together_still_detected():
    text = "स्नातकोत्तर और स्नातक दोनों पात्र हैं।"
    assert _has_pg(text, "hi") is True
    assert _has_ug(text, "hi") is True


def test_private_transliteration_recognized():
    assert _term_present("प्राइवेट मोड", "hi", glossary.PRIVATE) is True
    assert _term_present("निजी मोड", "hi", glossary.PRIVATE) is True


def test_part_time_transliteration_recognized():
    assert _term_present("पार्ट टाइम मोड", "hi", glossary.PART_TIME) is True
    assert _term_present("पार्ट-टाइम मोड", "hi", glossary.PART_TIME) is True
    assert _term_present("अंशकालिक मोड", "hi", glossary.PART_TIME) is True


def test_ugc_dotted_and_spaced_recognized():
    assert _term_present("यू.जी.सी. द्वारा", "hi", glossary.UGC) is True
    assert _term_present("यू जी सी द्वारा", "hi", glossary.UGC) is True
    assert _term_present("यूजीसी द्वारा", "hi", glossary.UGC) is True
    assert _term_present("विश्वविद्यालय अनुदान आयोग द्वारा", "hi", glossary.UGC) is True


def test_genuine_missing_conditions_still_fail():
    src = (
        "Private and part-time candidates are not eligible. "
        "Eligibility is governed by the University Grants Commission."
    )
    tgt = "केवल नियमित छात्र पात्र हैं।"
    errors, _ = _validate(src, tgt)
    joined = " ".join(errors).lower()
    assert "private" in joined
    assert "part_time" in joined
    assert "ugc" in joined


def test_number_normalization_unchanged():
    assert _number_key("2014") == "2014"
    assert _number_key("2,014") == "2014"
    # Digit-script normalisation happens in _numbers (via _normalize_digits),
    # then _number_key canonicalises the value.
    assert _numbers("२०१४") == ["2014"]
    assert _number_key(_numbers("२०१४")[0]) == "2014"
    assert _numbers("31 दिसंबर २०१४") == ["31", "2014"]