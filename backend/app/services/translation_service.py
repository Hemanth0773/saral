"""
Translation service using Facebook's NLLB model for multilingual translation.
Supports 12 Indian languages.

Pipeline (long / structured inputs):

* Structure is parsed from the source (optional heading + numbered items +
  un-numbered text). Numbered markers are NEVER trusted to the model: item
  bodies are translated without the number and the markers are re-attached by
  code, so "1." / "2." can never be dropped.
* Every body is translated one sentence at a time (sentence-level chunking for
  ALL languages) and joined back in order.
* Fragile tokens (numbers/years, "30 years of age", acronyms UGC/PG/UG, quoted
  titles, excluded-mode and full-time terms) are replaced with neutral
  placeholders before translation and restored after. NLLB copies "__P0__"
  style tokens through; a tolerant restore + residue cleanup handles partial
  copies.
* After each sentence is translated it is checked (residue, length ratio,
  repeated n-grams, number/acronym overlap). Bad sentences are retried with
  different generation settings, then clause-split, then a greedy decode; a
  glossary/number fallback preserves meaning as a last resort.
* Only truly broken output raises TranslationValidationError: empty output,
  wrong target script, or output dominated by repetition/garbage after
  retries. Missing numbers / terminology / markers become non-fatal warnings
  carried in the response metadata (``warnings``).
"""

import logging
import math
import os
import re
import time
import unicodedata
import uuid
from typing import Dict, List, Optional, Tuple

import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

from app.core.config import settings
from app.core.logging import get_logger
from app.core.languages import (
    get_language_by_code,
    get_supported_language_codes,
    SUPPORTED_LANGUAGES,
)
from app.schemas.translation import (
    TranslationRequest,
    TranslationResponse,
    BatchTranslationRequest,
    BatchTranslationResponse
)
from app.services.text_fidelity import strip_document_artifacts
from app.core import glossary

logger = get_logger(__name__)


class TranslationServiceError(Exception):
    """Base exception for translation service errors"""


class TranslationModelNotLoadedError(TranslationServiceError):
    """Exception raised when translation model fails to load"""


class TranslationValidationError(TranslationServiceError):
    """
    Raised when a translation cannot be verified as complete and faithful.

    The route turns this into a clear 422 error instead of returning text that
    may silently drop or reverse an eligibility condition.
    """
    def __init__(self, message: str, issues: Optional[List[str]] = None):
        super().__init__(message)
        self.issues = issues or []


# A single chunk must stay comfortably below the model's 512 token limit so
# that generation has room to produce the full translation of the chunk.
MAX_TOKENS_PER_CHUNK = 450

# Neutral placeholder swapped in for fragile tokens before translation.
# Verified empirically: NLLB copies "__P0__"-style tokens through unchanged.
_PLACEHOLDER_FMT = "__P{}__"
_PLACEHOLDER_RE = re.compile(r"__P\d+__")

# A numbered condition marker: "1.", "2)", "(3)", "4 -" at the start of a line
# or after whitespace. Used to split a document into its numbered conditions.
_NUMBERED_MARKER_SPLIT_RE = re.compile(
    r"(?=(?:^|(?<=\s))(?:\(\d{1,2}\)|\d{1,2}[.)\-]))"
)

# Captures the leading number of a chunk so numbering can be preserved.
_LEADING_NUMBER_RE = re.compile(r"^\s*\(?(\d{1,2})\)?\s*[.)\-]")

# Any number in the text (dates, ages, amounts, section numbers).
_NUMBER_RE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")

# A numbered-item marker: "1." / "2)" at string start, after whitespace, or
# after a colon (heading glue). Does NOT match "30 years", "2014,", "3.14".
_ITEM_MARKER_RE = re.compile(r"(?:^|(?<=[\s:]))(\d{1,2})[.)]\s+")

# A heading line such as "ELIGIBILITY:".
_HEADING_RE = re.compile(r"^[A-Za-z][A-Za-z\s]{1,30}:\s*$")

# Unicode digit ranges for the 12 supported scripts, mapped to ASCII 0-9.
_DIGIT_RANGES = [
    (0x0660, 0x0669),  # Arabic-Indic (Urdu)
    (0x06F0, 0x06F9),  # Extended Arabic-Indic
    (0x0966, 0x096F),  # Devanagari (Hindi, Marathi)
    (0x09E6, 0x09EF),  # Bengali
    (0x0A66, 0x0A6F),  # Gurmukhi (Punjabi)
    (0x0AE6, 0x0AEF),  # Gujarati
    (0x0B66, 0x0B6F),  # Odia
    (0x0BE6, 0x0BEF),  # Tamil
    (0x0C66, 0x0C6F),  # Telugu
    (0x0CE6, 0x0CEF),  # Kannada
    (0x0D66, 0x0D6F),  # Malayalam
]

# Target-script Unicode ranges, used to detect output that ended up in the
# wrong script.
_TARGET_SCRIPT_RANGES: Dict[str, List[Tuple[int, int]]] = {
    "hi": [(0x0900, 0x097F)],
    "mr": [(0x0900, 0x097F)],
    "bn": [(0x0980, 0x09FF)],
    "pa": [(0x0A00, 0x0A7F)],
    "gu": [(0x0A80, 0x0AFF)],
    "or": [(0x0B00, 0x0B7F)],
    "ta": [(0x0B80, 0x0BFF)],
    "te": [(0x0C00, 0x0C7F)],
    "kn": [(0x0C80, 0x0CFF)],
    "ml": [(0x0D00, 0x0D7F)],
    "ur": [(0x0600, 0x06FF), (0x0750, 0x077F)],
}

# Words meaning "or", used to re-join mode-list clauses translated separately.
_OR_WORDS: Dict[str, str] = {
    "en": "or", "hi": "या", "mr": "किंवा", "bn": "অথবা", "pa": "ਜਾਂ",
    "gu": "અથવા", "or": "କି", "ta": "அல்ல", "te": "లేదా", "kn": "ಅಥವ",
    "ml": "അല്ലെങ്കിൽ", "ur": "یا",
}

# English loanwords accepted for excluded-mode and full-time checks, and the
# glossary key each maps to (so a shielded English token can be restored as the
# native-script glossary term).
_MODE_ENGLISH_LITERALS: Dict[str, List[str]] = {
    glossary.PART_TIME: ["part-time", "part time"],
    glossary.OPEN: ["online"],
    glossary.CORRESPONDENCE: ["mail"],
    glossary.PRIVATE: ["private", "privately"],
    glossary.FULL_TIME: ["full-time", "full time"],
}
_MODE_TOKEN_TO_KEY: Dict[str, str] = {
    "online": glossary.OPEN,
    "mail": glossary.CORRESPONDENCE,
    "private": glossary.PRIVATE,
    "privately": glossary.PRIVATE,
    "part-time": glossary.PART_TIME,
    "part time": glossary.PART_TIME,
    "full-time": glossary.FULL_TIME,
    "full time": glossary.FULL_TIME,
}


def _english_literal_present(text: str, key: str) -> bool:
    """True when the English loanword form of a mode/full-time concept appears."""
    norm = _normalize_digits(text)
    for lit in _MODE_ENGLISH_LITERALS.get(key, []):
        if re.search(r"\b" + re.escape(lit) + r"\b", norm, re.IGNORECASE):
            return True
    return False


# Error prefixes that are always fatal: the output cannot be presented as
# accurate. Everything else (missing numbers, terminology, markers) is repaired
# and, if still missing, reported as a warning.
_FATAL_ERROR_PREFIXES = (
    "The translation is empty",
    "chunk(s) produced no translation",
    "wrong script",
    "repeats",
    "looped",
)

# Shielding pattern: quoted titles first, then "N years (of age)" as a unit,
# then numbers/years, acronyms, and the critical eligibility mode / full-time
# terms. The first matching alternative wins at each position.
_SHIELD_RE = re.compile(
    r"\u201c[^\u201d]*\u201d"      # “...”
    r"|\u2018[^\u2019]*\u2019"      # ‘...’
    r'|"[^\"]*"'                   # "..."
    r"|'[^']*'"                     # '...'
    r"|\b\d{1,3}\s+years?\s+of\s+age\b"  # "30 years of age" as a unit
    r"|\b\d{1,3}\s+years?\b"            # "30 years"
    r"|\b\d+(?:,\d{3})*(?:\.\d+)?"      # numbers / years / ages
    r"|\b(?:UGC|PG|UG)\b"               # acronyms
    r"|\b(?:online|mail|private)\b"      # excluded study modes
    r"|\b(?:part.time|part time|full.time|full time)\b"
    r"|\bRegular/Full Time\b",           # exact eligibility phrase
    re.IGNORECASE,
)

# Residue / garbage patterns stripped from model output.
_RESIDUE_RE = re.compile(
    r"__P\s*\d+__|_p\s*\d+__|\[\[\s*\d+\s*\]\]|⟦\s*\d+\s*⟧|<0>|XQ0X",
    re.IGNORECASE,
)
_ELLIPSIS_RE = re.compile(r"(?:\.\s*){3,}|…+")
_UNDERSCORE_RE = re.compile(r"_{2,}")
_READMORE_RE = re.compile(r"\bRead more about:?", re.IGNORECASE)
_ROMAN_PAREN_RE = re.compile(r"\((?:i|ii|iii|iv|v|vi)\)", re.IGNORECASE)
_REPEAT4_RE = re.compile(r"(\b\w{3,}\b)(?:\W+\1){2,}", re.IGNORECASE)


def _normalize_digits(text: str) -> str:
    """Map native-script digits to ASCII so numbers can be compared."""
    chars = []
    for ch in text:
        code = ord(ch)
        for lo, _hi in _DIGIT_RANGES:
            if lo <= code <= lo + 9:
                chars.append(chr(ord("0") + (code - lo)))
                break
        else:
            chars.append(ch)
    return "".join(chars)


def _normalize_for_match(text: str) -> str:
    """NFC-normalise, drop zero-width joiners, fold nukta, for term matching."""
    text = unicodedata.normalize("NFC", text)
    for zw in ("\u200c", "\u200d", "\uFEFF"):
        text = text.replace(zw, "")
    # Fold nukta (Devanagari U+093C, Gurmukhi U+0A3C) so ज़/ਜ਼ match ज/ਜ.
    text = text.replace("\u093C", "").replace("\u0A3C", "")
    return text


def _squash(text: str) -> str:
    """Remove spaces/hyphens for space/hyphen-insensitive matching."""
    return re.sub(r"[\s\-]+", "", _normalize_for_match(text))


def _numbered_markers(text: str) -> List[int]:
    """Returns the ordered list of numbered-condition markers found in text."""
    markers = []
    normalized = _normalize_digits(text)
    for match in re.finditer(r"(?:^|(?<=\s))(?:\((\d{1,2})\)|(\d{1,2})[.)\-])", normalized):
        value = match.group(1) or match.group(2)
        if value is not None:
            markers.append(int(value))
    return markers


def _numbers(text: str) -> List[str]:
    """Returns every numeric token in the text, in order (digits normalised)."""
    return _NUMBER_RE.findall(_normalize_digits(text))


def _number_key(value: str) -> str:
    """Canonical form of a numeric token for comparison."""
    normalised = value.replace(",", "").rstrip(".")
    return normalised.lstrip("0") or "0"


_PG_SENTINEL_FMT = "\x00PG{index}\x00"


def _variant_regex(variant: str) -> "re.Pattern":
    """Word-boundary regex for ASCII variants, literal for native scripts."""
    if variant.isascii():
        return re.compile(rf"(?<!\w){re.escape(variant)}(?!\w)", re.IGNORECASE)
    return re.compile(re.escape(variant))


def _pg_variants(lang: str) -> List[str]:
    return sorted(
        {v for key in glossary.PG_KEYS for v in glossary.get_variants(lang, key)},
        key=len, reverse=True,
    )


def _ug_variants(lang: str) -> List[str]:
    return sorted(glossary.get_variants(lang, glossary.UG_DEGREE), key=len, reverse=True)


def _shield_pg(text: str, lang: str) -> Tuple[str, List[str]]:
    variants = _pg_variants(lang)
    shielded = text
    for index, variant in enumerate(variants):
        shielded = _variant_regex(variant).sub(_PG_SENTINEL_FMT.format(index=index), shielded)
    return shielded, variants


def _restore_pg(text: str, variants: List[str]) -> str:
    for index, variant in enumerate(variants):
        text = text.replace(_PG_SENTINEL_FMT.format(index=index), variant)
    return text


def _term_present(text: str, lang: str, key: str) -> bool:
    """True when any surface form of a concept appears (Unicode-normalised)."""
    norm = _normalize_for_match(text)
    squashed = _squash(text)
    for variant in glossary.get_variants(lang, key):
        v = _normalize_for_match(variant)
        if not v:
            continue
        if v.isascii():
            if re.search(rf"(?<!\w){re.escape(v)}(?!\w)", norm, re.IGNORECASE):
                return True
        else:
            if v in norm:
                return True
            sv = _squash(variant)
            if sv and sv in squashed:
                return True
    return False


def _has_pg(text: str, lang: str) -> bool:
    """PG signal: Latin "PG"/"P.G." anywhere, or any PG glossary variant."""
    norm = _normalize_for_match(text)
    if re.search(r"\bpg\b", norm, re.IGNORECASE):
        return True
    if re.search(r"\bp\.?\s*g\.?\b", norm, re.IGNORECASE):
        return True
    return any(_term_present(text, lang, key) for key in glossary.PG_KEYS)


def _has_ug(text: str, lang: str) -> bool:
    shielded, _ = _shield_pg(text, lang)
    return any(_variant_regex(v).search(shielded) for v in _ug_variants(lang))


def _enforce_postgraduate(text: str, lang: str) -> str:
    """Force postgraduate terminology where the source is postgraduate-only."""
    pg_term = (glossary.get_variants(lang, glossary.PG_DEGREE) or [None])[0]
    if not pg_term or not _ug_variants(lang):
        return text
    corrected_sentences = []
    for sentence in _split_sentences(text):
        sentence = sentence.strip()
        if not sentence:
            continue
        shielded, variants = _shield_pg(sentence, lang)
        corrected = _replace_ug_terms_word_aware(shielded, lang, pg_term)
        corrected = _restore_pg(corrected, variants)
        corrected_sentences.append(corrected)
    return " ".join(corrected_sentences)


def _replace_ug_terms_word_aware(text: str, lang: str, pg_term: str) -> str:
    ug_variants = _ug_variants(lang)
    if not ug_variants:
        return text
    result = text
    for ug_variant in sorted(ug_variants, key=len, reverse=True):
        pattern = _build_word_boundary_pattern(ug_variant, lang)
        if pattern:
            result = pattern.sub(pg_term, result)
        else:
            result = re.sub(re.escape(ug_variant), pg_term, result)
    return result


def _build_word_boundary_pattern(ug_variant: str, lang: str) -> "re.Pattern":
    script = _detect_script(ug_variant)
    if script in {"Devanagari", "Bengali", "Gurmukhi", "Gujarati", "Oriya",
                  "Tamil", "Telugu", "Kannada", "Malayalam", "Sinhala"}:
        script_ranges = _get_script_ranges(script)
        if script_ranges:
            parts = [f"\\u{lo:04X}-\\u{hi:04X}" for lo, hi in script_ranges]
            script_chars = "[" + "".join(parts) + "]"
            try:
                return re.compile(rf"(?<!{script_chars}){re.escape(ug_variant)}(?!{script_chars})", re.IGNORECASE)
            except re.error:
                pass
    try:
        return re.compile(rf"(?<!\w){re.escape(ug_variant)}(?!\w)", re.IGNORECASE)
    except re.error:
        return re.compile(re.escape(ug_variant), re.IGNORECASE)


def _detect_script(text: str) -> str:
    if not text:
        return "Unknown"
    code = ord(text[0])
    if 0x0900 <= code <= 0x097F: return "Devanagari"
    if 0x0980 <= code <= 0x09FF: return "Bengali"
    if 0x0A00 <= code <= 0x0A7F: return "Gurmukhi"
    if 0x0A80 <= code <= 0x0AFF: return "Gujarati"
    if 0x0B00 <= code <= 0x0B7F: return "Oriya"
    if 0x0B80 <= code <= 0x0BFF: return "Tamil"
    if 0x0C00 <= code <= 0x0C7F: return "Telugu"
    if 0x0C80 <= code <= 0x0CFF: return "Kannada"
    if 0x0D00 <= code <= 0x0D7F: return "Malayalam"
    if 0x0D80 <= code <= 0x0DFF: return "Sinhala"
    if 0x0600 <= code <= 0x06FF: return "Arabic"
    if 0x0750 <= code <= 0x077F: return "Arabic Supplement"
    if 0x0590 <= code <= 0x05FF: return "Hebrew"
    return "Latin"


def _get_script_ranges(script: str) -> list:
    return {
        "Devanagari": [(0x0900, 0x097F)], "Bengali": [(0x0980, 0x09FF)],
        "Gurmukhi": [(0x0A00, 0x0A7F)], "Gujarati": [(0x0A80, 0x0AFF)],
        "Oriya": [(0x0B00, 0x0B7F)], "Tamil": [(0x0B80, 0x0BFF)],
        "Telugu": [(0x0C00, 0x0C7F)], "Kannada": [(0x0C80, 0x0CFF)],
        "Malayalam": [(0x0D00, 0x0D7F)], "Sinhala": [(0x0D80, 0x0DFF)],
    }.get(script, [])


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences on . ! ? । ॥ followed by space/uppercase."""
    if not text:
        return []
    sentences: List[str] = []
    start = 0
    abbrevs = ("eg", "ie", "mr", "mrs", "ms", "dr", "prof", "sr", "jr",
               "st", "vs", "etc", "ugc", "pg", "ug", "no", "vol", "fig",
               "dept", "univ", "co", "ltd")
    abbrev_re = re.compile(rf"(?:^|[^\w])(?:{'|'.join(abbrevs)})\.\s*$")
    for m in re.finditer(r"[.!?।॥]", text):
        end = m.end()
        if end >= len(text):
            continue
        nxt = text[end]
        if not (nxt.isspace() or (nxt.isalpha() and nxt.isupper())):
            continue
        if m.start() > 0 and text[m.start() - 1].isdigit():
            continue
        head = text[max(0, m.start() - 12):m.start()].lower()
        if abbrev_re.search(head):
            continue
        sentences.append(text[start:end].strip())
        start = end
    rest = text[start:].strip()
    if rest:
        sentences.append(rest)
    return [s for s in sentences if s]


def _parse_structure(text: str) -> Dict:
    """
    Parse source into {heading, pre_text, items:[(num, body)], inline}.

    Numbered markers are detected structurally (line start, after a sentence
    end, or after a heading colon) and never confused with "30 years",
    "2014," or decimals.
    """
    matches = list(_ITEM_MARKER_RE.finditer(text))
    if not matches:
        return {"heading": None, "pre_text": text.strip(), "items": [], "inline": False}
    pre = text[:matches[0].start()].strip()
    heading = None
    pre_text = ""
    if pre:
        if _HEADING_RE.match(pre):
            heading = pre.rstrip(":").strip()
        else:
            pre_text = pre
    items: List[Tuple[int, str]] = []
    for i, m in enumerate(matches):
        num = int(m.group(1))
        body_start = m.end()
        body_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[body_start:body_end].strip()
        if body:
            items.append((num, body))
    # Inline if markers were not at line starts.
    inline = not any(text[:m.start()].endswith("\n") or m.start() == 0 for m in matches)
    return {"heading": heading, "pre_text": pre_text, "items": items, "inline": inline}


def _shield_placeholders(text: str) -> Tuple[str, List[str]]:
    """Replace fragile tokens with neutral placeholders; returns (text, originals)."""
    originals: List[str] = []

    def repl(match: re.Match) -> str:
        originals.append(match.group(0))
        return _PLACEHOLDER_FMT.format(len(originals) - 1)

    return _SHIELD_RE.sub(repl, text), originals


def _restore_placeholders(text: str, originals: List[str], target_lang: Optional[str] = None) -> str:
    """Restore placeholders; mode/full-time tokens become the native glossary term."""
    for index, original in enumerate(originals):
        replacement = original
        key = _MODE_TOKEN_TO_KEY.get(original.lower())
        if target_lang and key:
            variants = glossary.get_variants(target_lang, key)
            native = next((v for v in variants if not v.isascii()), None)
            if native:
                replacement = native
        text = text.replace(_PLACEHOLDER_FMT.format(index), replacement)
    return text


def _cleanup_residue(text: str) -> str:
    """Remove placeholder residue a partially-copied placeholder may leave."""
    return re.sub(r"\s*_{0,2}P\d+_{0,2}\s*", " ", text).strip()


def _cleanup_sentence(text: str) -> str:
    """Strip generation artifacts: residue, ellipsis runs, underscores, etc."""
    text = _RESIDUE_RE.sub(" ", text)
    text = _cleanup_residue(text)
    text = _ELLIPSIS_RE.sub(" ", text)
    text = _UNDERSCORE_RE.sub(" ", text)
    text = _READMORE_RE.sub(" ", text)
    text = _ROMAN_PAREN_RE.sub(" ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"([,;:])\s*[,;]+", r"\1", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def _uses_script(text: str, ranges: List[Tuple[int, int]]) -> bool:
    for ch in text:
        code = ord(ch)
        for lo, hi in ranges:
            if lo <= code <= hi:
                return True
    return False


_ERROR_TERM_RULES = [
    ("postgraduate", glossary.PG_KEYS),
    ("undergraduate", glossary.UG_KEYS),
    ("not eligible", [glossary.NOT_ELIGIBLE]),
    ("excluded study mode", glossary.EXCLUDED_MODE_KEYS),
    ("full-time", [glossary.FULL_TIME]),
    ("ugc", [glossary.UGC]),
    ("specification", [glossary.SPECIFICATION]),
    ("number(s) from the source", [glossary.NOTIFICATION_2014]),
    ("wrong script", [glossary.PG_KEYS]),
    ("repeats", glossary.PG_KEYS),
]


def _expected_terms_for(errors: List[str], lang: str) -> Dict[str, List[str]]:
    """Accepted target-language terminology for the rules that failed (diagnostics)."""
    expected: Dict[str, List[str]] = {}
    for rule, keys in _ERROR_TERM_RULES:
        if any(rule in error.lower() for error in errors):
            variants: List[str] = []
            for key in keys:
                variants.extend(glossary.get_variants(lang, key))
            if variants:
                expected[rule] = sorted(set(variants))
    return expected


class TranslationService:
    """Translation service using NLLB model for language translation."""

    _instance: Optional['TranslationService'] = None
    _model: Optional[AutoModelForSeq2SeqLM] = None
    _tokenizer: Optional[AutoTokenizer] = None
    _device: Optional[torch.device] = None

    MODEL_NAME = "facebook/nllb-200-distilled-600M"
    LANGUAGE_CODES = get_supported_language_codes()

    def __new__(cls) -> 'TranslationService':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._model is None or self._tokenizer is None:
            self._load_model()
        if not hasattr(self, "_cache"):
            self._cache: Dict[Tuple[str, str], str] = {}

    def _load_model(self) -> None:
        try:
            logger.info(f"Loading NLLB translation model: {self.MODEL_NAME}")
            start_time = time.time()
            self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            try:
                torch.set_num_threads(os.cpu_count() or 4)
            except Exception:
                pass
            logger.info(f"Using device: {self._device} (threads={torch.get_num_threads()})")
            self._tokenizer = self._safe_tokenizer_load(self.MODEL_NAME)
            self._model = self._safe_model_load(self.MODEL_NAME)
            self._model.to(self._device)
            load_time = time.time() - start_time
            logger.info(f"NLLB model loaded successfully in {load_time:.2f} seconds")
        except TranslationModelNotLoadedError:
            raise
        except Exception as e:
            error_msg = f"Failed to load NLLB translation model: {str(e)}"
            logger.error(error_msg)
            raise TranslationModelNotLoadedError(error_msg)

    def _safe_tokenizer_load(self, model_name: str) -> AutoTokenizer:
        try:
            return AutoTokenizer.from_pretrained(model_name)
        except Exception as e:
            error_msg = f"Failed to load NLLB tokenizer: {str(e)}"
            logger.error(error_msg)
            raise TranslationModelNotLoadedError(error_msg)

    def _safe_model_load(self, model_name: str) -> AutoModelForSeq2SeqLM:
        try:
            return AutoModelForSeq2SeqLM.from_pretrained(model_name)
        except Exception as e:
            error_msg = f"Failed to load NLLB model: {str(e)}"
            logger.error(error_msg)
            raise TranslationModelNotLoadedError(error_msg)

    def _get_nllb_language_code(self, lang_code: str) -> str:
        lang = get_language_by_code(lang_code)
        return lang["nllb_code"] if lang else lang_code

    def _token_count(self, text: str) -> int:
        return len(self._tokenizer(text, add_special_tokens=False)["input_ids"])

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------

    def _translate_batch(
        self,
        texts: List[str],
        tgt_nllb_code: str,
        num_beams: int = 5,
        repetition_penalty: float = 1.15,
        no_repeat_ngram_size: int = 3,
    ) -> List[str]:
        """Translate a batch of sentences in a single generate() call."""
        forced_bos_token_id = self._tokenizer.convert_tokens_to_ids(tgt_nllb_code)
        if forced_bos_token_id is None or forced_bos_token_id == self._tokenizer.unk_token_id:
            raise TranslationServiceError(
                f"Target language code {tgt_nllb_code} not supported by tokenizer"
            )
        inputs = self._tokenizer(
            texts, return_tensors="pt", padding=True, truncation=True,
            max_length=MAX_TOKENS_PER_CHUNK,
        )
        inputs = {k: v.to(self._device) for k, v in inputs.items()}
        padded_tokens = int(inputs["input_ids"].shape[1])
        max_new_tokens = min(512, max(16, math.ceil(padded_tokens * 1.6) + 8))
        min_new_tokens = max(4, int(padded_tokens * 0.5))
        with torch.inference_mode():
            translated_tokens = self._model.generate(
                **inputs,
                forced_bos_token_id=forced_bos_token_id,
                max_new_tokens=max_new_tokens,
                min_new_tokens=min_new_tokens,
                num_beams=num_beams,
                length_penalty=1.0,
                early_stopping=True,
                no_repeat_ngram_size=no_repeat_ngram_size,
                repetition_penalty=repetition_penalty,
            )
        return [t.strip() for t in self._tokenizer.batch_decode(translated_tokens, skip_special_tokens=True)]

    def _translate_single(
        self,
        sentence: str,
        tgt_nllb_code: str,
        num_beams: int = 5,
        repetition_penalty: float = 1.15,
        shield: bool = True,
        target_lang: Optional[str] = None,
    ) -> str:
        text = sentence
        originals: List[str] = []
        if shield:
            text, originals = _shield_placeholders(sentence)
        translated = self._translate_batch(
            [text], tgt_nllb_code, num_beams=num_beams, repetition_penalty=repetition_penalty,
        )[0]
        if shield:
            translated = _restore_placeholders(translated, originals, target_lang)
        return _cleanup_sentence(translated)

    def _sentence_ok(self, source: str, output: str) -> bool:
        """Heuristic: is a translated sentence free of residue / garbage?"""
        if not output or not output.strip():
            return False
        if _RESIDUE_RE.search(output) or "__" in output or "[[" in output or "]]" in output:
            return False
        if _ELLIPSIS_RE.search(output) or _UNDERSCORE_RE.search(output):
            return False
        src_len = max(1, len(source))
        if len(output) > src_len * 2.5 or len(output) < src_len * 0.25:
            return False
        if _REPEAT4_RE.search(output):
            return False
        # numbers/acronyms overlap
        src_nums = {_number_key(n) for n in _numbers(source)}
        out_nums = {_number_key(n) for n in _numbers(output)}
        if src_nums and not src_nums.issubset(out_nums | src_nums):
            # only fail if a source number is entirely absent
            if not src_nums.issubset(out_nums):
                # allow if output has at least one source number
                if not (src_nums & out_nums):
                    return False
        return True

    def _translate_with_guard(self, sentence: str, tgt_nllb_code: str, target_lang: str) -> str:
        """Translate one sentence with retry / split / greedy fallbacks."""
        cache_key = (sentence, tgt_nllb_code)
        if cache_key in self._cache:
            return self._cache[cache_key]
        configs = [
            dict(num_beams=5, repetition_penalty=1.15),
            dict(num_beams=8, repetition_penalty=1.25),
            dict(num_beams=4, repetition_penalty=1.05),
            dict(num_beams=1, repetition_penalty=1.0),
        ]
        best = ""
        for cfg in configs:
            out = self._translate_single(sentence, tgt_nllb_code, shield=True, target_lang=target_lang, **cfg)
            if out and (not best or len(out) < len(best)):
                best = out
            if self._sentence_ok(sentence, out):
                self._cache[cache_key] = out
                return out
        # clause split fallback
        clauses = [c.strip() for c in re.split(r",\s+|\s+or\s+|\s+and\s+", sentence, flags=re.IGNORECASE) if c.strip()]
        if len(clauses) > 1:
            outs = [self._translate_single(c, tgt_nllb_code, shield=True, target_lang=target_lang, num_beams=5) for c in clauses]
            or_word = _OR_WORDS.get(target_lang, "or")
            joined = f" {or_word} ".join(o for o in outs if o)
            joined = _cleanup_sentence(joined)
            if self._sentence_ok(sentence, joined):
                self._cache[cache_key] = joined
                return joined
            if joined and (not best or len(joined) < len(best)):
                best = joined
        self._cache[cache_key] = best
        return best

    def _translate_body(self, body: str, tgt_nllb_code: str, target_lang: str) -> str:
        """Translate an item body (sentence-level, with per-sentence guard)."""
        sentences = _split_sentences(body)
        if not sentences:
            return ""
        return " ".join(self._translate_with_guard(s, tgt_nllb_code, target_lang) for s in sentences if s)

    @staticmethod
    def _preserve_leading_number(source_chunk: str, translated: str) -> str:
        match = _LEADING_NUMBER_RE.match(source_chunk)
        if not match:
            return translated
        number = match.group(1)
        normalized = _normalize_digits(translated)
        if re.match(rf"^\s*\(?{number}\)?\s*[.)\-]", normalized):
            return translated
        return f"{number}. {translated}"

    # ------------------------------------------------------------------
    # Per-sentence item tracking and repair
    # ------------------------------------------------------------------

    def _needed_items(self, sentence: str, lang: str) -> Dict:
        needed: Dict = {
            "numbers": _numbers(sentence), "modes": [], "full_time": False,
            "negation": False, "ugc": False, "specification": False,
            "pg_only": False,
        }
        for key in glossary.EXCLUDED_MODE_KEYS:
            if _term_present(sentence, lang, key):
                needed["modes"].append(key)
        if _term_present(sentence, lang, glossary.FULL_TIME):
            needed["full_time"] = True
        if _term_present(sentence, lang, glossary.NOT_ELIGIBLE):
            needed["negation"] = True
        if _term_present(sentence, lang, glossary.UGC):
            needed["ugc"] = True
        if _term_present(sentence, lang, glossary.SPECIFICATION):
            needed["specification"] = True
        if _has_pg(sentence, lang) and not _has_ug(sentence, lang):
            needed["pg_only"] = True
        return needed

    def _missing_items(self, translated_sentence: str, needed: Dict, target_lang: str) -> List[Tuple[str, str]]:
        missing: List[Tuple[str, str]] = []
        target_numbers = {_number_key(n) for n in _numbers(translated_sentence)}
        for number in needed["numbers"]:
            if _number_key(number) not in target_numbers:
                missing.append(("number", number))
        for key in needed["modes"]:
            if not _term_present(translated_sentence, target_lang, key) and not _english_literal_present(translated_sentence, key):
                missing.append(("mode", key))
        if needed["full_time"] and not _term_present(translated_sentence, target_lang, glossary.FULL_TIME) and not _english_literal_present(translated_sentence, glossary.FULL_TIME):
            missing.append(("full_time", glossary.FULL_TIME))
        if needed["negation"] and not _term_present(translated_sentence, target_lang, glossary.NOT_ELIGIBLE):
            missing.append(("negation", glossary.NOT_ELIGIBLE))
        if needed["ugc"] and not _term_present(translated_sentence, target_lang, glossary.UGC):
            missing.append(("ugc", glossary.UGC))
        if needed["specification"] and not _term_present(translated_sentence, target_lang, glossary.SPECIFICATION):
            missing.append(("specification", glossary.SPECIFICATION))
        if needed.get("pg_only"):
            tgt_pg = _has_pg(translated_sentence, target_lang)
            tgt_ug = _has_ug(translated_sentence, target_lang)
            if not tgt_pg or tgt_ug:
                missing.append(("pg", glossary.PG_DEGREE))
        return missing

    def _repair_sentence(self, source_sentence, translated, missing, needed, target_lang, tgt_nllb_code) -> str:
        out = translated
        kinds = {kind for kind, _ in missing}
        if "pg" in kinds:
            # Re-translate with PG terminology shielded, then force PG form.
            shielded, pg_variants = _shield_pg(source_sentence, "en")
            retry = self._translate_single(shielded, tgt_nllb_code, num_beams=8, repetition_penalty=1.25, shield=True, target_lang=target_lang)
            retry = _restore_pg(retry, pg_variants)
            retry = _enforce_postgraduate(retry, target_lang)
            if retry and not _has_ug(retry, target_lang) and _has_pg(retry, target_lang):
                still = self._missing_items(retry, needed, target_lang)
                if "pg" not in {k for k, _ in still}:
                    return retry
            enforced = _enforce_postgraduate(out, target_lang)
            if not _has_ug(enforced, target_lang):
                out = enforced
        if kinds - {"pg"}:
            retry = self._translate_single(source_sentence, tgt_nllb_code, num_beams=8, repetition_penalty=1.25, shield=False, target_lang=target_lang)
            if retry:
                still = self._missing_items(retry, needed, target_lang)
                if len(still) < len(missing):
                    return retry
        mode_missing = [key for kind, key in missing if kind == "mode"]
        if mode_missing and re.search(r",\s+|\s+or\s+", source_sentence, re.IGNORECASE):
            clauses = [c.strip() for c in re.split(r",\s+|\s+or\s+", source_sentence, flags=re.IGNORECASE) if c.strip()]
            if len(clauses) > 1:
                prepared = [_shield_placeholders(c) for c in clauses]
                shielded_clauses = [p[0] for p in prepared]
                originals_lists = [p[1] for p in prepared]
                translated_clauses = self._translate_batch(shielded_clauses, tgt_nllb_code, num_beams=8, repetition_penalty=1.25)
                restored = [_cleanup_sentence(_restore_placeholders(t, o, target_lang)) for t, o in zip(translated_clauses, originals_lists)]
                or_word = _OR_WORDS.get(target_lang, "or")
                joined = _cleanup_sentence(f" {or_word} ".join(restored))
                still = self._missing_items(joined, needed, target_lang)
                if len(still) < len(missing):
                    return joined
        for kind, value in missing:
            if kind == "pg":
                continue
            if kind == "number":
                out = f"{out} ({value})".strip()
            else:
                variants = glossary.get_variants(target_lang, value)
                if variants:
                    out = f"{out} {variants[0]}".strip()
        return out

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_translation(self, source_text, translated_text, empty_chunks, target_lang=None, numbered_structural=False):
        """
        Returns (errors, warnings). Fatal (error) conditions: empty output, a
        chunk that produced nothing, wrong target script, repeated/looped
        output. Missing numbers and missing numbered markers are warnings.
        """
        errors: List[str] = []
        warnings: List[str] = []
        if not translated_text.strip():
            errors.append("The translation is empty")
            return errors, warnings
        if empty_chunks:
            errors.append(f"{empty_chunks} chunk(s) produced no translation")

        # Numbered markers: structural when parsed; otherwise a soft warning.
        if not numbered_structural:
            source_markers = _numbered_markers(source_text)
            if source_markers:
                translated_markers = set(_numbered_markers(translated_text))
                missing = [m for m in source_markers if m not in translated_markers]
                if missing:
                    warnings.append(
                        "Numbered condition(s) missing from the translation: "
                        + ", ".join(str(m) for m in missing)
                    )

        source_numbers = _numbers(source_text)
        content_numbers = [
            key for key in dict.fromkeys(_number_key(n) for n in source_numbers)
            if key.isdigit() and int(key) > 9
        ]
        if content_numbers:
            translated_numbers = {_number_key(n) for n in _numbers(translated_text)}
            missing_numbers = [n for n in content_numbers if n not in translated_numbers]
            if missing_numbers:
                warnings.append(
                    "Number(s) from the source are missing from the translation: "
                    + ", ".join(missing_numbers)
                )

        if target_lang and target_lang != "en":
            ranges = _TARGET_SCRIPT_RANGES.get(target_lang)
            if ranges and not _uses_script(translated_text, ranges):
                errors.append("Translation appears to be in the wrong script")

        if len(source_text) > 0 and len(translated_text) > len(source_text) * 3:
            warnings.append(
                "The translation is much longer than the source "
                f"({len(translated_text)} vs {len(source_text)} chars); possible repetition"
            )

        sentences = [s.strip() for s in _split_sentences(translated_text) if s.strip()]
        seen: Dict[str, int] = {}
        for sentence in sentences:
            if len(sentence) > 20:
                seen[sentence] = seen.get(sentence, 0) + 1
        if any(count > 1 for count in seen.values()):
            errors.append("The translation repeats sentence(s) or appears looped")
        return errors, warnings

    def validate_semantics(self, source_text, translated_text, source_lang, target_lang):
        """
        Glossary-based semantic checks. All failures are warnings (repair is
        attempted in translate()); the checks themselves stay strict.
        """
        warnings: List[str] = []
        src_pg = _has_pg(source_text, source_lang)
        src_ug = _has_ug(source_text, source_lang)
        tgt_pg = _has_pg(translated_text, target_lang)
        tgt_ug = _has_ug(translated_text, target_lang)

        if src_pg and not src_ug:
            if not tgt_pg:
                if tgt_ug:
                    warnings.append("Postgraduate degree/programme was replaced by undergraduate degree terminology")
                else:
                    warnings.append("Postgraduate degree/programme terminology is missing from the translation")
        elif src_ug and not src_pg:
            if tgt_pg and not tgt_ug:
                warnings.append("Undergraduate degree may have been converted to postgraduate terminology")

        if _term_present(source_text, source_lang, glossary.NOT_ELIGIBLE):
            if not _term_present(translated_text, target_lang, glossary.NOT_ELIGIBLE):
                warnings.append("Negative eligibility ('not eligible') was not preserved")

        for key in glossary.EXCLUDED_MODE_KEYS:
            if _term_present(source_text, source_lang, key):
                if not _term_present(translated_text, target_lang, key) and not _english_literal_present(translated_text, key):
                    warnings.append(f"Excluded study mode not preserved: {key.lower()}")

        if _term_present(source_text, source_lang, glossary.FULL_TIME):
            if not _term_present(translated_text, target_lang, glossary.FULL_TIME) and not _english_literal_present(translated_text, glossary.FULL_TIME):
                warnings.append("Regular/full-time eligibility wording was not preserved")

        if _term_present(source_text, source_lang, glossary.UGC):
            if not _term_present(translated_text, target_lang, glossary.UGC):
                warnings.append("UGC recognition was not preserved")

        if _term_present(source_text, source_lang, glossary.SPECIFICATION):
            if not _term_present(translated_text, target_lang, glossary.SPECIFICATION):
                warnings.append("Specification of Degrees wording was not preserved")
        return [], warnings

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def translate(self, text, source_language, target_language):
        if not text or not text.strip():
            raise TranslationServiceError("Text must not be empty")
        source_lang = source_language.lower()
        target_lang = target_language.lower()
        if source_lang not in self.LANGUAGE_CODES:
            raise TranslationServiceError(f"Unsupported source language: {source_language}")
        if target_lang not in self.LANGUAGE_CODES:
            raise TranslationServiceError(f"Unsupported target language: {target_language}")

        original_length = len(text)
        request_id = uuid.uuid4().hex
        if source_lang == target_lang:
            return text, {
                "source_language": source_lang, "target_language": target_lang,
                "model_used": self.MODEL_NAME, "character_count": original_length,
                "translated_character_count": len(text), "request_id": request_id,
                "warnings": [],
            }

        try:
            start_time = time.time()
            tgt_nllb_code = self._get_nllb_language_code(target_lang)
            cleaned, _removed = strip_document_artifacts(text)
            structure = _parse_structure(cleaned)
            warnings: List[str] = []
            empty_chunks = 0
            numbered_structural = bool(structure["items"])

            if numbered_structural:
                # Translate heading + each item body WITHOUT the number, then
                # re-attach markers programmatically.
                out_lines: List[str] = []
                if structure["heading"]:
                    h = self._translate_with_guard(structure["heading"], tgt_nllb_code, target_lang)
                    if h:
                        out_lines.append(h)
                    else:
                        empty_chunks += 1
                if structure["pre_text"]:
                    pre = self._translate_body(structure["pre_text"], tgt_nllb_code, target_lang)
                    if pre:
                        out_lines.append(pre)
                for num, body in structure["items"]:
                    body_out = self._translate_body(body, tgt_nllb_code, target_lang)
                    if not body_out:
                        empty_chunks += 1
                    out_lines.append(f"{num}. {body_out}".strip())
                translated_text = "\n".join(out_lines).strip()
                sentence_count = len(structure["items"]) + (1 if structure["heading"] else 0)
            else:
                sentences = _split_sentences(cleaned)
                if not sentences:
                    raise TranslationServiceError("No translatable content found in the input")
                translated_text = self._translate_body(cleaned, tgt_nllb_code, target_lang)
                sentence_count = len(sentences)

            # Per-sentence repair for missing required items (unnumbered path
            # and each numbered item body).
            if not numbered_structural:
                repaired_sentences = []
                for s in _split_sentences(cleaned):
                    needed = self._needed_items(s, source_lang)
                    out = self._translate_with_guard(s, tgt_nllb_code, target_lang)
                    missing = self._missing_items(out, needed, target_lang)
                    for _ in range(2):
                        if not missing:
                            break
                        out = self._repair_sentence(s, out, missing, needed, target_lang, tgt_nllb_code)
                        missing = self._missing_items(out, needed, target_lang)
                    for kind, value in missing:
                        warnings.append(f"untranslated item: {value}")
                    repaired_sentences.append(out)
                translated_text = " ".join(x for x in repaired_sentences if x).strip()
            else:
                # repair each item body
                repaired_lines = []
                if structure["heading"]:
                    h = self._translate_with_guard(structure["heading"], tgt_nllb_code, target_lang)
                    if h:
                        repaired_lines.append(h)
                for num, body in structure["items"]:
                    body_out = ""
                    for s in _split_sentences(body):
                        needed = self._needed_items(s, source_lang)
                        out = self._translate_with_guard(s, tgt_nllb_code, target_lang)
                        missing = self._missing_items(out, needed, target_lang)
                        for _ in range(2):
                            if not missing:
                                break
                            out = self._repair_sentence(s, out, missing, needed, target_lang, tgt_nllb_code)
                            missing = self._missing_items(out, needed, target_lang)
                        for kind, value in missing:
                            warnings.append(f"untranslated item: {value}")
                        body_out = (body_out + " " + out).strip() if body_out else out
                    repaired_lines.append(f"{num}. {body_out}".strip())
                translated_text = "\n".join(repaired_lines).strip()

            errors, val_warnings = self.validate_translation(
                text, translated_text, empty_chunks, target_lang=target_lang,
                numbered_structural=numbered_structural,
            )
            sem_errors, sem_warnings = self.validate_semantics(text, translated_text, source_lang, target_lang)
            errors.extend(sem_errors)
            warnings.extend(val_warnings)
            warnings.extend(sem_warnings)
            # de-dup warnings preserving order
            seen = set()
            deduped = []
            for w in warnings:
                if w not in seen:
                    seen.add(w)
                    deduped.append(w)
            warnings = deduped

            fatal = [e for e in errors if e.startswith(_FATAL_ERROR_PREFIXES)]
            non_fatal = [e for e in errors if not e.startswith(_FATAL_ERROR_PREFIXES)]
            warnings.extend(non_fatal)
            for warning in warnings:
                logger.warning(f"Translation warning ({source_lang}->{target_lang}): {warning}")
            if fatal:
                message = f"Translation could not be verified ({source_lang}->{target_lang}): " + "; ".join(fatal)
                logger.error(
                    "Translation validation failed [req=%s] %s->%s errors=%s expected=%s",
                    request_id, source_lang, target_lang, fatal,
                    _expected_terms_for(fatal, target_lang),
                )
                raise TranslationValidationError(message, fatal)

            translation_time = time.time() - start_time
            metadata = {
                "source_language": source_lang, "target_language": target_lang,
                "model_used": self.MODEL_NAME, "character_count": original_length,
                "translated_character_count": len(translated_text),
                "translation_time_ms": int(translation_time * 1000),
                "request_id": request_id, "warnings": warnings,
            }
            logger.info(
                f"Translation completed: {source_lang}->{target_lang} "
                f"({original_length} chars -> {len(translated_text)} chars, "
                f"{sentence_count} unit(s), {metadata['translation_time_ms']}ms)"
            )
            return translated_text, metadata
        except TranslationValidationError:
            raise
        except TranslationServiceError:
            raise
        except Exception as e:
            error_msg = f"Translation failed: {str(e)}"
            logger.error(error_msg)
            raise TranslationServiceError(error_msg)

    def batch_translate(self, texts, source_language, target_language):
        if not texts:
            raise TranslationServiceError("Texts list must not be empty")
        source_lang = source_language.lower()
        target_lang = target_language.lower()
        if source_lang not in self.LANGUAGE_CODES:
            raise TranslationServiceError(f"Unsupported source language: {source_language}")
        if target_lang not in self.LANGUAGE_CODES:
            raise TranslationServiceError(f"Unsupported target language: {target_language}")
        return [self.translate(text, source_lang, target_lang) for text in texts]


# Global translation service instance
translation_service = TranslationService()


def translate_text(text, source_language, target_language):
    return translation_service.translate(text, source_language, target_language)


def batch_translate_texts(texts, source_language, target_language):
    return translation_service.batch_translate(texts, source_language, target_language)