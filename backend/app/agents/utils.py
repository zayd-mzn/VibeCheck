"""Shared utilities for LLM agent response parsing."""
from __future__ import annotations

import json
import re


def extract_json(raw: str):
    """
    Robustly extract JSON from an LLM response.
    Tries multiple strategies in order:
    1. ```json ... ``` code fence
    2. ``` ... ``` code fence
    3. Raw parse of the entire response
    4. Find first { or [ and parse from there
    """
    text = raw.strip()

    # Strategy 1: ```json fence
    m = re.search(r"```json\s*([\s\S]*?)```", text)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Strategy 2: generic ``` fence
    m = re.search(r"```\s*([\s\S]*?)```", text)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Strategy 3: raw parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strategy 4: find the first JSON object or array boundary
    for start_char, end_char in [('{', '}'), ('[', ']')]:
        start = text.find(start_char)
        if start == -1:
            continue
        # Walk backwards from end to find matching close
        end = text.rfind(end_char)
        if end == -1 or end <= start:
            continue
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            continue

    raise json.JSONDecodeError("Could not extract JSON from response", text, 0)
