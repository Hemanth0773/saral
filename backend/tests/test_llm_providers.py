"""
Tests for LLM provider selection and fallback (no real API calls).

All provider HTTP is avoided: selection only instantiates providers (no network
in __init__), and fallback tests use instance-level stubs that raise/return.
"""

import asyncio

import pytest

from app.core.config import settings
from app.services import llm_retry
from app.services.llm_service import (
    get_llm_provider,
    _build_provider_chain,
    _simplify_with_fallback,
    GeminiProvider,
    GroqProvider,
    OpenRouterProvider,
    OpenAIProvider,
    MockProvider,
    LLMAuthenticationError,
    LLMRateLimitError,
    LLMTransientError,
)


@pytest.fixture
def cfg(monkeypatch):
    """Reset all provider settings to a known baseline (auto, no keys)."""
    monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    return settings


class TestProviderSelection:
    def test_gemini_only(self, cfg):
        cfg.GEMINI_API_KEY = "dummy-gemini"
        assert isinstance(get_llm_provider(), GeminiProvider)

    def test_groq_only(self, cfg):
        cfg.GROQ_API_KEY = "dummy-groq"
        assert isinstance(get_llm_provider(), GroqProvider)

    def test_openrouter_only(self, cfg):
        cfg.OPENROUTER_API_KEY = "dummy-openrouter"
        assert isinstance(get_llm_provider(), OpenRouterProvider)

    def test_all_three_prefers_gemini(self, cfg):
        cfg.GEMINI_API_KEY = "g"
        cfg.GROQ_API_KEY = "r"
        cfg.OPENROUTER_API_KEY = "o"
        assert isinstance(get_llm_provider(), GeminiProvider)

    def test_no_provider_uses_mock(self, cfg):
        assert isinstance(get_llm_provider(), MockProvider)

    def test_mock_not_used_when_configured(self, cfg):
        cfg.GROQ_API_KEY = "dummy-groq"
        assert not isinstance(get_llm_provider(), MockProvider)

    def test_openai_explicit(self, cfg):
        cfg.LLM_PROVIDER = "openai"
        cfg.LLM_API_KEY = "dummy-openai"
        assert isinstance(get_llm_provider(), OpenAIProvider)


class TestFallbackChain:
    def test_chain_order_gemini_groq_openrouter(self, cfg):
        cfg.GEMINI_API_KEY = "g"
        cfg.GROQ_API_KEY = "r"
        cfg.OPENROUTER_API_KEY = "o"
        provider = get_llm_provider()
        chain = _build_provider_chain(provider)
        assert [type(p) for p in chain] == [
            GeminiProvider,
            GroqProvider,
            OpenRouterProvider,
        ]

    def test_chain_skips_unconfigured(self, cfg):
        cfg.GROQ_API_KEY = "r"
        provider = get_llm_provider()  # Groq
        chain = _build_provider_chain(provider)
        assert [type(p) for p in chain] == [GroqProvider]


class TestRuntimeFallback:
    def _policy(self):
        # max_attempts=1 keeps the test fast (no retry sleep) while still
        # allowing the next provider in the same round to be tried.
        return llm_retry.RetryPolicy(max_attempts=1)

    def test_rate_limit_falls_back_to_next(self, cfg):
        cfg.GEMINI_API_KEY = "g"
        cfg.GROQ_API_KEY = "r"
        gemini, groq = GeminiProvider(), GroqProvider()

        def _raise(*_a, **_k):
            raise LLMRateLimitError("rate limited")

        gemini.simplify_text = _raise
        groq.simplify_text = lambda text, grade: "ok-from-groq"

        text, _structured, failed, used = asyncio.run(
            _simplify_with_fallback("hello", 5, [gemini, groq], self._policy(), None, False)
        )
        assert text == "ok-from-groq"
        assert used is groq
        assert failed == 1

    def test_timeout_falls_back_to_next(self, cfg):
        cfg.GEMINI_API_KEY = "g"
        cfg.GROQ_API_KEY = "r"
        gemini, groq = GeminiProvider(), GroqProvider()

        def _raise(*_a, **_k):
            raise LLMTransientError("503 overloaded")

        gemini.simplify_text = _raise
        groq.simplify_text = lambda text, grade: "ok-from-groq"

        text, _structured, _failed, used = asyncio.run(
            _simplify_with_fallback("hello", 5, [gemini, groq], self._policy(), None, False)
        )
        assert text == "ok-from-groq"
        assert used is groq

    def test_invalid_key_is_permanent(self, cfg):
        # Authentication failures are permanent by design: they are not retried
        # and do not silently fall back to mock content.
        cfg.GEMINI_API_KEY = "g"
        gemini = GeminiProvider()

        def _raise(*_a, **_k):
            raise LLMAuthenticationError("invalid key")

        gemini.simplify_text = _raise
        with pytest.raises(LLMAuthenticationError):
            asyncio.run(
                _simplify_with_fallback("hello", 5, [gemini], self._policy(), None, False)
            )

    def test_all_fail_raises_not_mock(self, cfg):
        cfg.GEMINI_API_KEY = "g"
        gemini = GeminiProvider()

        def _raise(*_a, **_k):
            raise LLMTransientError("down")

        gemini.simplify_text = _raise
        with pytest.raises(Exception):
            asyncio.run(
                _simplify_with_fallback("hello", 5, [gemini], self._policy(), None, False)
            )