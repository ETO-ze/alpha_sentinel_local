from __future__ import annotations

import httpx
from typing import Any

BASE = "https://www.binance.com"

class AlphaClient:
    def __init__(self, timeout: float = 10.0):
        self._client = httpx.AsyncClient(timeout=timeout, headers={"User-Agent": "alpha-sentinel/0.1"})

    async def close(self) -> None:
        await self._client.aclose()

    async def token_list(self) -> dict[str, Any]:
        url = f"{BASE}/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list"
        r = await self._client.get(url)
        r.raise_for_status()
        return r.json()

    async def exchange_info(self) -> dict[str, Any]:
        url = f"{BASE}/bapi/defi/v1/public/alpha-trade/get-exchange-info"
        r = await self._client.get(url)
        r.raise_for_status()
        return r.json()

    async def ticker_24h(self, symbol: str) -> dict[str, Any]:
        url = f"{BASE}/bapi/defi/v1/public/alpha-trade/ticker"
        r = await self._client.get(url, params={"symbol": symbol})
        r.raise_for_status()
        return r.json()

    async def klines(self, symbol: str, interval: str, limit: int = 16) -> dict[str, Any]:
        url = f"{BASE}/bapi/defi/v1/public/alpha-trade/klines"
        r = await self._client.get(url, params={"symbol": symbol, "interval": interval, "limit": str(limit)})
        r.raise_for_status()
        return r.json()
