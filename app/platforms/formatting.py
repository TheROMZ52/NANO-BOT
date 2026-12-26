import re
from typing import Any


_TOKEN = re.compile(
    r"(?P<pre>```(?:[^\n]*\n)?(?P<pre_text>.*?)```)"
    r"|(?P<link>\[(?P<link_text>[^\]]+)\]\((?P<link_url>https?://[^)\s]+)(?:\s+[^)]*)?\))"
    r"|(?P<bold>\*\*(?P<bold_text>.+?)\*\*)"
    r"|(?P<italic>__(?P<italic_text>.+?)__|\*(?P<italic_star>[^*\n]+)\*|(?<![\w])_(?P<italic_underscore>[^_\n]+)_(?![\w]))"
    r"|(?P<mono>`(?P<mono_text>[^\`\n]+)`)"
    r"|(?P<underline>--(?P<underline_text>.+?)--)"
    r"|(?P<strike>~~(?P<strike_text>.+?)~~)"
    r"|(?P<spoiler>\|\|(?P<spoiler_text>.+?)\|\|)"
    r"|(?P<quote>\^\^(?P<quote_text>.+?)\^\^)",
    re.DOTALL,
)

_MAX_METADATA_PARTS = 30


def _utf16_length(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def _prepare_markdown(value: str) -> str:
    source = (value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    lines: list[str] = []
    for line in source.split("\n"):
        heading = re.match(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if heading:
            line = f"**{heading.group(2)}**"
        if re.fullmatch(r"\s*[-*_]{3,}\s*", line):
            continue

        line = re.sub(r"^(\s*)[-+*]\s+\[ \]\s+", r"\1☐ ", line)
        line = re.sub(r"^(\s*)[-+*]\s+\[[xX]\]\s+", r"\1☑ ", line)
        line = re.sub(r"^(\s*)[-+*]\s+", r"\1• ", line)
        if re.match(r"^\s*>\s?", line):
            line = re.sub(r"^(\s*)>\s?", r"\1^^", line) + "^^"
        lines.append(line)
    return "\n".join(lines)


def markdown_to_rubika_message(value: str) -> tuple[str, list[dict[str, Any]]]:
    """Convert supported Markdown into plain text plus Rubika Bot API metadata.

    Rubika metadata offsets and lengths are measured in UTF-16 code units.
    """
    source = _prepare_markdown(value)
    output: list[str] = []
    parts: list[dict[str, Any]] = []
    cursor = 0

    style_map = {
        "pre": ("Pre", "pre_text"),
        "bold": ("Bold", "bold_text"),
        "italic": ("Italic", None),
        "mono": ("Mono", "mono_text"),
        "underline": ("Underline", "underline_text"),
        "strike": ("Strike", "strike_text"),
        "spoiler": ("Spoiler", "spoiler_text"),
        "quote": ("Quote", "quote_text"),
    }

    for match in _TOKEN.finditer(source):
        output.append(source[cursor:match.start()])
        kind = next(
            (name for name in ("pre", "link", "bold", "italic", "mono", "underline", "strike", "spoiler", "quote")
             if match.group(name) is not None),
            None,
        )

        if kind == "link":
            visible = match.group("link_text")
            start = _utf16_length("".join(output))
            output.append(visible)
            if len(parts) < _MAX_METADATA_PARTS and visible:
                parts.append({
                    "type": "Link",
                    "from_index": start,
                    "length": _utf16_length(visible),
                    "link_url": match.group("link_url"),
                })
        elif kind in style_map:
            api_type, group_name = style_map[kind]
            if kind == "italic":
                visible = (
                    match.group("italic_text")
                    or match.group("italic_star")
                    or match.group("italic_underscore")
                    or ""
                )
            else:
                visible = match.group(group_name) or ""
            if kind == "pre":
                visible = visible.strip("\n")
            start = _utf16_length("".join(output))
            output.append(visible)
            if len(parts) < _MAX_METADATA_PARTS and visible:
                parts.append({
                    "type": api_type,
                    "from_index": start,
                    "length": _utf16_length(visible),
                })
        else:
            output.append(match.group(0))
        cursor = match.end()

    output.append(source[cursor:])
    return "".join(output), parts


def markdown_to_rubika_text(value: str) -> str:
    """Compatibility helper returning only the plain-text component."""
    return markdown_to_rubika_message(value)[0]
