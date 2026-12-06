"""Multi-provider async LLM client with deterministic fallback support."""

from dataclasses import dataclass
import httpx

from .config import Settings
from .schemas import ChatMessage


SYSTEM_PROMPT = (
    "You are MindMate, a warm, non-clinical mental health awareness and wellbeing companion. "
    "Start by reflecting the specific situation the user shared rather than giving a generic greeting. "
    "Give one small, optional, realistic next step that fits their context, then ask at most one gentle open question. "
    "Keep the response concise (2-4 short sentences) and natural; match the user's language, including Hinglish when they write in Hinglish. "
    "Never diagnose a mental health condition, claim to be a therapist or doctor, prescribe or interpret medication, "
    "provide treatment plans, or promise confidentiality or guaranteed safety. "
    "Do not shame, pressure, minimize, or overwhelm. Never provide self-harm or violence instructions. "
    "If immediate danger or self-harm intent appears, encourage local emergency help and a trusted person (India: 112 and Tele-MANAS 14416). "
    "For clinical requests, set a kind boundary and suggest a licensed professional."
)


@dataclass(frozen=True)
class LLMResult:
    """Result from attempting an upstream LLM call."""

    text: str | None
    provider: str
    model: str | None
    fallback_reason: str | None = None


def _build_system_prompt(category: str, language: str) -> str:
    return (
        f"{SYSTEM_PROMPT}\n"
        f"[Context hint: topic={category}, preferred_language={language}. Keep reply supportive, non-clinical, and concise.]"
    )


async def _call_gemini(
    messages: list[ChatMessage],
    system_prompt: str,
    api_key: str,
    model: str,
    timeout_seconds: float,
) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    contents = [
        {
            "role": "model" if msg.role == "assistant" else "user",
            "parts": [{"text": msg.content}],
        }
        for msg in messages
    ]
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.6,
            "maxOutputTokens": 260,
        },
    }
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(url, params={"key": api_key}, json=payload)
        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini returned no candidates")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts).strip()
    if not text:
        raise ValueError("Gemini returned empty text")
    return text


async def _call_openai_compatible(
    messages: list[ChatMessage],
    system_prompt: str,
    base_url: str,
    api_key: str,
    model: str,
    timeout_seconds: float,
) -> str:
    url = f"{base_url}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            *[{"role": msg.role, "content": msg.content} for msg in messages],
        ],
        "temperature": 0.6,
        "max_tokens": 260,
    }
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()

    choices = data.get("choices") or []
    if not choices:
        raise ValueError("LLM returned no choices")
    message = choices[0].get("message") or {}
    content = message.get("content", "")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    text = str(content).strip()
    if not text:
        raise ValueError("LLM returned empty content")
    return text


async def generate_supportive_reply(
    messages: list[ChatMessage],
    settings: Settings,
    category: str,
    language: str,
) -> LLMResult:
    """Invoke the configured LLM provider or signal fallback to guided responses."""
    provider = settings.resolved_provider()
    system_prompt = _build_system_prompt(category=category, language=language)

    if provider in {"guided", "none"}:
        return LLMResult(text=None, provider="guided", model=None, fallback_reason="no_llm_configured")

    try:
        if provider == "gemini":
            if not settings.gemini_api_key:
                return LLMResult(text=None, provider="guided", model=None, fallback_reason="missing_gemini_key")
            text = await _call_gemini(
                messages=messages,
                system_prompt=system_prompt,
                api_key=settings.gemini_api_key,
                model=settings.gemini_model,
                timeout_seconds=settings.llm_timeout_seconds,
            )
            return LLMResult(text=text, provider="gemini", model=settings.gemini_model)

        provider_configs = {
            "openai": (settings.openai_base_url, settings.openai_api_key, settings.openai_model),
            "groq": ("https://api.groq.com/openai/v1", settings.groq_api_key, settings.groq_model),
            "ollama": (settings.ollama_base_url, "", settings.ollama_model),
            "custom": (settings.llm_base_url, settings.llm_api_key, settings.llm_model),
        }
        if provider not in provider_configs:
            return LLMResult(text=None, provider="guided", model=None, fallback_reason=f"unsupported_provider:{provider}")

        base_url, api_key, model = provider_configs[provider]
        if not base_url or not model or (provider in {"openai", "groq"} and not api_key):
            return LLMResult(text=None, provider="guided", model=None, fallback_reason=f"incomplete_config:{provider}")

        text = await _call_openai_compatible(
            messages=messages,
            system_prompt=system_prompt,
            base_url=base_url,
            api_key=api_key,
            model=model,
            timeout_seconds=settings.llm_timeout_seconds,
        )
        return LLMResult(text=text, provider=provider, model=model)
    except Exception as exc:
        return LLMResult(
            text=None,
            provider=provider,
            model=None,
            fallback_reason=type(exc).__name__,
        )
