"""Pydantic v2 request and response schemas for MindMate API."""

from datetime import date as dt_date
from typing import Literal
from pydantic import BaseModel, Field, field_validator


RoleType = Literal["user", "assistant"]
SafetyLevel = Literal["standard", "urgent-support", "clinical-boundary"]
ExtendedSafetyLevel = Literal["standard", "urgent-support", "clinical-boundary", "invalid"]
ResponseSource = Literal["ai", "guided", "safety"]
LanguageCode = Literal["en", "hinglish"]
MoodType = Literal["happy", "calm", "neutral", "anxious", "sad", "stressed"]


class ChatMessage(BaseModel):
    """Single conversation turn exchanged with MindMate."""

    role: RoleType
    content: str = Field(..., max_length=1200)


class ChatRequest(BaseModel):
    """Chat completion request containing recent conversation turns."""

    messages: list[ChatMessage] = Field(..., min_length=1, max_length=50)


class ResourceItem(BaseModel):
    """Supportive or emergency helpline entry returned when appropriate."""

    name: str
    detail: str
    contact: str
    href: str | None = None


class GuardrailMetadata(BaseModel):
    """Transparent audit metadata from rule-based pre- and post-LLM checks."""

    safety_level: ExtendedSafetyLevel
    category: str
    language: LanguageCode
    triggered_rules: list[str] = Field(default_factory=list)
    post_check_applied: bool = False
    post_check_action: str | None = None


class ChatResponse(BaseModel):
    """Structured chat response returned to the Next.js frontend."""

    reply: str
    safety: SafetyLevel
    source: ResponseSource
    provider: str | None = None
    model: str | None = None
    guardrails: GuardrailMetadata
    resources: list[ResourceItem] = Field(default_factory=list)


class GuardrailCheckRequest(BaseModel):
    """Direct input for testing rule-based guardrails independently."""

    text: str


class GuardrailCheckResponse(BaseModel):
    """Deterministic result from evaluating a single text message."""

    safety_level: ExtendedSafetyLevel
    category: str
    language: LanguageCode
    triggered_rules: list[str]
    override_message: str | None = None
    guided_fallback: str | None = None


class MoodEntryCreate(BaseModel):
    """Daily mood check-in payload."""

    mood: MoodType
    date: str
    note: str = Field(default="", max_length=500)

    @field_validator("date")
    @classmethod
    def validate_iso_date(cls, value: str) -> str:
        try:
            parsed = dt_date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Date must be a valid YYYY-MM-DD value.") from exc
        if parsed.isoformat() != value:
            raise ValueError("Date must use YYYY-MM-DD format.")
        return value

    @field_validator("note")
    @classmethod
    def strip_note(cls, value: str) -> str:
        return value.strip()


class MoodEntryOut(BaseModel):
    """Persisted mood check-in record."""

    id: str
    date: str
    mood: MoodType
    note: str
    created_at: str
    updated_at: str


class MoodListResponse(BaseModel):
    """List wrapper matching frontend mood-tracker expectations."""

    entries: list[MoodEntryOut]


class HealthResponse(BaseModel):
    """Health and active backend configuration summary."""

    status: Literal["ok"]
    service: str
    version: str
    database: Literal["connected", "error"]
    llm_provider: str
    llm_model: str | None
    llm_configured: bool
    guardrails_enabled: bool


class StatsResponse(BaseModel):
    """Privacy-preserving aggregate metrics (no user message text stored)."""

    total_chat_requests: int
    safety_breakdown: dict[str, int]
    source_breakdown: dict[str, int]
    category_breakdown: dict[str, int]
    total_mood_checkins: int
