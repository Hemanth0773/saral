/**
 * Centralized language configuration for Saral frontend.
 * Defines all 12 supported languages with display names.
 * Mirrors the backend language configuration in backend/app/core/languages.py.
 */

export interface LanguageInfo {
  code: string;        // ISO 639-1 code (e.g., 'en', 'kn')
  nllb_code: string;   // NLLB model language code (e.g., 'eng_Latn', 'kan_Knda')
  name: string;        // Display name in English
  native_name: string; // Native script name (e.g., 'English', 'ಕನ್ನಡ')
  rtl: boolean;        // Right-to-left text direction
  flag_emoji: string;  // Flag emoji for display
}

export const SUPPORTED_LANGUAGES: LanguageInfo[] = [
  {
    code: "en",
    nllb_code: "eng_Latn",
    name: "English",
    native_name: "English",
    rtl: false,
    flag_emoji: "🇬🇧",
  },
  {
    code: "kn",
    nllb_code: "kan_Knda",
    name: "Kannada",
    native_name: "ಕನ್ನಡ",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
    {
        code: "hi",
        nllb_code: "hin_Deva",
        name: "Hindi",
        native_name: "हिन्दी",
        rtl: false,
        flag_emoji: "🇮🇳",
      },
  {
    code: "te",
    nllb_code: "tel_Telu",
    name: "Telugu",
    native_name: "తెలుగు",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "ta",
    nllb_code: "tam_Taml",
    name: "Tamil",
    native_name: "தமிழ்",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "ml",
    nllb_code: "mal_Mlym",
    name: "Malayalam",
    native_name: "മലയാളം",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "mr",
    nllb_code: "mar_Deva",
    name: "Marathi",
    native_name: "मराठी",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "bn",
    nllb_code: "ben_Beng",
    name: "Bengali",
    native_name: "বাংলা",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "gu",
    nllb_code: "guj_Gujr",
    name: "Gujarati",
    native_name: "ગુજરાતી",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "pa",
    nllb_code: "pan_Guru",
    name: "Punjabi",
    native_name: "ਪੰਜਾਬੀ",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "or",
    nllb_code: "ory_Orya",
    name: "Odia",
    native_name: "ଓଡ଼ିଆ",
    rtl: false,
    flag_emoji: "🇮🇳",
  },
  {
    code: "ur",
    nllb_code: "urd_Arab",
    name: "Urdu",
    native_name: "اُردُو",
    rtl: true,
    flag_emoji: "🇵🇰",
  },
];

export function getLanguageByCode(code: string): LanguageInfo | undefined {
  return SUPPORTED_LANGUAGES.find((lang) => lang.code === code.toLowerCase());
}

export function getSupportedLanguageCodes(): string[] {
  return SUPPORTED_LANGUAGES.map((lang) => lang.code);
}

export function getLanguageDisplayNames(): LanguageInfo[] {
  return SUPPORTED_LANGUAGES;
}

export function isRtlLanguage(code: string): boolean {
  const lang = getLanguageByCode(code);
  return lang ? lang.rtl : false;
}