"""FastAPI routes for the morning digest."""

from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from openjarvis.agents.digest_store import DigestStore
from openjarvis.cli.digest_cmd import _save_digest_schedule
from openjarvis.core.config import DEFAULT_CONFIG_PATH, load_config


class ScheduleUpdate(BaseModel):
    """Request body for updating the digest schedule."""

    enabled: bool
    cron: Optional[str] = None


def _generate_digest_sync() -> str:
    """Generate a digest with the whole Jarvis lifecycle on one worker."""
    from openjarvis.sdk import Jarvis

    with Jarvis() as jarvis:
        return jarvis.ask("Generate my morning digest", agent="morning_digest")


class _DigestTaskRunner:
    """Adapt scheduled task execution to the digest agent lifecycle."""

    def ask(self, prompt: str, *, agent: str = "morning_digest", **_kwargs) -> str:
        if agent != "morning_digest":
            raise ValueError("Digest scheduler only accepts morning_digest tasks")
        return _generate_digest_sync()


def create_digest_router(*, db_path: str = "") -> APIRouter:
    """Create a digest API router and manage its persistent background schedule."""
    router = APIRouter(prefix="/api/digest", tags=["digest"])
    store = DigestStore(db_path=db_path) if db_path else DigestStore()
    scheduler_store = None
    scheduler = None

    def _get_scheduler():
        nonlocal scheduler_store, scheduler
        if scheduler is None:
            from openjarvis.scheduler.scheduler import TaskScheduler
            from openjarvis.scheduler.store import SchedulerStore

            scheduler_db = DEFAULT_CONFIG_PATH.parent / "scheduler.db"
            scheduler_store = SchedulerStore(scheduler_db)
            scheduler = TaskScheduler(
                scheduler_store,
                system=_DigestTaskRunner(),
                poll_interval=15,
            )
        return scheduler

    def _sync_schedule(enabled: bool, cron: str) -> None:
        active_scheduler = _get_scheduler()
        timezone_name = load_config().digest.timezone
        existing = active_scheduler.list_tasks(status="active")
        matching = [
            task
            for task in existing
            if task.agent == "morning_digest"
            and task.schedule_type == "cron"
            and task.schedule_value == cron
            and (task.metadata or {}).get("timezone") == timezone_name
        ]
        if enabled and len(matching) == 1:
            return
        for task in existing:
            if task.agent == "morning_digest":
                active_scheduler.cancel_task(task.id)
        if enabled:
            active_scheduler.create_task(
                prompt="Generate my morning digest",
                schedule_type="cron",
                schedule_value=cron,
                agent="morning_digest",
                metadata={"timezone": timezone_name},
            )
            active_scheduler.start()

    @router.on_event("startup")
    async def _start_digest_scheduler() -> None:
        cfg = load_config()
        if cfg.digest.enabled:
            _sync_schedule(True, cfg.digest.schedule)
            _get_scheduler().start()

    @router.on_event("shutdown")
    async def _stop_digest_scheduler() -> None:
        nonlocal scheduler_store
        if scheduler is not None:
            scheduler.stop()
        if scheduler_store is not None:
            scheduler_store.close()
            scheduler_store = None

    @router.get("")
    async def get_digest():
        """Return the latest digest artifact."""
        artifact = store.get_today()
        if artifact is None:
            raise HTTPException(status_code=404, detail="No digest for today")
        return {
            "text": artifact.text,
            "sections": artifact.sections,
            "sources_used": artifact.sources_used,
            "generated_at": artifact.generated_at.isoformat(),
            "model_used": artifact.model_used,
            "voice_used": artifact.voice_used,
            "audio_available": (
                artifact.audio_path.exists() if artifact.audio_path.name else False
            ),
        }

    @router.get("/audio")
    async def get_digest_audio():
        """Stream the digest audio file."""
        artifact = store.get_today()
        if artifact is None:
            raise HTTPException(status_code=404, detail="No digest for today")
        if not artifact.audio_path.exists():
            raise HTTPException(status_code=404, detail="Audio not available")
        return FileResponse(
            str(artifact.audio_path),
            media_type="audio/mpeg",
            filename="digest.mp3",
        )

    @router.post("/generate")
    async def generate_digest():
        """Force re-generation of the digest."""
        try:
            result = await asyncio.to_thread(_generate_digest_sync)
            return {"status": "ok", "text": result}
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))

    @router.get("/history")
    async def get_digest_history():
        """Return past digests."""
        history = store.history(limit=10)
        return [
            {
                "text": a.text[:200],
                "generated_at": a.generated_at.isoformat(),
                "model_used": a.model_used,
                "voice_used": a.voice_used,
            }
            for a in history
        ]

    @router.get("/schedule")
    async def get_schedule():
        """Return the current digest schedule configuration."""
        cfg = load_config()
        return {
            "enabled": cfg.digest.enabled,
            "cron": cfg.digest.schedule,
            "timezone": cfg.digest.timezone,
        }

    @router.post("/schedule")
    async def update_schedule(body: ScheduleUpdate):
        """Update and apply the persistent background digest schedule."""
        cfg = load_config()
        cron = body.cron if body.cron is not None else cfg.digest.schedule

        try:
            _save_digest_schedule(enabled=body.enabled, cron=cron)
            _sync_schedule(body.enabled, cron)
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to apply digest schedule: {exc}",
            )

        return {
            "enabled": body.enabled,
            "cron": cron,
            "timezone": cfg.digest.timezone,
        }

    return router


__all__ = ["create_digest_router", "ScheduleUpdate"]
