from app.platforms.formatting import markdown_to_rubika_message, markdown_to_rubika_text
from app.platforms.rubika import _metadata_for_chunk, _split_message
from app.storage.memory_policy import extract_remember_request, is_group_safe_memory


def test_markdown_is_converted_to_rubika_metadata():
    source = "# Title\n\n**Bold** and __italic__ with `code`.\n- One\n- Two\n[Docs](https://example.com)"
    text, metadata = markdown_to_rubika_message(source)

    assert text.startswith("Title")
    assert "Bold and italic with code." in text
    assert "• One" in text
    assert "• Two" in text
    assert "Docs" in text
    assert "**" not in text
    assert {part["type"] for part in metadata} >= {"Bold", "Italic", "Mono", "Link"}
    link = next(part for part in metadata if part["type"] == "Link")
    assert link["link_url"] == "https://example.com"


def test_metadata_offsets_use_utf16_code_units():
    text, metadata = markdown_to_rubika_message("🙂 **Bold**")
    bold = next(part for part in metadata if part["type"] == "Bold")

    assert text == "🙂 Bold"
    assert bold["from_index"] == 3
    assert bold["length"] == 4


def test_fenced_code_content_is_preserved_as_preformatted_text():
    text, metadata = markdown_to_rubika_message("Example:\n```python\nprint('hello')\n```")
    pre = next(part for part in metadata if part["type"] == "Pre")

    assert "print('hello')" in text
    assert "```" not in text
    assert pre["length"] == len("print('hello')")


def test_markdown_extended_styles_and_heading():
    source = "## Section\n_single underscore_ **bold** --underlined-- ~~removed~~ ||hidden||"
    text, metadata = markdown_to_rubika_message(source)

    assert text == "Section\nsingle underscore bold underlined removed hidden"
    assert {part["type"] for part in metadata} >= {
        "Bold", "Italic", "Underline", "Strike", "Spoiler"
    }


def test_task_lists_and_blockquotes_are_normalized():
    text, metadata = markdown_to_rubika_message("- [ ] todo\n- [x] done\n> quoted")

    assert text == "☐ todo\n☑ done\nquoted"
    quote = next(part for part in metadata if part["type"] == "Quote")
    assert quote["length"] == len("quoted")


def test_long_messages_are_split_without_losing_content():
    source = ("alpha beta\n" * 500).strip()
    chunks = _split_message(source, 100)

    assert all(len(chunk) <= 100 for chunk in chunks)
    assert "".join(chunks) == source


def test_metadata_is_rebased_for_each_message_chunk():
    metadata = [{"type": "Bold", "from_index": 7, "length": 9}]
    chunk_metadata = _metadata_for_chunk(metadata, "prefix ", "bold text")

    assert chunk_metadata == [{"type": "Bold", "from_index": 0, "length": 9}]


def test_natural_remember_phrase_creates_shareable_profile_memory():
    memory = extract_remember_request("یادت باشه من مهبدم")

    assert memory == "من مهبدم"
    assert is_group_safe_memory(memory)
    assert is_group_safe_memory("من مهبد هستم")


def test_persian_cpp_preference_is_shareable_but_sensitive_data_is_not():
    assert is_group_safe_memory("من سی‌پلاس‌پلاس دوست دارم")
    assert not is_group_safe_memory("رمز حسابم 12345 است")


def test_underscores_inside_identifiers_are_not_treated_as_italics():
    text, metadata = markdown_to_rubika_message("snake_case and _italic_")

    assert text == "snake_case and italic"
    assert [part["type"] for part in metadata] == ["Italic"]
