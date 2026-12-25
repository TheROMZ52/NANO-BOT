from app.platforms.formatting import markdown_to_rubika_text
from app.platforms.rubika import _split_message


def test_markdown_is_converted_to_readable_rubika_text():
    source = "# Title\n\n**Bold** and *italic* with `code`.\n- One\n- Two\n[Docs](https://example.com)"
    result = markdown_to_rubika_text(source)

    assert result.startswith("Title")
    assert "Bold and italic with code." in result
    assert "• One" in result
    assert "• Two" in result
    assert "Docs (https://example.com)" in result
    assert "**" not in result


def test_fenced_code_content_is_preserved_without_markdown_fences():
    source = "Example:\n```python\nprint('hello')\n```"
    result = markdown_to_rubika_text(source)

    assert "print('hello')" in result
    assert "```" not in result


def test_long_messages_are_split_without_losing_content():
    source = ("alpha beta\n" * 500).strip()
    chunks = _split_message(source, 100)

    assert all(len(chunk) <= 100 for chunk in chunks)
    assert "\n".join(chunks).replace("\n", " ") == source.replace("\n", " ")
