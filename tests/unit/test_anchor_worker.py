import json
import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("OPENROUTER_API_KEY", "test")   # tests must never use the real key or quota
import anchor_worker


def fake_client(reply_text):
    create = lambda **kw: NS(choices=[NS(message=NS(content=reply_text))])
    return NS(chat=NS(completions=NS(create=create)))

def test_parse_list_strips_markdown_fences():
    assert anchor_worker.parse_list('```json\n[{"id": 1}]\n```') == [{"id": 1}]

def test_parse_list_ignores_text_around_the_list():
    assert anchor_worker.parse_list('Sure! [{"id": 1}] Hope that helps') == [{"id": 1}]

def test_parse_list_raises_on_garbage():
    with pytest.raises(json.JSONDecodeError):
        anchor_worker.parse_list("sorry, I cannot do that")

def test_analyse_batch_keeps_valid_items_and_repairs_or_drops_bad_ones(monkeypatch):
    reply = json.dumps([
        {"id": 1, "anchor": "Parliament passed the bill.", "entities": {}, "article_type": "news"},
        {"id": 2, "anchor": "", "article_type": "news"},                     # empty anchor: dropped
        {"id": 3, "anchor": "A fire broke out.", "article_type": "weird"},   # bad type: becomes 'other'
    ])
    monkeypatch.setattr(anchor_worker, "client", fake_client(reply))
    rows = [(1, "t1", "s", "en"), (2, "t2", "s", "hi"), (3, "t3", "s", "mr")]
    out, err = anchor_worker.analyse_batch(rows)
    assert err is None and set(out) == {1, 3}
    assert out[3]["article_type"] == "other" and out[3]["entities"] == {}

def test_analyse_batch_reports_malformed_reply(monkeypatch):
    monkeypatch.setattr(anchor_worker, "client", fake_client("not json"))
    out, err = anchor_worker.analyse_batch([(1, "t", "s", "en")])
    assert out == {} and "JSONDecodeError" in err