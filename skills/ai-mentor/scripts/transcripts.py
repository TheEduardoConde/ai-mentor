"""Shared reader for Claude Code transcripts. Read-only. No packages."""
import json
import os
from pathlib import Path


def root():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"


def is_helper(path):
    return "subagents" in Path(path).parts


def entries(path):
    """Yield (line number, entry) for each readable entry."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for no, line in enumerate(f, 1):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict):
                yield no, d


def as_dict(value):
    return value if isinstance(value, dict) else {}


def blocks(entry):
    c = as_dict(entry.get("message")).get("content")
    if isinstance(c, str):
        return [{"type": "text", "text": c}]
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def result_size(block):
    """Characters of text in a tool result. Pictures are not counted."""
    c = block.get("content")
    if isinstance(c, str):
        return len(c)
    return sum(len(str(b.get("text") or "")) for b in c if isinstance(b, dict)) if isinstance(c, list) else 0


def typed_text(entry):
    """What the person typed, or '' for tool results, notices and injected text."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isSidechain") or entry.get("isCompactSummary"):
        return ""
    if as_dict(entry.get("origin")).get("kind") not in (None, "human"):
        return ""
    bs = blocks(entry)
    if any(b.get("type") == "tool_result" for b in bs):
        return ""
    text = " ".join(str(b.get("text") or "") for b in bs if b.get("type") == "text").strip()
    return "" if text.startswith(("<", "[Request interrupted", "Caveat:", "Base directory for this skill")) else text


def context_size(usage):
    return sum(usage.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
