from __future__ import annotations

import asyncio
from contextlib import suppress
import logging

import uvicorn

from app.control import router as control_router, bind_engine
from app.settings import Settings
from app.engine import AlphaSentinelEngine
from app.api import create_app

log = logging.getLogger("alpha_sentinel.main")

settings = Settings()

engine = AlphaSentinelEngine(
    settings=settings,
    config_path=settings.config_path,
    db_path=settings.db_path,
)
bind_engine(engine)

app = create_app(engine)
app.include_router(control_router, tags=["control"])


def _ensure_engine_task() -> None:
    """
    Ensure the engine background task is running.
    Uvicorn typically imports `app` and relies on FastAPI startup/shutdown hooks.
    """
    task = getattr(app.state, "engine_task", None)
    if task is not None and not task.done():
        return

    task = asyncio.create_task(engine.run(), name="engine.run")
    app.state.engine_task = task

    def _done_cb(t: asyncio.Task) -> None:
        if t.cancelled():
            return
        exc = t.exception()
        if exc:
            log.exception("engine.run task exited with error", exc_info=exc)

    task.add_done_callback(_done_cb)


@app.on_event("startup")
async def _startup() -> None:
    _ensure_engine_task()


@app.on_event("shutdown")
async def _shutdown() -> None:
    # Stop engine loops first (sets stop event and closes clients)
    with suppress(Exception):
        await engine.stop()

    # Then cancel the runner task if present
    task = getattr(app.state, "engine_task", None)
    if task is not None:
        task.cancel()
        with suppress(asyncio.CancelledError, Exception):
            await asyncio.wait_for(task, timeout=8)


def main() -> None:
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, log_level="info")


if __name__ == "__main__":
    main()
