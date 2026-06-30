import json

import pytest

from src.llm.client import _extract_json


def test_extract_clean_json():
    assert _extract_json('{"a": 1, "b": true}') == {"a": 1, "b": True}


def test_extract_fenced_json():
    raw = '```json\n{"x": [1, 2, 3]}\n```'
    assert _extract_json(raw) == {"x": [1, 2, 3]}


def test_extract_bare_fence():
    raw = '```\n{"y": "z"}\n```'
    assert _extract_json(raw) == {"y": "z"}


def test_extract_json_with_surrounding_prose():
    raw = 'Sure! Here is the result:\n{"ok": true}\nHope that helps.'
    assert _extract_json(raw) == {"ok": True}


def test_extract_unescaped_quote_in_string():
    # LLMs routinely emit an unescaped quote mid-string, which ends the string
    # early so json.loads fails with "Expecting ',' delimiter". Repair it.
    raw = '{"slides": [{"index": 0, "content": "the "best" way to do it"}]}'
    assert _extract_json(raw) == {"slides": [{"index": 0, "content": 'the "best" way to do it'}]}


def test_extract_trailing_comma():
    assert _extract_json('{"a": 1, "b": 2,}') == {"a": 1, "b": 2}


def test_extract_garbage_raises():
    with pytest.raises(json.JSONDecodeError):
        _extract_json("this has no json at all")
