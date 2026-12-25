from typing import Any

import aiohttp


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

    async def get_me(self) -> dict[str, Any]:
        return await self.call("getMe")

    async def get_chat(self, chat_id: str) -> dict[str, Any]:
        data = await self.call("getChat", {"chat_id": chat_id})
        nested_chat = data.get("chat")
        if isinstance(nested_chat, dict):
            return nested_chat
        return data

    async def send_message(
        self, chat_id: str, text: str, reply_to_message_id: str | None = None
    ) -> str | None:
        payload: dict[str, Any] = {"chat_id": chat_id, "text": text[:4000]}
        if reply_to_message_id:
            payload["reply_to_message_id"] = reply_to_message_id
        data = await self.call("sendMessage", payload)
        message_id = data.get("message_id")
        return str(message_id) if message_id is not None else None

    async def update_endpoint(self, url: str, endpoint_type: str) -> None:
        await self.call(
            "updateBotEndpoints",
            {"url": url, "type": endpoint_type},
        )
