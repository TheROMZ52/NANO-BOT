import re


def markdown_to_rubika_text(value: str) -> str:
    """Convert common Markdown into clean plain text for Rubika Bot API v3."""
    text = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    tick = chr(96)
    code_blocks: list[str] = []

    def keep_code(match: re.Match[str]) -> str:
        code = match.group(1).strip("\n")
        code_blocks.append(code)
        return f"\n[CODE_BLOCK_{len(code_blocks) - 1}]\n"

    fence = re.escape(tick) * 3
    text = re.sub(fence + r"[^\n]*\n?(.*?)" + fence, keep_code, text, flags=re.DOTALL)
    text = re.sub(r"\$\$(.*?)\$\$", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"\$(.*?)\$", r"\1", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s{0,3}>\s?", "│ ", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*[-*_]{3,}\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"!?\\[([^\\]]+)\\]\\((https?://[^\\s)]+)(?:\\s+[^)]*)?\\)", r"\1 (\2)", text)
    text = re.sub(r"\*\*(.*?)\*\*|__(.*?)__", lambda m: m.group(1) or m.group(2), text, flags=re.DOTALL)
    text = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"(?<!_)\_(?!\s)(.+?)(?<!\s)\_(?!_)", r"\1", text, flags=re.DOTALL)
    text = re.sub(re.escape(tick) + r"([^" + re.escape(tick) + r"]+)" + re.escape(tick), r"\1", text)
    text = re.sub(r"^\s*[-+]\s+", "• ", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+[.)]\s+", lambda m: m.group(0).lstrip(), text, flags=re.MULTILINE)
    text = re.sub(r"\\([\\*_{}\[\]()#+.!|>-])", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    for index, code in enumerate(code_blocks):
        text = text.replace(f"[CODE_BLOCK_{index}]", code)

    return text.strip()
