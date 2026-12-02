# Saral — Cognitive Accessibility Simplifier for Government Documents

## What Saral is

Saral is an AI-powered system that simplifies complex government documents so
ordinary citizens can understand them. A citizen can upload a PDF, image or text
file, paste a government web page URL, or (with the Chrome extension) read the
page they are already on. Saral extracts the text, simplifies it while keeping
the facts, shows an Instant Summary of the key points, translates the result into
one of 12 Indian languages, and reads it aloud.

The problem it solves: government notices are long, dense and hard to read. This
creates a barrier to accessing information and services. Saral bridges that gap
with one pipeline that extracts, simplifies, validates, translates and speaks the
content.

## Main features

- **Document ingestion** — PDF, TXT, DOCX/DOC, JPG/PNG uploads, plus URL
  extraction from government web pages (with SSRF protection).
- **OCR** for scanned documents and images (Tesseract).
- **NLP preprocessing** — sentences, named entities, part-of-speech, key phrases
  (spaCy).
- **LLM simplification** with fact preservation, using Gemini, OpenAI, Groq,
  OpenRouter or a Mock provider (or automatic fallback between them).
- **Rate-limit aware retries** — long documents are chunked; a provider 429 is
  retried after the delay the provider asks for, with a fallback provider.
- **Structured information extraction** — deadlines, amounts, ages, documents,
  eligibility, conditions and more.
- **Fidelity checks** — the simplified text must not add facts, drop qualifiers
  or swap entity types that the source does not support.
- **Instant Summary** — the key facts, built by the backend and shown the same
  way on the website and in the extension.
- **Readability analysis** — Flesch Reading Ease and Flesch-Kincaid Grade Level.
- **Translation** to/from English across 12 languages (NLLB-200 model).
- **Text-to-speech** in 10 languages (Microsoft Edge TTS), with Punjabi via a
  multilingual voice and Odia marked unavailable.
- **Accounts and history** — email/password sign-up and login (JWT), a personal
  document history, and an editable profile (PostgreSQL).
- **Guest access** — the website demo and the Chrome extension work without an
  account; only history and profile require login.
- **Chrome extension** — "Saral — Browser Copilot", a Manifest V3 extension that
  reads the current page or a selection and uses the same backend.

## Technologies used

### Backend (Python 3.11+)
- FastAPI, Uvicorn, Pydantic / pydantic-settings
- SQLAlchemy 2.x + psycopg 3 (PostgreSQL), Alembic migrations
- PyJWT + argon2-cffi (authentication)
- spaCy (NLP), pypdf, pytesseract + Pillow (OCR), BeautifulSoup4 (web)
- transformers + torch + sentencepiece (NLLB-200 translation)
- edge-tts (text-to-speech), textstat (readability)
- httpx / requests, pytest + pytest-asyncio

### Frontend (React 19)
- React 19, React Router 7, Vite 8, TypeScript 6
- Tailwind CSS 3, PostCSS, Autoprefixer, lucide-react icons
- Oxlint for linting

### Chrome extension (Manifest V3)
- React 19, TypeScript 6, Vite 8, Tailwind CSS 3
- Node's built-in `node:test` runner for tests (no extra test dependency)
- Reuses the website design tokens; contains no AI/translation/TTS of its own

## Project structure

```
MiniProject_CSE7102/
├── backend/
│   ├── app/
│   │   ├── api/routes/      health, auth, user, documents, simplification,
│   │   │                    extraction, validation, readability,
│   │   │                    translation, tts, history
│   │   ├── core/            config, logging, security, languages,
│   │   │                    glossary, password
│   │   ├── db/              database, models
│   │   ├── schemas/         request/response models
│   │   ├── services/        document, pdf, webpage, ocr, image, nlp,
│   │   │                    llm, llm_retry, extraction, validation,
│   │   │                    advanced_validation, readability, summary,
│   │   │                    text_fidelity, translation, tts, history,
│   │   │                    auth
│   │   └── utils/           file, ocr, text helpers
│   ├── tests/               pytest suite + fixtures
│   ├── alembic/             database migrations
│   ├── postman/             Postman collection
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      sections, InstantSummary, SimplifiedMarkdown,
│   │   │                    AudioPlaybackSection, Navbar, Footer, …
│   │   ├── pages/           Home, Login, SignUp, History, HistoryDetail,
│   │   │                    EditProfile (Dashboard is not routed)
│   │   ├── context/         AuthContext (JWT session state)
│   │   ├── services/        api client, language config
│   │   └── __tests__/       node:test unit tests
│   ├── public/              favicon, hero illustration, icons
│   └── package.json
├── extension/
│   ├── manifest.json, popup.html
│   ├── src/                 background, content, popup, services, shared,
│   │                        styles, types, __tests__
│   ├── scripts/             verify-backend, verify-scholarship, verify-dist
│   └── README.md            full extension documentation
├── shared/saral-ui/         markdown.ts — shared Markdown parser
├── docs/                    system-architecture.svg / .png
├── README.md
└── PROJECT-STATUS.md
```

## Install and run the backend

```bash
cd backend
python -m venv .venv
# activate the venv, then:
pip install -r requirements.txt
python -m spacy download en_core_web_sm
copy .env.example .env      # then edit .env with your settings
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Notes:
- Tesseract OCR must be installed on the system for OCR features.
- PostgreSQL is used for accounts and history. The app starts without a database,
  but login/history will not work until `DATABASE_URL` points to a running
  PostgreSQL instance and migrations are applied (`alembic upgrade head`).
- API docs: `http://localhost:8000/docs` (Swagger), `/redoc`, `/openapi.json`.

## Install and run the frontend

```bash
cd frontend
npm install
npm run dev        # start the dev server
npm run build      # production build
npm run lint       # oxlint
npm test           # node:test unit tests
```

The frontend talks to the backend at `http://127.0.0.1:8000` by default (see
`frontend/src/services/api.ts`).

## Build and load the Chrome extension

```bash
cd extension
npm install
npm run build      # -> extension/dist (self-contained, loadable)
```

Then in Chrome: open `chrome://extensions`, enable **Developer mode**, click
**Load unpacked**, and select the `extension/dist` folder. The default backend
address is `http://127.0.0.1:8000` and can be changed from the popup. Press
`Alt+S` (Chrome 127+) to open Saral from any page. Full details are in
[`extension/README.md`](extension/README.md).

## Environment variables

Copy `backend/.env.example` to `backend/.env` and fill in the values you need.
Never commit `.env` (it is gitignored) and never put real secrets in
`.env.example`. Key variables:

- App: `APP_NAME`, `VERSION`, `ENVIRONMENT`, `DEBUG`, `HOST`, `PORT`
- CORS: `CORS_ORIGINS`, `CORS_ORIGIN_REGEX` (matches Chrome extension origins)
- Uploads: `MAX_FILE_SIZE_MB`, `UPLOAD_DIRECTORY`, `GENERATED_DIRECTORY`
- LLM: `LLM_PROVIDER` (auto/gemini/openai/groq/openrouter/mock), `LLM_MODEL`,
  `LLM_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`,
  `LLM_MAX_TOKENS`, `LLM_TEMPERATURE`
- Rate limit: `LLM_MAX_RETRIES`, `LLM_RETRY_BASE_DELAY`, `LLM_RETRY_MAX_DELAY`,
  `LLM_RETRY_JITTER`, `LLM_SIMPLIFICATION_TIMEOUT`
- Translation: `TRANSLATION_PROVIDER` (nllb), `TRANSLATION_API_KEY`
- TTS: `TTS_PROVIDER` (edge-tts), `TTS_API_KEY`
- Database: `DATABASE_URL`, `USE_DATABASE`
- Auth: `JWT_SECRET_KEY` (required in production; set a long random value)
- Logging: `LOG_LEVEL`

## Basic testing

```bash
# Backend (from backend/)
python -m pytest tests/ -v

# Frontend (from frontend/)
npm test

# Extension (from extension/)
npm test
npm run verify:backend      # live checks against a running backend
npm run verify:scholarship  # live Instant Summary check
```

See `PROJECT-STATUS.md` for the current verified test and build results.

## Security highlights

- File upload allow-list, size limit and filename sanitization.
- SSRF protection blocks non-HTTP schemes, localhost, private and link-local IPs.
- Path-traversal protection on generated file paths.
- Passwords hashed with argon2; JWT access/refresh tokens in HttpOnly cookies.
- Secrets loaded from `.env` (gitignored), never hardcoded.
- Chrome extension origins allowed by regex only; web origins must be listed in
  `CORS_ORIGINS`.

## API documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI schema: `http://localhost:8000/openapi.json`
- Postman collection: `backend/postman/Cognitive-Accessibility-Simplifier.postman_collection.json`