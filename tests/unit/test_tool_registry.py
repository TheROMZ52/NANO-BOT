from types import SimpleNamespace

import asyncio

from app.tools.registry import TOOL_DEFINITIONS, execute_tool


def test_tool_registry_contains_expected_tools():
    names = {
        item["function"]["name"]
        for item in TOOL_DEFINITIONS
    }
    assert names == {
        "web_search",
        "get_weather",
        "analyze_python",
        "calculate",
        "convert_units",
        "local_time",
    }


def test_execute_tool_rejects_unknown_tool():
    settings = SimpleNamespace(tavily_api_key=None)
    result = asyncio.run(execute_tool("run_shell", {}, settings))
    assert "در دسترس نیست" in result


def test_execute_tool_rejects_extra_arguments():
    settings = SimpleNamespace(tavily_api_key=None)
    result = asyncio.run(
        execute_tool("calculate", {"expression": "2+2", "extra": "x"}, settings)
    )
    assert "پارامترهای ابزار معتبر نیستند" in result


def test_execute_tool_calculates_without_eval():
    settings = SimpleNamespace(tavily_api_key=None)
    result = asyncio.run(
        execute_tool("calculate", {"expression": "(2 + 3) * 4"}, settings)
    )
    assert result == "20"
