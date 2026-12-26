import asyncio

from app.providers import openrouter
from app.providers.openrouter import OpenRouterClient, OpenRouterError


class FakeResponse:
    def __init__(self, status, payload, headers=None):
        self.status = status
        self.payload = payload
        self.headers = headers or {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def json(self, content_type=None):
        return self.payload


class FakeSession:
    def __init__(self, responses, calls):
        self.responses = iter(responses)
        self.calls = calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    def post(self, url, headers=None, json=None):
        self.calls.append({"url": url, "json": json})
        return next(self.responses)


def _client():
    return OpenRouterClient(
        "test-key",
        "primary/model",
        base_url="https://openrouter.example/api/v1",
        timeout_seconds=2,
        max_output_tokens=256,
    )


def test_openrouter_returns_text_from_primary_model(monkeypatch):
    calls = []
    response = FakeResponse(
        200,
        {
            "model": "primary/model",
            "choices": [{"message": {"content": "  سلام!  "}, "finish_reason": "stop"}],
        },
    )
    monkeypatch.setattr(
        openrouter.aiohttp,
        "ClientSession",
        lambda timeout=None: FakeSession([response], calls),
    )

    result = asyncio.run(_client().complete([{"role": "user", "content": "سلام"}]))

    assert result == "سلام!"
    assert len(calls) == 1
    assert calls[0]["json"]["models"] == ["primary/model"]
    assert calls[0]["json"]["max_tokens"] == 256


def test_openrouter_uses_next_model_when_primary_returns_empty_content(monkeypatch):
    calls = []
    responses = [
        FakeResponse(200, {"model": "primary/model", "choices": [{"message": {"content": ""}}]}),
        FakeResponse(
            200,
            {
                "model": "google/gemma-4-26b-a4b-it:free",
                "choices": [{"message": {"content": "پاسخ پشتیبان"}}],
            },
        ),
    ]

    monkeypatch.setattr(
        openrouter.aiohttp,
        "ClientSession",
        lambda timeout=None: FakeSession(responses, calls),
    )

    result = asyncio.run(_client().complete([{"role": "user", "content": "سؤال"}]))

    assert result == "پاسخ پشتیبان"
    assert [call["json"]["models"] for call in calls] == [
        ["primary/model"],
        ["nvidia/nemotron-3.5-super-vl:free"],
    ]


def test_openrouter_falls_back_after_http_error(monkeypatch):
    calls = []
    responses = [
        FakeResponse(503, {"error": {"message": "provider unavailable"}}),
        FakeResponse(
            200,
            {
                "model": "fallback",
                "choices": [{"message": {"content": "درست شد"}}],
            },
        ),
    ]

    monkeypatch.setattr(
        openrouter.aiohttp,
        "ClientSession",
        lambda timeout=None: FakeSession(responses, calls),
    )

    result = asyncio.run(_client().complete([{"role": "user", "content": "سؤال"}]))

    assert result == "درست شد"
    assert len(calls) == 2
    assert calls[1]["json"]["models"] == ["nvidia/nemotron-3.5-super-vl:free"]


def test_openrouter_raises_when_all_models_fail(monkeypatch):
    calls = []
    responses = [
        FakeResponse(503, {"error": {}}),
        FakeResponse(503, {"error": {}}),
        FakeResponse(503, {"error": {}}),
        FakeResponse(503, {"error": {}}),
    ]

    monkeypatch.setattr(
        openrouter.aiohttp,
        "ClientSession",
        lambda timeout=None: FakeSession(responses, calls),
    )

    try:
        asyncio.run(_client().complete([{"role": "user", "content": "سؤال"}]))
    except OpenRouterError as exc:
        assert "All configured models failed" in str(exc)
    else:
        raise AssertionError("Expected OpenRouterError")

    assert len(calls) == 3



def test_openrouter_sends_media_to_vision_model_without_generic_free_router(monkeypatch):
    calls = []
    response = FakeResponse(
        200,
        {
            "model": "google/gemma-4-26b-a4b-it:free",
            "choices": [{"message": {"content": "این یک تصویر آزمایشی است."}}],
        },
    )
    monkeypatch.setattr(
        openrouter.aiohttp,
        "ClientSession",
        lambda timeout=None: FakeSession([response], calls),
    )
    media = [{
        "type": "image_url",
        "image_url": {"url": "data:image/jpeg;base64,ZmFrZQ=="},
    }]

    result = asyncio.run(
        _client().complete(
            [{"role": "user", "content": "این عکس چیست؟"}],
            media_parts=media,
        )
    )

    assert result == "این یک تصویر آزمایشی است."
    assert calls[0]["json"]["models"] == ["primary/model"]
    content = calls[0]["json"]["messages"][-1]["content"]
    assert content[0] == {"type": "text", "text": "این عکس چیست؟"}
    assert content[1] == media[0]
    assert all(
        "openrouter/free" not in call["json"]["models"]
        for call in calls
    )


def test_openrouter_executes_tool_call_and_returns_final_answer(monkeypatch):
    calls = []
    responses = [
        FakeResponse(
            200,
            {
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": "call_weather_1",
                            "type": "function",
                            "function": {
                                "name": "get_weather",
                                "arguments": "{\\"city\\": \\"Hamburg\\"}",
                            },
                        }],
                    },
                    "finish_reason": "tool_calls",
                }],
            },
        ),
        FakeResponse(
            200,
            {"choices": [{"message": {"role": "assistant", "content": "هوای هامبورگ ابریه."}}]},
        ),
    ]

    monkeypatch.setattr(
        openrouter.aiohttp,
        "ClientSession",
        lambda timeout=None: FakeSession(responses, calls),
    )

    async def executor(name, arguments):
        assert name == "get_weather"
        assert arguments == {"city": "Hamburg"}
        return "Cloudy, 8°C"

    tools = [{
        "type": "function",
        "function": {
            "name": "get_weather",
            "parameters": {"type": "object", "properties": {"city": {"type": "string"}}},
        },
    }]
    result = asyncio.run(
        _client().complete_with_tools(
            [{"role": "user", "content": "هوا در هامبورگ چطوره؟"}],
            tools,
            executor,
        )
    )

    assert result == "هوای هامبورگ ابریه."
    assert calls[0]["json"]["tool_choice"] == "auto"
    assert calls[0]["json"]["tools"] == tools
    sent_messages = calls[1]["json"]["messages"]
    assert sent_messages[-2]["tool_calls"][0]["id"] == "call_weather_1"
    assert sent_messages[-1] == {
        "role": "tool",
        "tool_call_id": "call_weather_1",
        "content": "Cloudy, 8°C",
    }


def test_openrouter_returns_tool_argument_error_to_model(monkeypatch):
    calls = []
    responses = [
        FakeResponse(
            200,
            {
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "tool_calls": [{
                            "id": "call_bad",
                            "type": "function",
                            "function": {"name": "calculate", "arguments": "not-json"},
                        }],
                    },
                }],
            },
        ),
        FakeResponse(200, {"choices": [{"message": {"content": "ورودی ابزار معتبر نبود."}}]}),
    ]
    monkeypatch.setattr(
        openrouter.aiohttp,
        "ClientSession",
        lambda timeout=None: FakeSession(responses, calls),
    )

    async def executor(name, arguments):
        raise AssertionError("Invalid JSON must not reach executor")

    result = asyncio.run(
        _client().complete_with_tools(
            [{"role": "user", "content": "حساب کن"}],
            [{"type": "function", "function": {"name": "calculate"}}],
            executor,
        )
    )
    assert result == "ورودی ابزار معتبر نبود."
    assert calls[1]["json"]["messages"][-1]["content"] == "ورودی ابزار JSON معتبر نیست."
