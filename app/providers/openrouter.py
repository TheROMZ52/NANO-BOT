import asyncio
from typing import Any

import aiohttp


class OpenRouterError(RuntimeError):
    pass


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://openrouter.ai/api/v1",
        timeout_seconds: float = 45,
        max_output_tokens: int = 800,
    ) -> None:
        if not api_key or not model:
            raise ValueError("OpenRouter configuration is incomplete")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self.max_output_tokens = max(64, min(max_output_tokens, 4096))

    async def verify_key(self) -> bool:
        timeout = aiohttp.ClientTimeout(total=min(self.timeout.total or 10, 10))
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    f"{self.base_url}/models?limit=1",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                ) as response:
                    if response.status == 401 or response.status == 403:
                        raise OpenRouterError("OpenRouter rejected the API key")
                    if response.status >= 400:
                        raise OpenRouterError(
                            f"OpenRouter verification failed with HTTP {response.status}"
                        )
                    return True
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise OpenRouterError("OpenRouter verification request failed") from exc

    async def complete(self, messages: list[dict[str, str]]) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "Nano AI",
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_output_tokens,
            "temperature": 0.7,
        }
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                for attempt in range(3):
                    async with session.post(
                        f"{self.base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    ) as response:
                        if response.status == 429:
                            raw_body = await response.text()
                            detail = "No provider detail returned"
                            try:
                                error_data = await response.json(content_type=None)
                                error = error_data.get("error", {})
                                if isinstance(error, dict):
                                    message = error.get("message")
                                    code = error.get("code")
                                    parts = []
                                    if isinstance(code, (str, int)):
                                        parts.append(f"code={code}")
                                    if isinstance(message, str):
                                        parts.append(message[:300])
                                    if parts:
                                        detail = "; ".join(parts)
                            except (ValueError, TypeError):
                                if raw_body:
                                    detail = raw_body[:300]
                            retry_after = response.headers.get("Retry-After")
                            try:
                                delay = float(retry_after) if retry_after else 0
                            except ValueError:
                                delay = 0
                            if attempt < 2 and 0 < delay <= 4:
                                await asyncio.sleep(delay)
                                continue
                            raise OpenRouterError(
                                f"OpenRouter HTTP 429; model={self.model}; detail={detail}"
                            )
                        if response.status >= 400:
                            raw_body = await response.text()
                            raise OpenRouterError(
                                f"OpenRouter request failed with HTTP {response.status}; "
                                f"detail={raw_body[:300]}"
                            )
                        data = await response.json(content_type=None)
                        break
        except OpenRouterError:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise OpenRouterError("OpenRouter connection failed") from exc

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise OpenRouterError("OpenRouter returned an unexpected response") from exc

        if isinstance(content, list):
            content = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        if not isinstance(content, str) or not content.strip():
            raise OpenRouterError("OpenRouter returned an empty response")
        return content.strip()
