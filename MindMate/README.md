# MindMate — Mental Health Awareness Chatbot

**Non-clinical supportive responses with two-layer rule-based guardrails using Python, FastAPI, LLM orchestration, and Next.js.**

> MindMate is an awareness and peer-style wellbeing companion. It is **not** therapy, medical advice, diagnosis, or an emergency service.

## Architecture

- **Frontend (Next.js App Router + React + Tailwind + Recharts)**:
  - `Supportive Chat`: Multi-turn conversation with topic prompts, live backend status badge, and clear safety/helpline cards.
  - `Grounding Exercises`: Interactive 5–4–3–2–1 sensory check and paced breathing timer.
  - `Mood Tracker`: Daily check-ins and weekly chart persisted in SQLite via FastAPI.
  - `Helpful Resources`: Non-clinical guidance and emergency helplines (India `112`, Tele-MANAS `14416`).
  - Next.js API routes (`/api/chat`, `/api/moods`, `/api/health`, `/api/stats`) proxy directly to the Python FastAPI backend.

- **Backend (`backend/` — Python 3.12 + FastAPI + SQLite)**:
  - **Pre-LLM Rule-Based Guardrails (`backend/app/guardrails.py`)**:
    1. Input validation (non-empty, max 1,200 characters).
    2. Crisis escalation (`urgent-support`) for self-harm, suicide, or harm-to-others patterns (English + Hinglish) — **bypasses the LLM** and immediately returns crisis resources (`112`, Tele-MANAS `14416`).
    3. Clinical boundary (`clinical-boundary`) for diagnosis, medication/dosage requests, or prompt-injection attempts — **bypasses the LLM** and recommends licensed care.
    4. Topic & language classification (`exam-stress`, `sleep-rest`, `loneliness`, `supporting-friend`, `overwhelm-anxiety`, `sadness-low-mood`, English/Hinglish).
  - **Multi-Provider LLM Orchestrator (`backend/app/llm_client.py`)**:
    - Supports **Google Gemini**, **OpenAI**, **Groq**, **local Ollama**, or any **OpenAI-compatible endpoint**.
    - Automatically falls back to context-aware rule-based `guided_response` when no API key is configured or an upstream API fails.
  - **Post-LLM Output Guardrails (`validate_llm_output`)**:
    - Verifies generated LLM responses before delivery and overrides any accidental diagnoses, medication advice, clinical impersonation, or unsafe content.
  - **SQLite Persistence (`backend/app/database.py`)**:
    - Persists daily mood check-ins (`moods`) and strictly anonymized guardrail telemetry (`safety_events`, storing no raw user messages).

## Quick Start

### 1. Configure Python Backend

Copy `backend/.env.example` to `backend/.env` and add an API key if you want live LLM responses (optional — without a key, MindMate runs cleanly in Guided Support mode):

```powershell
Copy-Item backend\.env.example backend\.env
```

Start the FastAPI backend:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive API docs are available at `http://127.0.0.1:8000/docs`.

### 2. Start the Next.js Frontend

```powershell
pnpm dev
```

Or launch both backend and frontend together with:

```powershell
.\start-dev.ps1
```

Then open `http://localhost:3000`.

## Running Tests

```powershell
# Python guardrail, LLM client, and FastAPI integration tests
.\backend\.venv\Scripts\python.exe -m unittest test_python_guardrails.py -v
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v

# Frontend build check
pnpm build
```
