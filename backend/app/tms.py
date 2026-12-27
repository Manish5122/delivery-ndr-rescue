
import asyncio
import random
from typing import Any

import httpx


class TMSClient:
    """Bounded, rate-limited TMS client.
    Writes require a stable idempotency key.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: float = 12.0,
        rpm: int = 25
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

        self._lock = asyncio.Lock()
        self._interval = 60.0 / rpm
        self._last = 0.0

        self.client = httpx.AsyncClient(
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"}
        )

    async def close(self):
        await self.client.aclose()

    async def _throttle(self):
        async with self._lock:
            now = asyncio.get_running_loop().time()
            wait = self._interval - (now - self._last)

            if wait > 0:
                await asyncio.sleep(wait)

            self._last = asyncio.get_running_loop().time()

    async def request(
        self,
        method: str,
        path: str,
        *,
        params=None,
        json=None,
        idempotency_key=None
    ):
        headers = {}

        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(5):
            await self._throttle()

            try:
                response = await self.client.request(
                    method,
                    f"{self.base_url}{path}",
                    params=params,
                    json=json,
                    headers=headers
                )

                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")

                    try:
                        delay = float(retry_after)
                    except (TypeError, ValueError):
                        delay = min(2 ** attempt, 20)

                    await asyncio.sleep(min(delay, 30))
                    continue

                if response.status_code >= 500:
                    if attempt == 4:
                        response.raise_for_status()

                    delay = min(
                        0.5 * (2 ** attempt) + random.random() * 0.25,
                        8
                    )
                    await asyncio.sleep(delay)
                    continue

                response.raise_for_status()

                return response.json() if response.content else {}

            except httpx.TransportError:
                if attempt == 4:
                    raise

                delay = min(
                    0.5 * (2 ** attempt) + random.random() * 0.25,
                    8
                )
                await asyncio.sleep(delay)

        raise RuntimeError("TMS request exhausted retries")

    async def get_shipment(self, awb: str):
        return await self.request(
            "GET",
            f"/v1/shipments/{awb}"
        )

    async def list_ndr(
        self,
        page: int = 1,
        page_size: int = 50
    ):
        return await self.request(
            "GET",
            "/v1/ndr",
            params={
                "status": "open",
                "page": page,
                "per_page": page_size
            }
        )

    async def list_all_ndr(self, page_size: int = 100):
        results = []
        page = 1

        while True:
            response = await self.list_ndr(page, page_size)

            results.extend(response.get("data", []))

            next_page = response.get("next_page")

            if not next_page:
                break

            page = next_page

        return results

    async def check_pincode(self, pincode: str):
        return await self.request(
            "GET",
            f"/v1/pincodes/{pincode}"
        )

    async def write(
        self,
        awb: str,
        action: str,
        payload: dict[str, Any],
        key: str
    ):
        paths = {
            "reattempt": f"/v1/shipments/{awb}/reattempt",
            "address_update": f"/v1/shipments/{awb}/address",
            "prepaid": f"/v1/shipments/{awb}/payment-mode",
            "rto": f"/v1/shipments/{awb}/rto",
            "opt_out": f"/v1/shipments/{awb}/opt-out"
        }

        if action not in paths:
            raise ValueError(
                f"Unsupported TMS action: {action}"
            )

        return await self.request(
            "POST",
            paths[action],
            json=payload,
            idempotency_key=key
        )