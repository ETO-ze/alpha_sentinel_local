from __future__ import annotations

import asyncio
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class PushToggle(BaseModel):
    enabled: bool


class MuteReq(BaseModel):
    seconds: int


class TranslateToggle(BaseModel):
    # None = follow env var TRANSLATE_ENABLED
    enabled: bool | None = None
    rpc_url: str | None = None


class AnnounceTestReq(BaseModel):
    catalog: str = "Test"
    title_en: str
    body_en: str
    publish_ms: int | None = None
    push: bool = True
    bypass_dedupe: bool = True


# ----- P3: sources control models -----
class OnchainConfig(BaseModel):
    enabled: bool | None = None
    rpc_url: str | None = None
    # runtime overrides (optional)
    min_usd: float | None = None
    poll_sec: int | None = None
    block_lag: int | None = None
    scan_blocks: int | None = None
    watchlist_top_n: int | None = None
    rpc_concurrency: int | None = None
    getlogs_chunk: int | None = None
    getlogs_mode: str | None = None
    push_enabled: bool | None = None
    seed_contracts: list[str] | None = None
    emit_without_price_seeds: bool | None = None


class OnchainThresholdReq(BaseModel):
    min_usd: float


class OnchainBackfillReq(BaseModel):
    blocks: int = 5000


class OnchainGetLogsTestReq(BaseModel):
    contract: str
    from_block: int | None = None
    to_block: int | None = None
    blocks: int | None = 200
    topic0_only: bool | None = True

_ENGINE = None


def bind_engine(engine) -> None:
    global _ENGINE
    _ENGINE = engine


def _need_engine() -> Any:
    if _ENGINE is None:
        return None
    return _ENGINE


@router.get("/control/status")
def status():
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    return {"ok": True, "push": eng.get_push_status()}


@router.post("/control/push")
def push(v: PushToggle):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    eng.set_push_enabled(v.enabled)
    return {"ok": True, "push": eng.get_push_status()}


@router.post("/control/mute")
def mute(v: MuteReq):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    eng.mute_push(v.seconds)
    return {"ok": True, "push": eng.get_push_status()}


@router.post("/control/unmute")
def unmute():
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    eng.unmute_push()
    return {"ok": True, "push": eng.get_push_status()}


@router.get("/control/translate/status")
async def translate_status(ensure_ready: bool = False):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}

    # engine side (supports runtime override)
    eng_st = {}
    try:
        eng_st = eng.get_translate_status()
    except Exception:
        eng_st = {"enabled": False, "runtime_override": None}

    # translator side
    try:
        from .translator import get_translator

        t = get_translator()
        if ensure_ready and bool(eng_st.get("enabled")):
            ok = await asyncio.to_thread(t.ensure_ready)
            st = t.status()
            payload = asdict(st)
            payload["ready"] = bool(ok and st.ready)
        else:
            payload = asdict(t.status())

        payload["effective_enabled"] = bool(eng_st.get("enabled"))
        payload["runtime_override"] = eng_st.get("runtime_override")
        return {"ok": True, "translate": payload}
    except Exception as e:
        return {
            "ok": True,
            "translate": {
                "effective_enabled": bool(eng_st.get("enabled")),
                "runtime_override": eng_st.get("runtime_override"),
                "ready": False,
                "last_error": str(e),
            },
        }


@router.post("/control/translate")
def translate_toggle(v: TranslateToggle):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        eng.set_translate_enabled(v.enabled)
    except Exception:
        pass
    return {"ok": True, "translate": getattr(eng, "get_translate_status", lambda: {"enabled": False, "runtime_override": None})()}


@router.post("/control/announce_test")
async def announce_test(v: AnnounceTestReq):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}

    if not hasattr(eng, "emit_test_announcement"):
        return {"ok": False, "error": "engine_missing_emit_test_announcement"}

    res = await eng.emit_test_announcement(
        title_en=v.title_en,
        body_en=v.body_en,
        catalog=v.catalog,
        publish_ms=v.publish_ms,
        push=bool(v.push),
        bypass_dedupe=bool(v.bypass_dedupe),
    )
    return {"ok": True, "alert": res}


# =========================
# P3.0 TokenList endpoints
# =========================

@router.get("/control/sources/status")
def sources_status():
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return eng.get_sources_status()
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.get("/control/sources/tokenlist")
async def tokenlist_status():
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return await eng.get_tokenlist_status()
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.post("/control/sources/tokenlist/refresh")
async def tokenlist_refresh():
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return await eng.refresh_tokenlist(trigger="manual")
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.get("/state.meta")
def state_meta():
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return eng.read_state_meta()
    except Exception as e:
        return {"ok": False, "error": str(e)}


# =========================
# P3.2 Onchain endpoints (BSC)
# =========================

@router.post("/control/sources/onchain/selftest")
async def onchain_selftest():
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return await eng.onchain_selftest()
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.post("/control/sources/onchain")
def onchain_config(v: OnchainConfig):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return eng.set_onchain_config(
            enabled=v.enabled,
            rpc_url=v.rpc_url,
            min_usd=v.min_usd,
            poll_sec=v.poll_sec,
            block_lag=v.block_lag,
            scan_blocks=v.scan_blocks,
            watchlist_top_n=v.watchlist_top_n,
            rpc_concurrency=v.rpc_concurrency,
            getlogs_chunk=v.getlogs_chunk,
            getlogs_mode=v.getlogs_mode,
            push_enabled=v.push_enabled,
            seed_contracts=v.seed_contracts,
            emit_without_price_seeds=v.emit_without_price_seeds,
        )
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.post("/control/sources/onchain/threshold")
def onchain_threshold(v: OnchainThresholdReq):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return eng.set_onchain_threshold(float(v.min_usd))
    except Exception as e:
        return {"ok": False, "error": str(e)}



@router.post("/control/sources/onchain/backfill")
def onchain_backfill(v: OnchainBackfillReq):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return eng.request_onchain_backfill(int(v.blocks))
    except Exception as e:
        return {"ok": False, "error": str(e)}

@router.get("/control/sources/onchain/watchlist")
async def onchain_watchlist(limit: int = 50):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    try:
        return await eng.get_onchain_watchlist(limit=limit)
    except Exception as e:
        return {"ok": False, "error": str(e)}

@router.post("/control/sources/onchain/getlogs_test")
async def onchain_getlogs_test(req: OnchainGetLogsTestReq):
    eng = _need_engine()
    if eng is None:
        return {"ok": False, "error": "engine_not_bound"}
    return await eng.onchain_getlogs_test(
        contract=req.contract,
        from_block=req.from_block,
        to_block=req.to_block,
        blocks=req.blocks,
        topic0_only=req.topic0_only,
    )
