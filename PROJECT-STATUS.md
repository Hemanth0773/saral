# Project Status — Saral (Cognitive Accessibility Simplifier)

**Last updated:** 2 December 2026
**Overall:** Core product is feature-complete and builds pass. Automated tests
pass for the frontend and extension; the backend suite exists but was not re-run
in this documentation pass (see Testing).

---

## 1. Completion overview

| Area | Status |
| --- | --- |
| Backend (FastAPI) | Implemented and working; builds/imports cleanly |
| Frontend (React 19) | Implemented; typecheck, lint and build pass |
| Chrome extension (MV3) | Implemented; 151 unit tests pass, build produces loadable `dist/` |
| Authentication (JWT) | Implemented: register, login, logout, refresh, profile, change password |
| Guest access | Working: website demo and extension need no account |
| Documentation | README and this status file updated to match the code |

The old milestone-by-milestone log (M1–M21) has been condensed into the summary
below. The detailed per-milestone notes were removed because they described an
earlier two-language, no-login version of the project.

---

## 2. What is implemented and working

### Backend
- **Routers:** health, auth, user, documents, simplification, extraction,
  validation, readability, translation, tts, history.
- **Document ingestion:** PDF, TXT, DOCX/DOC, JPG/PNG, and URL extraction with
  SSRF protection.
- **OCR:** Tesseract with image enhancement and EXIF rotation.
- **NLP:** spaCy sentences, entities, POS, key phrases.
- **Simplification:** Gemini / OpenAI / Groq / OpenRouter / Mock, with chunking,
  provider fallback and rate-limit-aware retries.
- **Structured extraction + Instant Summary:** built by the backend and returned
  in the simplify response.
- **Fidelity validation:** flags added facts, dropped qualifiers/conditions and
  swapped entity types.
- **Readability:** Flesch Reading Ease and Flesch-Kincaid Grade Level.
- **Translation:** NLLB-200 across 12 languages.
- **TTS:** Edge TTS across 10 languages (see limitations).
- **Accounts & history:** JWT auth, per-user history, profile management,
  PostgreSQL + SQLAlchemy + Alembic migrations.

### Frontend
- Pages: Home (with guest "Try Saral Now" demo), Login, SignUp, History,
  HistoryDetail, EditProfile.
- Components: HeroSection, TrySaralNow, InstantSummary, SimplifiedMarkdown,
  TranslationSection, AudioPlaybackSection, ComparisonEngine, Navbar, Footer, etc.
- Auth state via `AuthContext`; protected routes redirect to `/login`.
- Note: `pages/Dashboard.tsx` exists but is **not routed** in `App.tsx`.

### Chrome extension
- Manifest V3 with popup, background service worker, on-demand content script and
  `Alt+S` shortcut.
- Account-free: reads the active tab or selection, simplifies, translates to 12
  languages, plays audio, copies text.
- Backend address configurable at runtime; no credentials stored.

---

## 3. Authentication and guest access

- **Auth:** email/password with argon2 hashing. Access token (short-lived) and
  refresh token are set as HttpOnly cookies; refresh rotates on use; logout
  invalidates the stored refresh token.
- **Protected (login required):** `/history`, `/history/:id`, `/edit-profile`,
  and the backend `history`/`user` endpoints (scoped to the current user).
- **Public / guest:** `/`, `/login`, `/signup`. The core document features
  (extract, simplify, translate, tts, readability) do not require login, so the
  website demo and the Chrome extension work without an account.
- **Google sign-in:** removed from the Login and Signup pages; only
  email/password is offered.

---

## 4. Supported languages and TTS limitations

**12 languages** (NLLB codes in parentheses): English (`eng_Latn`), Kannada
(`kan_Knda`), Hindi (`hin_Deva`), Telugu (`tel_Telu`), Tamil (`tam_Taml`),
Malayalam (`mal_Mlym`), Marathi (`mar_Deva`), Bengali (`ben_Beng`), Gujarati
(`guj_Gujr`), Punjabi (`pan_Guru`), Odia (`ory_Orya`), Urdu (`urd_Arab`, RTL).

**Translation:** all 12 languages are supported.

**Text-to-speech:**
- 10 languages have a dedicated Edge TTS voice.
- **Punjabi (`pa`)** has no dedicated voice; a multilingual voice is used and may
  be intermittent.
- **Odia (`or`)** has no usable voice. Requests return a clear
  "voice unavailable" error (HTTP 503, `TTS_VOICE_UNAVAILABLE`) instead of
  producing audio in the wrong language.
- The extension shows Punjabi and Odia as audio-unavailable.

---

## 5. Testing and build verification

### Re-verified in this pass
- **Frontend unit tests:** `npm test` → **5 passed, 0 failed**.
- **Extension unit tests:** `npm test` → **151 passed, 0 failed**.
- **Frontend build:** `npm run build` succeeds; `npm run lint` reports only
  pre-existing warnings (React hooks/immutability advisories), no errors.
- **Extension build:** produces a self-contained `extension/dist/`.

### Not re-run in this pass
- **Backend pytest suite:** the suite is present under `backend/tests/` (health,
  documents, OCR, NLP, simplification, extraction, validation, readability,
  translation, TTS, history, auth, CORS, LLM retry/providers, fidelity,
  canonical output, summary quality, scholarship regression, multilingual
  glossary, chunk-4/long-input/semantic translation, and more). It was **not
  re-run here** because importing the translation/TTS services loads large ML
  models and collection exceeded several minutes. The previously recorded total
  was ~546 passing (+1 skipped); treat that as historical, not re-verified today.

### Known pre-existing issues (not introduced by this change)
- Frontend lint: ~10 pre-existing warnings (set-state-in-effect,
  exhaustive-deps, immutability) — warnings only, build is clean.
- Earlier M12 verification live-tested 8 of 16 endpoints; the rest were covered
  by the extension verification and unit tests rather than a full live pass.

---

## 6. What still needs real browser / manual testing

Automated tests and headless rendering are **not** a substitute for a manual
pass. The following still need a person to confirm:

- Loading `extension/dist` in Chrome via **Load unpacked** and clicking through
  the popup end to end.
- The `Alt+S` shortcut opening the popup (needs Chrome 127+).
- Real audio playback in the popup for each supported language, and the
  Punjabi/Odia unavailable states.
- Full login → history → edit-profile flow against a running PostgreSQL database.
- Live simplification/translation/TTS against real provider keys (quota and
  network dependent).
- Visual review of the website pages and the extension popup on real devices.

---

## 7. Known limitations and remaining tasks

- Instant Summary and extraction are pattern-based: an unusual phrasing may show
  fewer facts (never invented ones).
- Fidelity checks catch recognisable failure patterns, not every possible drift;
  the original document remains the authority.
- Punjabi TTS is intermittent; Odia TTS is unavailable.
- `pages/Dashboard.tsx` is not wired into routing (dead/unfinished page).
- Backend test suite is heavy to run locally (loads ML models).
- Remaining tasks: manual browser/extension QA, optional wiring or removal of the
  Dashboard page, and a full backend test re-run in a model-cached environment.