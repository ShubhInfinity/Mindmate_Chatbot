"""Unit tests for multi-provider async LLM client."""

import asyncio
import json
from pathlib import Path
import httpx

from backend.app.config import Settings
from backend.app.llm_client import generate_supportive_reply
from backend.app.schemas import ChatMessage


def _settings(provider: str, **overrides) -> Settings:
    base = {
        "app_name": "MindMate Test",
        "app_version": "1.0.0",
        "host": "127.0.0.1",
        "port": 8000,
        "db_path": Path("test.db"),
        "llm_provider": provider,
        "gemini_api_key": "",
        "gemini_model": "gemini-2.5-flash",
        "openai_api_key": "",
        "openai_model": "gpt-4o-mini",
        "openai_base_url": "https://api.openai.com/v1",
        "groq_api_key": "",
        "groq_model": "llama-3.3-70b-versatile",
        "ollama_base_url": "http://127.0.0.1:11434/v1",
        "ollama_model": "llama3.2",
        "llm_base_url": "",
        "llm_api_key": "",
        "llm_model": "",
        "llm_timeout_seconds": 5.0,
        "max_history_messages": 10,
        "max_message_chars": 1200,
        "enable_post_guardrail": True,
        "allowed_origins": ("http://localhost:3000",),
    }
    base.update(overrides)
    return Settings(**base)


def test_gemini_request_and_response(monkeypatch):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": "Take one slow breath. What feels most pressing?"}]}}
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient

    def mock_client(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", mock_client)

    settings = _settings("gemini", gemini_api_key="test-gemini-key")
    result = asyncio.run(
        generate_supportive_reply(
            messages=[ChatMessage(role="user", content="Exams are stressing me out")],
            settings=settings,
            category="exam-stress",
            language="en",
        )
    )
    assert result.provider == "gemini"
    assert result.text == "Take one slow breath. What feels most pressing?"
    assert "key=test-gemini-key" in captured["url"]
    assert captured["body"]["contents"][0]["role"] == "user"


def test_openai_compatible_and_error_fallback(monkeypatch):
    def ok_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer groq-secret"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Start with one small topic for 10 minutes."}}]},
        )

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *a, **kw: real_client(*a, transport=httpx.MockTransport(ok_handler), **kw),
    )

    groq_settings = _settings("groq", groq_api_key="groq-secret")
    ok = asyncio.run(
        generate_supportive_reply(
            messages=[ChatMessage(role="user", content="Too many deadlines")],
            settings=groq_settings,
            category="exam-stress",
            language="en",
        )
    )
    assert ok.provider == "groq"
    assert ok.text == "Start with one small topic for 10 minutes."

    def error_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "upstream down"})

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *a, **kw: real_client(*a, transport=httpx.MockTransport(error_handler), **kw),
    )
    fallback = asyncio.run(
        generate_supportive_reply(
            messages=[ChatMessage(role="user", content="Too many deadlines")],
            settings=groq_settings,
            category="exam-stress",
            language="en",
        )
    )
    assert fallback.text is None
    assert fallback.fallback_reason == "HTTPStatusError"
