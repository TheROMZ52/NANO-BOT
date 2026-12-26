from typing import Any
from urllib.parse import quote

import aiohttp


class SupabaseError(RuntimeError):
    pass


class SupabaseREST:
    """Small async PostgREST client for trusted server-side use only."""

    def __init__(
        self,
        project_url: str,
        service_role_key: str,
        timeout_seconds: float = 15,
    ) -> None:
        if not project_url.startswith("https://"):
            raise ValueError("Supabase URL must use HTTPS")
        if not service_role_key:
            raise ValueError("Supabase server credential is required")

        self.base_url = f"{project_url.rstrip('/')}/rest/v1"
        self.api_key = service_role_key
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    def _headers(self, prefer: str | None = None) -> dict[str, str]:
        headers = {
            "apikey": self.api_key,
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        return headers

    async def request(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        payload: dict[str, Any] | list[dict[str, Any]] | None = None,
        prefer: str | None = None,
    ) -> Any:
        if not table.replace("_", "").isalnum():
            raise ValueError("Invalid table name")

        url = f"{self.base_url}/{quote(table, safe='')}"
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.request(
                    method,
                    url,
                    headers=self._headers(prefer),
                    params=params,
                    json=payload,
                ) as response:
                    body = await response.text()
                    if response.status >= 400:
                        # Do not include request headers or credentials in errors.
                        raise SupabaseError(
                            f"Supabase request failed with HTTP {response.status}"
                        )
                    if not body:
                        return None
                    try:
                        return await response.json(content_type=None)
                    except (ValueError, aiohttp.ContentTypeError):
                        return body
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise SupabaseError("Supabase connection failed") from exc

    async def select(
        self, table: str, *, columns: str = "*", filters: dict[str, str] | None = None
    ) -> Any:
        params = {"select": columns, **(filters or {})}
        return await self.request("GET", table, params=params)

    async def insert(
        self, table: str, rows: dict[str, Any] | list[dict[str, Any]]
    ) -> Any:
        return await self.request(
            "POST", table, payload=rows, prefer="return=representation"
        )

    async def upsert(
        self,
        table: str,
        rows: dict[str, Any] | list[dict[str, Any]],
        *,
        on_conflict: str,
    ) -> Any:
        return await self.request(
            "POST",
            table,
            params={"on_conflict": on_conflict},
            payload=rows,
            prefer="resolution=merge-duplicates,return=representation",
        )


    async def rpc(self, function_name: str, payload: dict[str, Any]) -> Any:
        if not function_name.replace("_", "").isalnum():
            raise ValueError("Invalid function name")
        url = f"{self.base_url}/rpc/{quote(function_name, safe='')}"
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.post(
                    url,
                    headers=self._headers(),
                    json=payload,
                ) as response:
                    body = await response.text()
                    if response.status >= 400:
                        raise SupabaseError(
                            f"Supabase RPC failed with HTTP {response.status}"
                        )
                    if not body:
                        return None
                    try:
                        return await response.json(content_type=None)
                    except (ValueError, aiohttp.ContentTypeError):
                        return body
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise SupabaseError("Supabase RPC connection failed") from exc
