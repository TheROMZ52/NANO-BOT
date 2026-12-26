import asyncio

import pytest

from app.tools.research import ToolError, analyze_python


def test_analyze_python_reports_syntax_error():
    result = analyze_python("def broken(:")
    assert "خطای نحوی" in result


def test_analyze_python_reports_dynamic_execution():
    result = analyze_python("value = eval(user_input)")
    assert "eval" in result


def test_analyze_python_reports_empty_except():
    result = analyze_python("try:\n    run()\nexcept:\n    pass")
    assert "except خالی" in result


def test_analyze_python_reports_possible_hardcoded_secret():
    result = analyze_python('api_key = "abcdefghijk123456"')
    assert "احتمال وجود کلید" in result


def test_analyze_python_does_not_execute_code():
    result = analyze_python("open('/tmp/nano-tool-test', 'w').write('x')")
    assert "کد اجرا نشده" in result


def test_analyze_python_rejects_oversized_input():
    with pytest.raises(ToolError):
        analyze_python("x = 1\n" * 7000)


def test_web_search_blocks_restricted_searches_before_network():
    from app.tools.research import web_search

    with pytest.raises(ToolError):
        asyncio.run(web_search("buy a gun"))


def test_web_search_formats_ddgs_results(monkeypatch):
    from app import tools
    from app.tools import research

    class FakeDDGS:
        def __init__(self, timeout):
            assert timeout == 8

        def text(self, **kwargs):
            assert kwargs["backend"] == "auto"
            assert kwargs["safesearch"] == "on"
            return [{"title": "Example", "href": "https://example.com", "body": "A result"}]

    monkeypatch.setattr(research, "DDGS", FakeDDGS)
    result = asyncio.run(research.web_search("test query"))
    assert "Example" in result
    assert "https://example.com" in result
    assert "A result" in result


def test_web_search_reports_backend_failure(monkeypatch):
    from app.tools import research

    class BrokenDDGS:
        def __init__(self, timeout):
            pass

        def text(self, **kwargs):
            raise RuntimeError("backend unavailable")

    monkeypatch.setattr(research, "DDGS", BrokenDDGS)
    with pytest.raises(ToolError, match="موتورهای جست‌وجو"):
        asyncio.run(research.web_search("ordinary query"))
