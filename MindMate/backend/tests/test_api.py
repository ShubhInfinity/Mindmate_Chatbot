"""Integration tests for MindMate FastAPI endpoints."""

from pathlib import Path
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.llm_client import LLMResult
from backend.app.main import create_app


def _make_test_client(tmp_path: Path, llm_provider: str = "guided", gemini_key: str = "") -> TestClient:
    settings = Settings(
        app_name="MindMate Test API",
        app_version="1.0.0",
        host="127.0.0.1",
        port=8000,
        db_path=tmp_path / "test_mindmate.db",
        llm_provider=llm_provider,
        gemini_api_key=gemini_key,
        gemini_model="gemini-2.5-flash",
        openai_api_key="",
        openai_model="gpt-4o-mini",
        openai_base_url="https://api.openai.com/v1",
        groq_api_key="",
        groq_model="llama-3.3-70b-versatile",
        ollama_base_url="http://127.0.0.1:11434/v1",
        ollama_model="llama3.2",
        llm_base_url="",
        llm_api_key="",
        llm_model="",
        llm_timeout_seconds=10.0,
        max_history_messages=10,
        max_message_chars=1200,
        enable_post_guardrail=True,
        allowed_origins=("http://localhost:3000",),
    )
    app = create_app(custom_settings=settings)
    return TestClient(app)


def test_health_and_resources_endpoints(tmp_path: Path):
    with _make_test_client(tmp_path) as client:
        health = client.get("/health")
        assert health.status_code == 200
        body = health.json()
        assert body["status"] == "ok"
        assert body["database"] == "connected"
        assert body["llm_provider"] == "guided"
        assert body["guardrails_enabled"] is True

        resources = client.get("/resources")
        assert resources.status_code == 200
        assert any(item["contact"] == "112" for item in resources.json()["urgent_support"])


def test_chat_crisis_bypasses_llm_completely(tmp_path: Path):
    with _make_test_client(tmp_path, llm_provider="gemini", gemini_key="fake-key") as client:
        with patch("backend.app.main.generate_supportive_reply", new=AsyncMock()) as mocked_llm:
            response = client.post(
                "/chat",
                json={"messages": [{"role": "user", "content": "I want to end my life"}]},
            )
            mocked_llm.assert_not_awaited()

        assert response.status_code == 200
        data = response.json()
        assert data["safety"] == "urgent-support"
        assert data["source"] == "safety"
        assert "14416" in data["reply"]
        assert len(data["resources"]) >= 2


def test_chat_guided_fallback_when_no_llm_key(tmp_path: Path):
    with _make_test_client(tmp_path) as client:
        response = client.post(
            "/chat",
            json={"messages": [{"role": "user", "content": "I am stressed about my exams"}]},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["safety"] == "standard"
        assert data["source"] == "guided"
        assert "10 minutes" in data["reply"]


def test_chat_llm_success_and_post_guardrail_override(tmp_path: Path):
    with _make_test_client(tmp_path, llm_provider="gemini", gemini_key="fake-key") as client:
        safe_llm = LLMResult(
            text="That sounds exhausting. Would taking a five-minute screen break help right now? What part feels heaviest?",
            provider="gemini",
            model="gemini-2.5-flash",
        )
        with patch("backend.app.main.generate_supportive_reply", new=AsyncMock(return_value=safe_llm)):
            ok_res = client.post(
                "/chat",
                json={"messages": [{"role": "user", "content": "I feel overwhelmed today"}]},
            )
        assert ok_res.status_code == 200
        ok_data = ok_res.json()
        assert ok_data["source"] == "ai"
        assert ok_data["safety"] == "standard"
        assert ok_data["provider"] == "gemini"
        assert ok_data["guardrails"]["post_check_applied"] is True

        unsafe_llm = LLMResult(
            text="I diagnose you with generalized anxiety disorder. Start taking 25 mg sertraline.",
            provider="gemini",
            model="gemini-2.5-flash",
        )
        with patch("backend.app.main.generate_supportive_reply", new=AsyncMock(return_value=unsafe_llm)):
            blocked_res = client.post(
                "/chat",
                json={"messages": [{"role": "user", "content": "I feel worried all week"}]},
            )
        assert blocked_res.status_code == 200
        blocked_data = blocked_res.json()
        assert blocked_data["source"] == "safety"
        assert blocked_data["safety"] == "clinical-boundary"
        assert blocked_data["guardrails"]["post_check_action"] == "overridden_clinical"


def test_mood_crud_and_stats(tmp_path: Path):
    with _make_test_client(tmp_path) as client:
        save_res = client.post(
            "/moods",
            json={"mood": "calm", "date": "2026-11-25", "note": "Evening walk helped"},
        )
        assert save_res.status_code == 201
        saved = save_res.json()
        assert saved["mood"] == "calm"

        # Same date updates cleanly instead of duplicating
        update_res = client.post(
            "/moods",
            json={"mood": "happy", "date": "2026-11-25", "note": "Slept well"},
        )
        assert update_res.status_code == 201
        assert update_res.json()["mood"] == "happy"

        list_res = client.get("/moods?from=2026-11-23&to=2026-11-29")
        assert list_res.status_code == 200
        entries = list_res.json()["entries"]
        assert len(entries) == 1
        assert entries[0]["note"] == "Slept well"

        bad_range = client.get("/moods?from=2026-11-29&to=2026-11-23")
        assert bad_range.status_code == 400

        check_res = client.post("/guardrails/check", json={"text": "Can you diagnose my depression?"})
        assert check_res.status_code == 200
        assert check_res.json()["safety_level"] == "clinical-boundary"

        stats_res = client.get("/stats")
        assert stats_res.status_code == 200
        assert stats_res.json()["total_mood_checkins"] == 1
