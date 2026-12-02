"""Regression tests for the false-positive validation fixes.

These cover three independent corrections:
  A. detect_missing_rules must not report a rule whose words survive in a
     different surface form (programmes -> program, component -> part).
  B. Hindi glossary/number checks must accept the surface forms NLLB actually
     produces (खुली / दूरस्थ / योग्य नहीं, and 2,014 vs 2014).
  C. Structured Gemini JSON may arrive wrapped in a code fence or prose.
"""

from app.core import glossary
from app.services.llm_service import _parse_json_response
from app.services.text_fidelity import _stem, detect_missing_rules
from app.services.translation_service import _number_key


class TestIssueAStemming:
    def test_stem_normalises_programme_and_simple_plurals(self):
        assert _stem("programmes") == "program"
        assert _stem("programme") == "program"
        assert _stem("program") == "program"
        assert _stem("boxes") == "box"
        assert _stem("scholarships") == "scholarship"

    def test_reworded_integrated_rule_is_not_reported(self):
        original = (
            "In case of integrated programmes, the scholarship shall be given "
            "for PG component only."
        )
        simplified = (
            "If your program is an integrated program (meaning it combines "
            "different levels), the scholarship will only cover the "
            "postgraduate (PG) part."
        )

        assert detect_missing_rules(original, simplified) == []


class TestIssueBHindiForms:
    def test_number_key_ignores_commas_and_leading_zeros(self):
        assert _number_key("2,014") == "2014"
        assert _number_key("02014") == "2014"
        assert _number_key("2014") == "2014"

    def test_hindi_glossary_covers_nllb_surface_forms(self):
        assert "खुली" in glossary.get_variants("hi", glossary.OPEN)
        assert "दूरस्थ" in glossary.get_variants("hi", glossary.DISTANCE)
        assert "योग्य नहीं" in glossary.get_variants("hi", glossary.NOT_ELIGIBLE)


class TestIssueCJsonExtraction:
    def test_structured_json_in_code_fence(self):
        fenced = "```json\n{\"simplified_text\": \"hi\", \"key_terms\": []}\n```"
        assert _parse_json_response(fenced)["simplified_text"] == "hi"

    def test_structured_json_wrapped_in_prose(self):
        assert _parse_json_response('Here you go: {"a": 1} thanks') == {"a": 1}

    def test_non_json_still_raises(self):
        import json

        try:
            _parse_json_response("not json at all")
        except json.JSONDecodeError:
            return
        raise AssertionError("expected json.JSONDecodeError")