"""Tests for Gemini structured simplification output and fallback."""

import asyncio
import json
from unittest.mock import MagicMock, patch

import pytest

import app.services.llm_service as llm
from app.services.llm_service import _parse_json_response


def _provider():
    with patch.object(llm.settings, "GEMINI_API_KEY", "test-key"), \
         patch.object(llm.settings, "LLM_API_KEY", "test-key"):
        return llm.GeminiProvider()


def _gemini_response(text: str, finish: str = "STOP") -> MagicMock:
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = {
        "candidates": [
            {"content": {"parts": [{"text": text}]}, "finishReason": finish}
        ]
    }
    return resp


def test_structured_json_parses_and_preserves_fields():
    payload = {
        "simplified_text": "Simplified body.",
        "key_terms": ["scholarship"],
        "sections": [{"title": "Eligibility", "simplified_text": "Simplified body."}],
    }
    provider = _provider()
    with patch.object(llm.httpx.Client, "post", return_value=_gemini_response(json.dumps(payload))) as mp:
        out = provider.generate_structured_simplification("Original text", 5)

    assert out["simplified_text"] == "Simplified body."
    assert out["key_terms"] == ["scholarship"]
    assert out["sections"][0]["title"] == "Eligibility"

    sent = mp.call_args.kwargs["json"]
    cfg = sent["generationConfig"]
    assert cfg["responseMimeType"] == "application/json"
    assert cfg["responseSchema"]["type"] == "OBJECT"
    assert cfg["maxOutputTokens"] >= 4096
    system_text = sent["contents"][0]["parts"][0]["text"]
    assert "JSON object" in system_text
    assert "Return only the simplified text" not in system_text


def test_markdown_fenced_json_is_handled():
    fenced = "```json\n{\"simplified_text\": \"Body\", \"key_terms\": [], \"sections\": []}\n```"
    provider = _provider()
    with patch.object(llm.httpx.Client, "post", return_value=_gemini_response(fenced)):
        out = provider.generate_structured_simplification("Original text", 5)
    assert out["simplified_text"] == "Body"


def test_invalid_json_raises_service_error():
    provider = _provider()
    with patch.object(llm.httpx.Client, "post", return_value=_gemini_response("not json at all")):
        with pytest.raises(llm.LLMServiceError):
            provider.generate_structured_simplification("Original text", 5)


def test_truncated_json_without_closing_brace_raises():
    truncated = '{"simplified_text": "Body", "sections": ['
    provider = _provider()
    with patch.object(llm.httpx.Client, "post", return_value=_gemini_response(truncated, finish="MAX_TOKENS")):
        with pytest.raises(llm.LLMServiceError):
            provider.generate_structured_simplification("Original text", 5)


def test_fallback_to_regular_on_structured_failure():
    class FakeProvider:
        provider_name = "Gemini"

        def generate_structured_simplification(self, text, target_grade_level):
            raise llm.LLMServiceError("non-JSON")

        def simplify_text(self, text, target_grade_level):
            return "regular simplified text"

    text, structured = asyncio.run(llm._try_provider(FakeProvider(), "Original", 5, True))
    assert text == "regular simplified text"
    assert structured is None


def test_regular_system_prompt_unchanged():
    regular = llm.LLMProvider.__new__(llm.LLMProvider)._get_system_prompt(structured=False)
    structured = llm.LLMProvider.__new__(llm.LLMProvider)._get_system_prompt(structured=True)
    assert "Return only the simplified text without commentary." in regular
    assert "Use Markdown for headings" in regular
    assert "Return only the simplified text without commentary." not in structured
    assert "JSON object" in structured