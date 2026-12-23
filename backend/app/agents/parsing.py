"""Reads JSON out of model replies, which may have prose or code fences around it."""
from __future__ import annotations

import json

_decoder = json.JSONDecoder()


def _decode_all(text: str, opener: str):
    """Yield each JSON value that starts with `opener`, skipping past the ones found."""
    i = text.find(opener)
    while i != -1:
        try:
            value, end = _decoder.raw_decode(text, i)
            yield value
        except json.JSONDecodeError:
            end = i + 1
        i = text.find(opener, end)


def extract_object(text: str) -> dict:
    """The largest JSON object in the reply. Raises ValueError when there is none."""
    objects = [v for v in _decode_all(text, "{") if isinstance(v, dict)]
    if not objects:
        raise ValueError("No JSON object in the model's reply")
    return max(objects, key=lambda o: len(json.dumps(o)))


def extract_list(text: str) -> list[dict]:
    """
    The list of objects in the reply. Accepts a bare list, a list wrapped in an object, a single
    object, and a list cut off mid-way (complete items are kept).
    Raises ValueError when there is no list at all, so "no findings" is never assumed.
    """
    stripped = text.strip()
    if stripped.startswith("{"):
        try:
            value = json.loads(stripped)
        except json.JSONDecodeError:
            pass
        else:
            lists = [v for v in value.values()
                     if isinstance(v, list) and v and all(isinstance(i, dict) for i in v)]
            return lists[0] if len(value) == 1 and lists else [value] if value else []

    lists = [v for v in _decode_all(text, "[")
             if isinstance(v, list) and all(isinstance(i, dict) for i in v)]
    if any(lists):
        return max(lists, key=len)
    objects = [v for v in _decode_all(text, "{") if isinstance(v, dict) and v]
    if objects:
        return objects
    if lists:
        return []
    raise ValueError("No JSON list in the model's reply")
