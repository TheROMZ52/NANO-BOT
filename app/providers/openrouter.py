import asyncio
import logging
from typing import Any

import aiohttp


logger = logging.getLogger("nano-ai.openrouter")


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
            "models": (
                [self.model]
                if self.model == "openrouter/free"
                else [self.model, "openrouter/free"]
            ),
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
                        if response.status >= 400:
                            status = response.status
                            error_data: dict[str, Any] = {}
                            try:
                                parsed = await response.json(content_type=None)
                                if isinstance(parsed, dict):
                                    candidate = parsed.get("error", {})
                                    if isinstance(candidate, dict):
                                        error_data = candidate
                            except (ValueError, TypeError):
                                pass

                            metadata = error_data.get("metadata")
                            if not isinstance(metadata, dict):
                                metadata = {}

                            def safe_value(value: Any, limit: int = 120) -> str:
                                if not isinstance(value, (str, int, float, bool)):
                                    return ""
                                return "".join(char if char.isprintable() else " " for char in str(value))[:limit]

                            details: list[str] = []
                            for field in ("code",):
                                value = safe_value(error_data.get(field), 32)
                                if value:
                                    details.append(f"{field}={value}")
                            for field in ("error_type", "provider_code", "limit_source"):
                                value = safe_value(metadata.get(field), 80)
                                if value:
                                    details.append(f"{field}={value}")

                            header_names = (
                                "Retry-After",
                                "X-RateLimit-Limit",
                                "X-RateLimit-Remaining",
                                "X-RateLimit-Reset",
                                "X-Should-Retry",
                                "X-Ratelimit-Limit-Tokens",
                                "X-Ratelimit-Remaining-Tokens",
                                "X-Ratelimit-Reset-Tokens",
                                "X-Ratelimit-Limit-Requests",
                                "X-Ratelimit-Remaining-Requests",
                                "X-Ratelimit-Reset-Requests",
                            )
                            response_headers = []
                            for name in header_names:
                                value = response.headers.get(name)
                                if value is not None:
                                    response_headers.append(f"{name}={safe_value(value, 80)}")

                            if status == 429:
                                message = safe_value(error_data.get("message"), 140)
                                if message:
                                    details.append(f"message={message}")
                                if response_headers:
                                    details.append("headers[" + ", ".join(response_headers) + "]")

                                retry_after = response.headers.get("Retry-After")
                                try:
                                    delay = float(retry_after) if retry_after else 0
                                except (TypeError, ValueError):
                                    delay = 0
                                should_retry = response.headers.get("X-Should-Retry", "").lower()
                                if (
                                    attempt < 2
                                    and should_retry != "false"
                                    and 0 < delay <= 4
                                ):
                                    await asyncio.sleep(delay)
                                    continue

                                detail = "; ".join(details) if details else "No structured provider detail returned"
                                raise OpenRouterError(
                                    f"OpenRouter HTTP 429; model={self.model}; detail={detail}"
                                )

                            detail = "; ".join(details) if details else "No structured error detail returned"
                            raise OpenRouterError(
                                f"OpenRouter request failed with HTTP {status}; detail={detail}"
                            )
                        data = await response.json(content_type=None)
                        served_model = data.get("model") if isinstance(data, dict) else None
                        if isinstance(served_model, str):
                            safe_model = "".join(
                                char if char.isprintable() else " "
                                for char in served_model
                            )[:120]
                            logger.warning(
                                "OpenRouter request succeeded; requested_model=%s; served_model=%s",
                                self.model[:120],
                                safe_model,
                            )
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
