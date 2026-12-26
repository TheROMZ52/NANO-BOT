import json
from typing import Any

from app.core.config import Settings
from app.tools.basic import calculate, convert_units, local_time
from app.tools.research import ToolError, analyze_python, weather_now, web_search


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the public web for current facts, documentation, recent events, or sources. Use when freshness or sources matter.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "A concise search query."}},
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a named city. Use the user's city only if they stated it or the request clearly identifies it.",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "City and optionally country."}},
                "required": ["city"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_python",
            "description": "Statically inspect Python source code for syntax errors and selected risky or poor patterns. Never executes code.",
            "parameters": {
                "type": "object",
                "properties": {"source": {"type": "string", "description": "Python source code to inspect."}},
                "required": ["source"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Safely calculate a mathematical expression using basic arithmetic operators.",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string"}},
                "required": ["expression"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "convert_units",
            "description": "Convert supported length, mass, or Celsius/Fahrenheit units.",
            "parameters": {
                "type": "object",
                "properties": {
                    "value": {"type": "number"},
                    "source": {"type": "string"},
                    "target": {"type": "string"},
                },
                "required": ["value", "source", "target"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "local_time",
            "description": "Get current date and time in an IANA timezone such as Europe/Berlin or Asia/Tehran.",
            "parameters": {
                "type": "object",
                "properties": {"timezone": {"type": "string"}},
                "required": ["timezone"],
                "additionalProperties": False,
            },
        },
    },
]


async def execute_tool(name: str, arguments: dict[str, Any], settings: Settings) -> str:
    allowed = {
        "web_search": {"query"},
        "get_weather": {"city"},
        "analyze_python": {"source"},
        "calculate": {"expression"},
        "convert_units": {"value", "source", "target"},
        "local_time": {"timezone"},
    }
    if name not in allowed:
        return "این ابزار در دسترس نیست."
    if set(arguments) != allowed[name]:
        return "پارامترهای ابزار معتبر نیستند."

    try:
        if name == "web_search":
            return await web_search(arguments["query"], settings.tavily_api_key or "")
        if name == "get_weather":
            return await weather_now(arguments["city"])
        if name == "analyze_python":
            return analyze_python(arguments["source"])
        if name == "calculate":
            return calculate(arguments["expression"])
        if name == "convert_units":
            value = arguments["value"]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return "مقدار باید عددی باشد."
            return convert_units(float(value), arguments["source"], arguments["target"])
        if name == "local_time":
            return local_time(arguments["timezone"])
    except (ToolError, ValueError, TypeError) as exc:
        return f"ابزار نتونست درخواست رو انجام بده: {exc}"
    except Exception:
        return "اجرای ابزار با خطای داخلی روبه‌رو شد."
    return "ابزار نتیجه‌ای برنگردوند."
