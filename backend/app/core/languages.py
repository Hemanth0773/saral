"""
Centralized language configuration for Saral.

Defines all 12 supported languages with NLLB language codes for translation
and Edge TTS voice mappings for speech synthesis.

Shared across backend and frontend to ensure consistency.
"""

from typing import Dict, List, TypedDict


class LanguageInfo(TypedDict):
    code: str  # ISO 639-1 code (e.g., 'en', 'kn')
    nllb_code: str  # NLLB model language code (e.g., 'eng_Latn', 'kan_Knda')
    name: str  # Display name in English
    native_name: str  # Native script name (e.g., 'English', 'ಕನ್ನಡ')
    rtl: bool  # Right-to-left text direction (e.g., True for Urdu)
    tts_voice: str  # Edge TTS voice identifier


# 12 supported languages with NLLB language codes and Edge TTS voices
SUPPORTED_LANGUAGES: List[LanguageInfo] = [
    {
        "code": "en",
        "nllb_code": "eng_Latn",
        "name": "English",
        "native_name": "English",
        "rtl": False,
        "tts_voice": "en-US-AriaNeural",
    },
    {
        "code": "kn",
        "nllb_code": "kan_Knda",
        "name": "Kannada",
        "native_name": "ಕನ್ನಡ",
        "rtl": False,
        "tts_voice": "kn-IN-GaganNeural",
    },
    {
        "code": "hi",
        "nllb_code": "hin_Deva",
        "name": "Hindi",
        "native_name": "हिन्दी",
        "rtl": False,
        "tts_voice": "hi-IN-MadhurNeural",
    },
    {
        "code": "te",
        "nllb_code": "tel_Telu",
        "name": "Telugu",
        "native_name": "తెలుగు",
        "rtl": False,
        "tts_voice": "te-IN-MohanNeural",
    },
    {
        "code": "ta",
        "nllb_code": "tam_Taml",
        "name": "Tamil",
        "native_name": "தமிழ்",
        "rtl": False,
        "tts_voice": "ta-IN-PallaviNeural",
    },
    {
        "code": "ml",
        "nllb_code": "mal_Mlym",
        "name": "Malayalam",
        "native_name": "മലയാളം",
        "rtl": False,
        "tts_voice": "ml-IN-SobhanaNeural",
    },
    {
        "code": "mr",
        "nllb_code": "mar_Deva",
        "name": "Marathi",
        "native_name": "मराठी",
        "rtl": False,
        "tts_voice": "mr-IN-AarohiNeural",
    },
    {
        "code": "bn",
        "nllb_code": "ben_Beng",
        "name": "Bengali",
        "native_name": "বাংলা",
        "rtl": False,
        "tts_voice": "bn-IN-TanishaaNeural",
    },
    {
        "code": "gu",
        "nllb_code": "guj_Gujr",
        "name": "Gujarati",
        "native_name": "ગુજરાતી",
        "rtl": False,
        "tts_voice": "gu-IN-DhwaniNeural",
    },
    {
        "code": "pa",
        "nllb_code": "pan_Guru",
        "name": "Punjabi",
        "native_name": "ਪੰਜਾਬੀ",
        "rtl": False,
        "tts_voice": "en-US-AndrewMultilingualNeural",
    },
    {
        "code": "or",
        "nllb_code": "ory_Orya",
        "name": "Odia",
        "native_name": "ଓଡ଼ିଆ",
        "rtl": False,
        "tts_voice": "or-IN-ChinmayNeural",
    },
    {
        "code": "ur",
        "nllb_code": "urd_Arab",
        "name": "Urdu",
        "native_name": "اُردُو",
        "rtl": True,
        "tts_voice": "ur-IN-GulNeural",
    },
]


def get_language_by_code(code: str) -> LanguageInfo | None:
    """Get language info by ISO 639-1 code."""
    for lang in SUPPORTED_LANGUAGES:
        if lang["code"] == code.lower():
            return lang
    return None


def get_language_by_nllb_code(nllb_code: str) -> LanguageInfo | None:
    """Get language info by NLLB language code."""
    for lang in SUPPORTED_LANGUAGES:
        if lang["nllb_code"] == nllb_code:
            return lang
    return None


def get_supported_language_codes() -> List[str]:
    """Get list of all supported language ISO codes."""
    return [lang["code"] for lang in SUPPORTED_LANGUAGES]


def get_language_display_names() -> List[dict]:
    """Get list of languages with display info for dropdowns."""
    return [
        {
            "code": lang["code"],
            "name": lang["name"],
            "native_name": lang["native_name"],
            "rtl": lang["rtl"],
        }
        for lang in SUPPORTED_LANGUAGES
    ]


def is_rtl_language(code: str) -> bool:
    """Check if a language uses right-to-left text direction."""
    lang = get_language_by_code(code)
    return lang["rtl"] if lang else False