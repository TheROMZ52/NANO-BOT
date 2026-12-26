import asyncio
from typing import Any

import aiohttp


def _utf16_length(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def _split_message(text: str, limit: int) -> list[str]:
    if not text:
        return [""]
    chunks: list[str] = []
    start = 0
    while len(text) - start > limit:
        end = start + limit
        boundary = text.rfind("\n", start, end)
        if boundary < start + int(limit * 0.55):
            boundary = text.rfind(" ", start, end)
        if boundary < start + int(limit * 0.55):
            boundary = end
        else:
            boundary += 1
        chunks.append(text[start:boundary])
        start = boundary
    if start < len(text):
        chunks.append(text[start:])
    return chunks


def _metadata_for_chunk(
    metadata: list[dict[str, Any]] | None,
    chunk_prefix: str,
    chunk: str,
) -> list[dict[str, Any]]:
    if not metadata:
        return []
    start_units = _utf16_length(chunk_prefix)
    end_units = start_units + _utf16_length(chunk)
    result: list[dict[str, Any]] = []
    for part in metadata:
        try:
            part_start = int(part["from_index"])
            part_end = part_start + int(part["length"])
        except (KeyError, TypeError, ValueError):
            continue
        overlap_start = max(part_start, start_units)
        overlap_end = min(part_end, end_units)
        if overlap_end <= overlap_start:
            continue
        item = dict(part)
        item["from_index"] = overlap_start - start_units
        item["length"] = overlap_end - overlap_start
        result.append(item)
    return result


class RubikaAPIError(RuntimeError):
    pass


class RubikaClient:
    def __init__(self, token: str, timeout_seconds: float = 15) -> None:
        if not token:
            raise ValueError("Rubika token is required")
        self.base_url = f"https://botapi.rubika.ir/v3/{token}"
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async def call(self, method: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.post(
                    f"{self.base_url}/{method}",
                    json=payload or {},
                    headers={"Content-Type": "application/json"},
                ) as response:
                    data = await response.json(content_type=None)
                    if response.status >= 400:
                        raise RubikaAPIError(
                            f"Rubika API request failed with HTTP {response.status}"
                        )
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise RubikaAPIError("Rubika API connection failed") from exc

        if not isinstance(data, dict) or data.get("status") != "OK":
            status = data.get("status", "UNKNOWN") if isinstance(data, dict) else "UNKNOWN"
            raise RubikaAPIError(f"Rubika API returned status {status}")
        result = data.get("data") or {}
        return result if isinstance(result, dict) else {}

    async def get_file(self, file_id: str) -> dict[str, Any]:
        if not file_id or len(file_id) > 512:
            raise RubikaAPIError("Invalid Rubika file identifier")
        return await self.call("getFile", {"file_id": file_id})

    async def download_file(
        self, download_url: str, max_bytes: int = 8 * 1024 * 1024
    ) -> bytes:
        from ipaddress import ip_address
        from urllib.parse import urlsplit

        parsed = urlsplit(download_url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 443)
        ):
            raise RubikaAPIError("Rubika returned an unsafe file URL")
        host = parsed.hostname.lower().rstrip(".")
        if host != "rubika.ir" and not host.endswith(".rubika.ir"):
            raise RubikaAPIError("Rubika returned an untrusted file host")
        try:
            address = ip_address(host)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            raise RubikaAPIError("Rubika returned a non-public file host")

        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.get(
                    download_url, allow_redirects=False
                ) as response:
                    if response.status != 200:
                        raise RubikaAPIError(
                            f"Rubika file download failed with HTTP {response.status}"
                        )
                    length = response.content_length
                    if length is not None and length > max_bytes:
                        raise RubikaAPIError("Rubika file exceeds the download limit")
                    chunks = []
                    total = 0
                    async for chunk in response.content.iter_chunked(64 * 1024):
                        total += len(chunk)
                        if total > max_bytes:
                            raise RubikaAPIError("Rubika file exceeds the download limit")
                        chunks.append(chunk)
                    return b"".join(chunks)
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise RubikaAPIError("Rubika file download failed") from exc

    async def get_me(self) -> dict[str, Any]:
        return await self.call("getMe")

    async def get_chat(self, chat_id: str) -> dict[str, Any]:
        last_error: RubikaAPIError | None = None
        for attempt in range(2):
            try:
                data = await self.call("getChat", {"chat_id": chat_id})
                nested_chat = data.get("chat")
                if isinstance(nested_chat, dict):
                    return nested_chat
                return data
            except RubikaAPIError as exc:
                last_error = exc
                if attempt == 0:
                    await asyncio.sleep(0.25)
        raise last_error or RubikaAPIError("Rubika getChat failed")

    async def send_message(
        self,
        chat_id: str,
        text: str,
        reply_to_message_id: str | None = None,
        metadata: list[dict[str, Any]] | None = None,
    ) -> str | None:
        chunks = _split_message(text, 3900)
        first_message_id: str | None = None
        offset = 0
        for index, chunk in enumerate(chunks):
            payload: dict[str, Any] = {"chat_id": chat_id, "text": chunk}
            chunk_metadata = _metadata_for_chunk(metadata, text[:offset], chunk)
            if chunk_metadata:
                payload["metadata"] = {"meta_data_parts": chunk_metadata}
            if index == 0 and reply_to_message_id:
                payload["reply_to_message_id"] = reply_to_message_id
            data = await self.call("sendMessage", payload)
            message_id = data.get("message_id")
            if message_id is not None and first_message_id is None:
                first_message_id = str(message_id)
            offset += len(chunk)
        return first_message_id

    async def update_endpoint(self, url: str, endpoint_type: str) -> None:
        await self.call(
            "updateBotEndpoints",
            {"url": url, "type": endpoint_type},
        )
