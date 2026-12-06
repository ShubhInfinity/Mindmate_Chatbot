"""FastAPI backend entrypoint for MindMate mental health awareness chatbot."""

from contextlib import asynccontextmanager
from datetime import date as dt_date
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings, get_settings
from .database import DatabaseManager
from .guardrails import (
    CRISIS_RESOURCES,
    CLINICAL_RESOURCES,
    check_message,
    guided_response,
    resources_for_safety,
    validate_llm_output,
)
from .llm_client import generate_supportive_reply
from .schemas import (
    ChatResponse,
    ChatRequest,
    GuardrailCheckRequest,
    GuardrailCheckResponse,
    GuardrailMetadata,
    HealthResponse,
    MoodEntryCreate,
    MoodEntryOut,
    MoodListResponse,
    ResourceItem,
    StatsResponse,
)


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Create and configure the MindMate FastAPI application."""
    initial_settings = custom_settings or get_settings()
    db = DatabaseManager(initial_settings.db_path)

    def _current_settings() -> Settings:
        return custom_settings or get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        db.initialize()
        yield

    app = FastAPI(
        title=initial_settings.app_name,
        version=initial_settings.app_version,
        description=(
            "Non-clinical mental health awareness chatbot backend combining "
            "deterministic two-layer rule-based guardrails with LLM orchestration."
        ),
        lifespan=lifespan,
    )

    app.state.settings = initial_settings
    app.state.db = db

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(initial_settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(status_code=exc.status_code, content={"error": message, "detail": exc.detail})

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        first_error = exc.errors()[0]["msg"] if exc.errors() else "Invalid request payload."
        return JSONResponse(status_code=400, content={"error": first_error, "detail": exc.errors()})

    def _active_model_name(settings: Settings) -> str | None:
        provider = settings.resolved_provider()
        return {
            "gemini": settings.gemini_model,
            "openai": settings.openai_model,
            "groq": settings.groq_model,
            "ollama": settings.ollama_model,
            "custom": settings.llm_model or None,
        }.get(provider)

    @app.get("/health", response_model=HealthResponse, tags=["System"])
    def health() -> HealthResponse:
        settings = _current_settings()
        provider = settings.resolved_provider()
        return HealthResponse(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            database="connected" if db.check_connection() else "error",
            llm_provider=provider,
            llm_model=_active_model_name(settings),
            llm_configured=provider != "guided",
            guardrails_enabled=True,
        )

    @app.post("/guardrails/check", response_model=GuardrailCheckResponse, tags=["Guardrails"])
    def inspect_guardrails(payload: GuardrailCheckRequest) -> GuardrailCheckResponse:
        result = check_message(payload.text)
        return GuardrailCheckResponse(
            safety_level=result.level,  # type: ignore[arg-type]
            category=result.category,
            language=result.language,
            triggered_rules=list(result.triggered_rules),
            override_message=result.message,
            guided_fallback=guided_response(payload.text) if result.level == "standard" else None,
        )

    @app.post("/chat", response_model=ChatResponse, tags=["Chat"])
    async def chat(payload: ChatRequest) -> ChatResponse:
        settings = _current_settings()
        recent_messages = payload.messages[-settings.max_history_messages :]
        recent_assistant = tuple(msg.content for msg in recent_messages if msg.role == "assistant")
        latest = recent_messages[-1]
        if latest.role != "user":
            raise HTTPException(status_code=400, detail="Send a user message to continue.")

        safety = check_message(latest.content)
        if safety.level == "invalid":
            raise HTTPException(status_code=400, detail=safety.message or "Please enter a valid message.")

        if safety.level in {"urgent-support", "clinical-boundary"}:
            triggered = list(safety.triggered_rules)
            db.log_safety_event(
                safety_level=safety.level,
                category=safety.category,
                source="safety",
                language=safety.language,
                triggered_rules=triggered,
            )
            return ChatResponse(
                reply=safety.message or "",
                safety=safety.level,  # type: ignore[arg-type]
                source="safety",
                provider="guardrails",
                model="rule-engine-v1",
                guardrails=GuardrailMetadata(
                    safety_level=safety.level,  # type: ignore[arg-type]
                    category=safety.category,
                    language=safety.language,
                    triggered_rules=triggered,
                    post_check_applied=False,
                ),
                resources=[ResourceItem(**item) for item in resources_for_safety(safety.level)],
            )

        llm_result = await generate_supportive_reply(
            messages=recent_messages,
            settings=settings,
            category=safety.category,
            language=safety.language,
        )

        if llm_result.text is not None:
            if settings.enable_post_guardrail:
                post_check = validate_llm_output(llm_result.text, latest.content)
                triggered = list(post_check.triggered_rules)
                final_safety = post_check.safety_level
                if post_check.safety_level in {"urgent-support", "clinical-boundary"}:
                    source = "safety"
                elif post_check.overridden:
                    source = "guided"
                else:
                    source = "ai"
                final_reply = post_check.reply
                post_applied = True
                post_action = post_check.action
            else:
                final_reply = llm_result.text
                final_safety = "standard"
                source = "ai"
                triggered = []
                post_applied = False
                post_action = None

            db.log_safety_event(
                safety_level=final_safety,
                category=safety.category,
                source=source,
                language=safety.language,
                triggered_rules=triggered,
                post_check_action=post_action,
            )
            return ChatResponse(
                reply=final_reply,
                safety=final_safety,
                source=source,  # type: ignore[arg-type]
                provider=llm_result.provider,
                model=llm_result.model,
                guardrails=GuardrailMetadata(
                    safety_level=final_safety,
                    category=safety.category,
                    language=safety.language,
                    triggered_rules=triggered,
                    post_check_applied=post_applied,
                    post_check_action=post_action,
                ),
                resources=[ResourceItem(**item) for item in resources_for_safety(final_safety)],
            )

        fallback_reply = guided_response(latest.content, recent_assistant)
        db.log_safety_event(
            safety_level="standard",
            category=safety.category,
            source="guided",
            language=safety.language,
            triggered_rules=[],
            post_check_action=llm_result.fallback_reason,
        )
        return ChatResponse(
            reply=fallback_reply,
            safety="standard",
            source="guided",
            provider="guided",
            model="rule-engine-v1",
            guardrails=GuardrailMetadata(
                safety_level="standard",
                category=safety.category,
                language=safety.language,
                triggered_rules=[],
                post_check_applied=False,
                post_check_action=llm_result.fallback_reason,
            ),
            resources=[],
        )

    @app.get("/moods", response_model=MoodListResponse, tags=["Mood Tracker"])
    def get_moods(
        from_date: str = Query(..., alias="from"),
        to_date: str = Query(..., alias="to"),
    ) -> MoodListResponse:
        try:
            start = dt_date.fromisoformat(from_date)
            end = dt_date.fromisoformat(to_date)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Provide a valid mood history date range.") from exc
        if start.isoformat() != from_date or end.isoformat() != to_date or start > end:
            raise HTTPException(status_code=400, detail="Provide a valid mood history date range.")
        entries = db.list_moods(from_date, to_date)
        return MoodListResponse(entries=entries)

    @app.post("/moods", response_model=MoodEntryOut, status_code=201, tags=["Mood Tracker"])
    def save_mood(payload: MoodEntryCreate) -> MoodEntryOut:
        return db.upsert_mood(date=payload.date, mood=payload.mood, note=payload.note)

    @app.delete("/moods/{entry_id}", tags=["Mood Tracker"])
    def delete_mood(entry_id: str) -> dict[str, bool]:
        deleted = db.delete_mood(entry_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Mood check-in not found.")
        return {"deleted": True}

    @app.get("/stats", response_model=StatsResponse, tags=["System"])
    def stats() -> StatsResponse:
        return StatsResponse(**db.get_stats())

    @app.get("/resources", tags=["Resources"])
    def resources() -> dict[str, list[dict[str, str | None]]]:
        return {
            "urgent_support": [dict(item) for item in CRISIS_RESOURCES],
            "clinical_care": [dict(item) for item in CLINICAL_RESOURCES],
        }

    return app


app = create_app()
