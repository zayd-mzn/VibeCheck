import pytest

from app.agents.parsing import extract_list, extract_object


def test_object_with_prose_and_fence():
    assert extract_object('Sure!\n```json\n{"a": {"b": 1}}\n```\nDone') == {"a": {"b": 1}}


@pytest.mark.parametrize("text,expected", [
    ('[{"a": 1}, {"a": 2}]', [{"a": 1}, {"a": 2}]),
    ('Here it is: [{"a": 1}] hope that helps', [{"a": 1}]),          # single item in prose
    ('{"findings": [{"a": 1}]}', [{"a": 1}]),                        # wrapped
    ('{"a": 1}', [{"a": 1}]),                                        # bare object
    ('```json\n[{"a": "```js x```"}]\n```', [{"a": "```js x```"}]),  # fence inside a string
    ('[{"a": 1}, {"a": 2}, {"a": "cut of', [{"a": 1}, {"a": 2}]),    # truncated
    ("No problems found: []", []),
])
def test_list(text, expected):
    assert extract_list(text) == expected


@pytest.mark.parametrize("fn", [extract_list, extract_object])
def test_no_json_is_an_error_not_an_empty_result(fn):
    with pytest.raises(ValueError):
        fn("I cannot help with that.")
