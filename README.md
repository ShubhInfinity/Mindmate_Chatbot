# 🧠 MindMate – Mental Health Awareness Chatbot Using LLM

**Project ID:** P_114  
**Branch:** B.Tech – Electronics and Communication Engineering (ECE)  
**Developer:** Shubh Gupta  
**College:** ABES Engineering College  
**Academic Year:** 2026–27

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Frontend-Next.js-black)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19-blue)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-blue)](https://www.typescriptlang.org/)
[![Database](https://img.shields.io/badge/Database-SQLite-lightgrey)](https://www.sqlite.org/)

## 📌 About the Project

**MindMate** is an AI-powered Mental Health Awareness Chatbot designed to provide empathetic, supportive, and non-clinical conversations using Large Language Models (LLMs) and rule-based safety guardrails.

The project combines Artificial Intelligence, Natural Language Processing (NLP), Python, FastAPI, and Next.js to create a supportive digital wellbeing platform.

Unlike conventional rule-based chatbots, MindMate uses multiple LLM providers while maintaining deterministic safety checks before and after AI response generation.

It supports both **English and Hinglish** conversations.

## 🎯 Objectives

- Develop an AI-powered mental health awareness chatbot.
- Provide supportive conversations in English and Hinglish.
- Implement a two-layer rule-based safety guardrail system.
- Prevent unsafe medical advice and clinical diagnosis.
- Integrate multiple Large Language Model providers.
- Provide daily mood tracking and weekly mood visualization.
- Implement interactive grounding and breathing exercises.
- Maintain privacy through anonymized safety-event logging.

## ✨ Key Features

### 1. AI Supportive Chat
- Interactive AI-powered chatbot.
- English and Hinglish language support.
- Context-aware conversational responses.
- Multi-turn conversation support.
- Guided Support fallback when AI providers are unavailable.

### 2. Two-Layer Safety Guardrails
- Pre-LLM input classification.
- Post-LLM output verification.
- Crisis escalation handling.
- Clinical-boundary enforcement.
- Prompt-injection protection.
- Unsafe response interception.

### 3. Multi-Provider LLM Integration

Supports:
- Google Gemini
- OpenAI
- Groq
- Local Ollama
- Custom OpenAI-compatible APIs

### 4. Grounding & Breathing Exercises
- Interactive 5–4–3–2–1 grounding exercise.
- Paced breathing timer.
- Guided wellbeing activities.

### 5. Daily Mood Tracker
- Daily mood check-ins.
- Multiple mood categories.
- Optional personal reflection notes.
- Weekly mood visualization using Recharts.

### 6. Emergency Resources
- Emergency helpline: 112
- Tele-MANAS: 14416
- Accessible emergency resource cards.

### 7. Privacy & Data Protection
- SQLite database with WAL mode.
- Daily mood persistence.
- Anonymized safety-event telemetry.
- Raw chat messages are not stored in the safety-event database.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Backend Language | Python 3.12 |
| Backend Framework | FastAPI |
| API Server | Uvicorn |
| Frontend | Next.js 16 |
| UI Library | React 19 |
| Programming Language | TypeScript 5.7 |
| Styling | Tailwind CSS v4 |
| Database | SQLite 3 |
| LLM Integration | Gemini, OpenAI, Groq, Ollama |
| HTTP Client | Async HTTPX |
| Data Validation | Pydantic v2 |
| Charts | Recharts 3 |
| Testing | Pytest, Unittest |

## 🏗️ System Architecture

MindMate follows a four-tier architecture:

1. **Presentation Layer:** Next.js, React, Tailwind CSS and Recharts.
2. **API Gateway & Safety Layer:** Python FastAPI with two-layer rule-based guardrails.
3. **Processing & Persistence Layer:** LLM orchestration and SQLite database.
4. **LLM Provider Layer:** External and local AI providers.

### Basic Workflow

```text
        USER MESSAGE
             |
             v
       NEXT.JS FRONTEND
             |
             v
       FASTAPI BACKEND
             |
             v
      PRE-LLM GUARDRAILS
             |
       +-----+------+
       |            |
     Unsafe       Standard
       |            |
       v            v
  SAFETY RESPONSE  LLM ORCHESTRATOR
       |            |
       |            v
       |       AI PROVIDER
       |            |
       |            v
       |     POST-LLM CHECK
       |            |
       +-----+------+
             |
             v
       VERIFIED RESPONSE
             |
             v
        CHAT INTERFACE
```

## 📂 Main Project Modules

| Module | Description |
|---|---|
| Guardrail Engine | Pre-LLM and Post-LLM safety verification |
| LLM Orchestrator | Multi-provider AI communication |
| Configuration Manager | Environment configuration and hot reload |
| Database Manager | SQLite persistence and anonymized telemetry |
| FastAPI Service | REST API endpoints |
| Next.js API Proxy | Frontend-to-backend communication |
| Wellbeing UI | Chat, grounding, mood tracker and resources |

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.12
- Node.js
- pnpm
- Visual Studio Code
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/ShubhInfinity/Mindmate_Chatbot.git
```

### Step 2: Open the Project

```bash
cd Mindmate_Chatbot
```

### Step 3: Configure Environment

Configure the required environment variables and AI provider credentials in the project's `.env` configuration files.

Never upload API keys or private credentials to GitHub.

### Step 4: Install Dependencies

Install Python backend dependencies using the project's requirements file and frontend dependencies using pnpm.

```bash
pnpm install
```

### Step 5: Run the Project

On Windows, use the provided launch script if included:

```bash
run-mindmate.bat
```

Alternatively, start the backend and frontend using their respective development commands documented in the project configuration.

## 🧪 Testing

The project includes automated testing using:

- Python Unittest
- Pytest
- FastAPI TestClient
- TypeScript type checking
- Next.js production build
- API integration testing

The documented validation results include:

- 8/8 Unittest cases passed.
- 16/16 Pytest cases passed.
- TypeScript type checking completed.
- Next.js production build completed.

## 🔐 Safety & Limitations

MindMate is designed exclusively for mental health awareness and supportive conversations.

It does not:
- Diagnose mental health conditions.
- Prescribe medication.
- Replace professional mental health support.
- Provide clinical treatment.

The rule-based guardrail system is designed to identify potentially unsafe requests and direct users toward appropriate support resources.

## 🚀 Future Scope

- Semantic and embedding-based safety classification.
- Support for Hindi and additional Indian languages.
- Optional encrypted user accounts.
- Voice-based interaction.
- Improved accessibility.
- Cloud-based deployment using Docker.

## 👨‍💻 Developer

**Shubh Gupta**  
B.Tech – Electronics and Communication Engineering (ECE)  
ABES Engineering College

**Project:** MindMate – Mental Health Awareness Chatbot Using LLM with Rule-Based Safety Guardrails.

## 🔗 GitHub Repository

[View Source Code – MindMate Chatbot](https://github.com/ShubhInfinity/Mindmate_Chatbot)

## 📄 License

This project is developed for academic and educational purposes.

---

**MindMate – Technology with Empathy. Building Safer AI Conversations.** 💚
