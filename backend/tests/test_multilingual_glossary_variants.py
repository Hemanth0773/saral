"""Regression tests for language-specific glossary variants found in the audit.

Each case is a legitimate surface form the NLLB model actually produced; the
validator must accept it. Genuine omissions must still fail.
"""

import pytest

from app.core import glossary
from app.services.translation_service import (
    _has_pg,
    _has_ug,
    _term_present,
    TranslationService,
)


def _validate(src: str, tgt: str, lang: str):
    return TranslationService.validate_semantics(
        TranslationService.__new__(TranslationService), src, tgt, "en", lang
    )


@pytest.mark.parametrize(
    "lang,key,variant",
    [
        ("kn", glossary.FULL_TIME, "ಪೂರ್ಣ ಸಮಯ"),
        ("ta", glossary.DISTANCE, "தொலைநிலை"),
        ("ml", glossary.DISTANCE, "വിദൂര"),
        ("mr", glossary.DISTANCE, "दूरस्थ"),
        ("mr", glossary.PRIVATE, "खाजगी"),
        ("bn", glossary.DISTANCE, "দূরবর্তী"),
        ("pa", glossary.DISTANCE, "ਡਿਸਟੈਂਸ"),
        ("or", glossary.DISTANCE, "ଦୂର"),
        ("or", glossary.PRIVATE, "ବ୍ୟକ୍ତିଗତ"),
        ("ur", glossary.DISTANCE, "دور دراز"),
        ("ur", glossary.UGC, "جی سی"),
    ],
)
def test_legitimate_variant_recognized(lang, key, variant):
    assert _term_present(variant, lang, key) is True


def test_existing_variants_preserved():
    assert _term_present("दूरस्थ", "mr", glossary.DISTANCE)
    assert _term_present("खासगी", "mr", glossary.PRIVATE)
    assert _term_present("দূরত্ব", "bn", glossary.DISTANCE)
    assert _term_present("ਦੂਰੀ", "pa", glossary.DISTANCE)
    assert _term_present("ଦୂରତା", "or", glossary.DISTANCE)
    assert _term_present("தூர", "ta", glossary.DISTANCE)
    assert _term_present("അകലെ", "ml", glossary.DISTANCE)
    assert _term_present("فاصلہ", "ur", glossary.DISTANCE)
    assert _term_present("ಪೂರ್ಣಾವಧಿ", "kn", glossary.FULL_TIME)


def test_genuine_missing_distance_still_fails():
    src = "If you study through distance learning, you cannot apply."
    tgt = "మీరు ఆన్‌లైన్‌లో చదువుతుంటే దరఖాస్తు చేయలేరు."
    errors, _ = _validate(src, tgt, "te")
    assert any("distance" in e.lower() for e in errors)


def test_genuine_missing_ugc_still_fails():
    src = "The University Grants Commission announces the degrees."
    tgt = "यह विश्वविद्यालय द्वारा घोषित किया जाता है।"
    errors, _ = _validate(src, tgt, "mr")
    assert any("ugc" in e.lower() for e in errors)


def test_postgraduate_undergraduate_detection_intact():
    assert _has_pg("स्नातकोत्तर पाठ्यक्रम", "hi") is True
    assert _has_ug("स्नातकोत्तर पाठ्यक्रम", "hi") is False
    assert _has_ug("स्नातक डिग्री", "hi") is True