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
        import asyncio
        asyncio.run(web_search("buy a gun", "test-key"))
