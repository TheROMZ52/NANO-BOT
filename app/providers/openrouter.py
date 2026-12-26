import asyncio
import json
import logging
from typing import Any, Awaitable, Callable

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

    async def complete(
        self, messages: list[dict[str, Any]], media_parts: list[dict[str, Any]] | None = None
    ) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "Nano AI",
        }
        if media_parts:
            # Every candidate below explicitly supports image input. Do not send
            # image payloads to the generic free router.
            fallback_candidates = [
                self.model,
                "google/gemma-4-26b-a4b-it:free",
                "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
                "nvidia/nemotron-3.5-super-vl:free",
            ]
        else:
            fallback_candidates = [
                self.model,
                "nvidia/nemotron-3.5-super-vl:free",
                "openrouter/free",
            ]
        fallback_models = list(dict.fromkeys(fallback_candidates))

        request_messages: list[dict[str, Any]] = [
            dict(message) for message in messages
        ]
        if media_parts:
            user_index = next(
                (index for index in range(len(request_messages) - 1, -1, -1)
                 if request_messages[index].get("role") == "user"),
                None,
            )
            if user_index is None:
                raise OpenRouterError("Media request has no user message")
            existing_content = request_messages[user_index].get("content", "")
            content_parts: list[dict[str, Any]] = []
            if isinstance(existing_content, str) and existing_content:
                content_parts.append({"type": "text", "text": existing_content})
            elif isinstance(existing_content, list):
                content_parts.extend(existing_content)
            content_parts.extend(media_parts)
            request_messages[user_index]["content"] = content_parts

        def safe_value(value: Any, limit: int = 120) -> str:
            if not isinstance(value, (str, int, float, bool)):
                return ""
            return "".join(
                char if char.isprintable() else " " for char in str(value)
            )[:limit]

        async def extract_content(data: Any) -> str:
            try:
                content = data["choices"][0]["message"]["content"]
            except (KeyError, IndexError, TypeError):
                return ""
            if isinstance(content, list):
                content = "".join(
                    part.get("text", "")
                    for part in content
                    if isinstance(part, dict)
                )
            return content.strip() if isinstance(content, str) else ""

        last_error = "No model returned usable text"
        quota_exhausted = False
        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                for model in fallback_models:
                    payload: dict[str, Any] = {
                        "models": [model],
                        "messages": request_messages,
                        "max_tokens": self.max_output_tokens,
                        "temperature": 0.7,
                    }
                    model_succeeded = False
                    for attempt in range(3):
                        try:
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

                                    details: list[str] = []
                                    code = safe_value(error_data.get("code"), 32)
                                    if code:
                                        details.append(f"code={code}")
                                    for field in ("error_type", "provider_code", "limit_source"):
                                        value = safe_value(metadata.get(field), 80)
                                        if value:
                                            details.append(f"{field}={value}")

                                    if status == 429:
                                        limit_source = safe_value(metadata.get("limit_source"), 100)
                                        remaining = response.headers.get("X-RateLimit-Remaining", "")
                                        if (
                                            limit_source == "openrouter_free_tier_daily"
                                            or remaining.strip() == "0"
                                        ):
                                            quota_exhausted = True
                                            last_error = "HTTP 429; shared daily quota exhausted"
                                            logger.warning(
                                                "OpenRouter shared daily quota exhausted; stopping model fallback"
                                            )
                                            break
                                        for name in (
                                            "Retry-After",
                                            "X-RateLimit-Remaining",
                                            "X-RateLimit-Reset",
                                            "X-Should-Retry",
                                        ):
                                            value = response.headers.get(name)
                                            if value is not None:
                                                details.append(f"{name}={safe_value(value, 80)}")
                                        retry_after = response.headers.get("Retry-After")
                                        try:
                                            delay = float(retry_after) if retry_after else 0
                                        except (TypeError, ValueError):
                                            delay = 0
                                        should_retry = response.headers.get(
                                            "X-Should-Retry", ""
                                        ).lower()
                                        if (
                                            attempt < 2
                                            and should_retry != "false"
                                            and 0 < delay <= 4
                                        ):
                                            await asyncio.sleep(delay)
                                            continue

                                    detail = "; ".join(details) or "No structured provider detail returned"
                                    last_error = (
                                        f"HTTP {status} for {model}; detail={detail}"
                                    )
                                    logger.warning(
                                        "OpenRouter model failed; requested_model=%s; status=%s; detail=%s",
                                        model[:120],
                                        status,
                                        detail[:500],
                                    )
                                    break

                                data = await response.json(content_type=None)
                                served_model = (
                                    data.get("model") if isinstance(data, dict) else None
                                )
                                safe_model = safe_value(served_model, 120)
                                content = await extract_content(data)
                                choices = data.get("choices", []) if isinstance(data, dict) else []
                                finish_reason = ""
                                if isinstance(choices, list) and choices and isinstance(choices[0], dict):
                                    finish_reason = safe_value(choices[0].get("finish_reason"), 40)
                                if content:
                                    logger.info(
                                        "OpenRouter request succeeded; requested_model=%s; served_model=%s; finish_reason=%s",
                                        model[:120],
                                        safe_model or "unknown",
                                        finish_reason or "unknown",
                                    )
                                    return content
                                last_error = (
                                    f"Empty text response from {safe_model or model}; "
                                    f"finish_reason={finish_reason or 'unknown'}"
                                )
                                logger.warning(
                                    "OpenRouter returned no text; requested_model=%s; served_model=%s; finish_reason=%s; trying_next_fallback=true",
                                    model[:120],
                                    safe_model or "unknown",
                                    finish_reason or "unknown",
                                )
                                model_succeeded = True
                                break
                        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
                            last_error = f"Connection failure for {model}"
                            logger.warning(
                                "OpenRouter connection failed; requested_model=%s; error_type=%s",
                                model[:120],
                                type(exc).__name__,
                            )
                            break
                    if quota_exhausted:
                        break
                    if model_succeeded:
                        continue
                    if last_error.startswith("Connection failure"):
                        continue
                    if last_error.startswith("HTTP "):
                        continue
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise OpenRouterError("OpenRouter connection failed") from exc

        raise OpenRouterError(f"All configured models failed; {last_error}")


    async def complete_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_executor: Callable[[str, dict[str, Any]], Awaitable[str]],
        max_tool_rounds: int = 4,
        max_tool_calls: int = 6,
    ) -> str:
        if not tools:
            return await self.complete(messages)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "Nano AI",
        }
        candidates = list(dict.fromkeys([self.model, "openrouter/free"]))
        last_error = "No tool-capable model returned usable text"

        try:
            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                for model in candidates:
                    request_messages = [dict(item) for item in messages]
                    total_calls = 0
                    try:
                        for round_index in range(max_tool_rounds + 1):
                            payload = {
                                "models": [model],
                                "messages": request_messages,
                                "tools": tools,
                                "tool_choice": "auto",
                                "max_tokens": self.max_output_tokens,
                                "temperature": 0.4,
                            }
                            async with session.post(
                                f"{self.base_url}/chat/completions",
                                headers=headers,
                                json=payload,
                            ) as response:
                                if response.status >= 400:
                                    status = response.status
                                    last_error = f"HTTP {status} for tool model {model}"
                                    logger.warning(
                                        "OpenRouter tool model failed; requested_model=%s; status=%s",
                                        model[:120],
                                        status,
                                    )
                                    break
                                data = await response.json(content_type=None)

                            try:
                                choice = data["choices"][0]
                                assistant_message = choice["message"]
                            except (KeyError, IndexError, TypeError):
                                last_error = f"Invalid tool response from {model}"
                                break

                            tool_calls = assistant_message.get("tool_calls")
                            if not isinstance(tool_calls, list) or not tool_calls:
                                content = assistant_message.get("content")
                                if isinstance(content, list):
                                    content = "".join(
                                        part.get("text", "")
                                        for part in content
                                        if isinstance(part, dict)
                                    )
                                if isinstance(content, str) and content.strip():
                                    logger.info(
                                        "OpenRouter tool conversation completed; requested_model=%s; tool_calls=%s",
                                        model[:120],
                                        total_calls,
                                    )
                                    return content.strip()
                                last_error = f"Empty final response from {model}"
                                break

                            if round_index >= max_tool_rounds:
                                last_error = "Tool round limit reached"
                                break

                            request_messages.append({
                                "role": "assistant",
                                "content": assistant_message.get("content"),
                                "tool_calls": tool_calls,
                            })

                            for call in tool_calls:
                                total_calls += 1
                                call_id = str(call.get("id") or "")
                                function = call.get("function")
                                if not call_id or not isinstance(function, dict):
                                    continue
                                name = function.get("name")
                                raw_arguments = function.get("arguments", "{}")
                                result = ""
                                if total_calls >= max_tool_calls:
                                    result = "محدودیت تعداد اجرای ابزار در این پاسخ پر شده."
                                elif not isinstance(name, str) or not isinstance(raw_arguments, str):
                                    result = "درخواست ابزار ساختار معتبری نداره."
                                else:
                                    try:
                                        arguments = json.loads(raw_arguments)
                                    except (json.JSONDecodeError, TypeError):
                                        arguments = None
                                    if not isinstance(arguments, dict):
                                        result = "ورودی ابزار JSON معتبر نیست."
                                    else:
                                        try:
                                            result = await tool_executor(name, arguments)
                                        except Exception:
                                            logger.exception(
                                                "Nano tool execution failed; tool_name=%s",
                                                name[:80],
                                            )
                                            result = "اجرای ابزار با خطای داخلی روبه‌رو شد."
                                
                                request_messages.append({
                                    "role": "tool",
                                    "tool_call_id": call_id,
                                    "content": str(result)[:4000],
                                })
                        else:
                            last_error = f"Tool loop ended without a final response from {model}"
                    except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
                        last_error = f"Connection failure for tool model {model}"
                        logger.warning(
                            "OpenRouter tool connection failed; requested_model=%s; error_type=%s",
                            model[:120],
                            type(exc).__name__,
                        )
                        continue
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise OpenRouterError("OpenRouter tool request failed") from exc

        raise OpenRouterError(f"All tool-capable models failed; {last_error}")
