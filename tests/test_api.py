import io

import pytest
from fastapi.testclient import TestClient

from server.main import app
from src.llm import client as llm_client
from src.diagrams import cartoon as cartoon_mod

client = TestClient(app)

_SETTINGS = {
    "project_name": "Test Deck", "context": "ctx", "target": "generalists",
    "content_mode": "rewrite", "format_mode": "Quick Read", "aspect_ratio": "16:9",
    "review_model": "m", "options_model": "m", "image_model": "im",
}

_SLIDE = {"index": 0, "title": "S1", "content": "content", "notes": "",
          "source_format": "md", "assertion": "A claim.", "key_points": ["k1"]}


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """Block every real OpenRouter call; each test overrides what it needs."""
    monkeypatch.setattr(llm_client, "list_models", lambda: [])
    monkeypatch.setattr(llm_client, "get_usage", lambda: {"calls": 1, "cost": 0.01,
                                                          "prompt_tokens": 10,
                                                          "completion_tokens": 5,
                                                          "total_tokens": 15})

    def _boom(*a, **k):
        raise AssertionError("unexpected network call")
    monkeypatch.setattr(llm_client, "chat_json", _boom)
    monkeypatch.setattr(llm_client, "generate_image", _boom)


def test_key_status():
    assert "present" in client.get("/api/key-status").json()


def test_models_falls_back_to_curated():
    body = client.get("/api/models").json()
    assert body["chat_models"] and body["image_models"]
    assert body["defaults"]["review"] in body["chat_models"]


def test_usage_and_reset(monkeypatch):
    assert client.get("/api/usage").json()["calls"] == 1
    called = {"n": 0}
    monkeypatch.setattr(llm_client, "reset_usage", lambda: called.__setitem__("n", 1))
    client.post("/api/usage/reset")
    assert called["n"] == 1


def test_parse_markdown_no_llm():
    files = {"file": ("deck.md", io.BytesIO(b"# One\nA\n\n# Two\nB"), "text/markdown")}
    body = client.post("/api/parse", files=files).json()
    assert body["error"] == "" and len(body["slides"]) == 2


def test_walkthrough_loads():
    assert len(client.get("/api/walkthrough").json()["slides"]) > 0


def test_structure(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {"slides": [
        {"title": "Governing thought", "assertion": "We should invest.",
         "key_points": ["a", "b"], "content": "..."},
    ]})
    req = {"slides": [_SLIDE], "settings": _SETTINGS, "framework": "Minto Pyramid", "model": "m"}
    body = client.post("/api/structure", json=req).json()
    assert body["slides"][0]["assertion"] == "We should invest."
    assert body["slides"][0]["index"] == 0
    assert body["slides"][0]["key_points"] == ["a", "b"]


def test_options_single_composed(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {
        "layout": "assertion-evidence", "label": "Trend", "description": "d", "rationale": "r",
        "elements": [
            {"kind": "assertion", "text": "Sales grew."},
            {"kind": "chart", "spec": {"data": [], "layout": {}}},  # nested → stringified
            {"kind": "bullets", "items": "one\ntwo"},               # string → split
        ],
    })
    req = {"slide": _SLIDE, "settings": _SETTINGS, "model": "m", "framework": "Assertion-Evidence", "ratio": "16:9"}
    opt = client.post("/api/options", json=req).json()["option"]
    assert opt["layout"] == "assertion-evidence"
    assert isinstance(opt["elements"][1]["spec"], str) and '"data"' in opt["elements"][1]["spec"]
    assert opt["elements"][2]["items"] == ["one", "two"]


def test_normalise_flattens_groups_and_coerces_kinds():
    from server.routes import _normalise_option
    raw = {"layout": "two-column", "label": "L", "elements": [
        {"kind": "assertion", "text": "A"},
        # a hallucinated "grid" element that nests metric elements → flattened
        {"kind": "grid", "items": [
            {"kind": "metric", "value": "3x", "label": "growth"},
            {"kind": "metric", "value": "128%", "label": "NRR"},
        ]},
        {"kind": "chart", "spec": {"data": [], "layout": {}}},  # nested → stringified
        {"kind": "sidebar", "text": "note"},                    # unknown kind → paragraph
    ]}
    opt = _normalise_option(raw)
    assert [e["kind"] for e in opt["elements"]] == ["assertion", "metric", "metric", "chart", "paragraph"]
    assert isinstance(opt["elements"][3]["spec"], str) and '"data"' in opt["elements"][3]["spec"]


def test_refine_option(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {
        "layout": "two-column", "label": "Alt", "elements": [{"kind": "paragraph", "text": "x"}]})
    req = {"slide": _SLIDE, "settings": _SETTINGS, "model": "m",
           "existing_labels": ["assertion-evidence — Trend"], "steer": "timeline"}
    assert client.post("/api/refine-option", json=req).json()["option"]["layout"] == "two-column"


def test_reformat_option(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {
        "layout": "single-visual", "label": "Tight", "elements": [{"kind": "assertion", "text": "short"}]})
    req = {"slide": _SLIDE,
           "option": {"layout": "grid", "label": "Dense", "elements": [{"kind": "paragraph", "text": "lots"}]},
           "settings": _SETTINGS, "model": "m", "ratio": "16:9"}
    assert client.post("/api/reformat-option", json=req).json()["option"]["layout"] == "single-visual"


def test_image(monkeypatch):
    monkeypatch.setattr(cartoon_mod, "generate", lambda prompt, model: "data:image/jpeg;base64,ZZ")
    assert client.post("/api/image", json={"prompt": "p", "model": "im"}).json()["image_data"].startswith("data:image")


def test_render_chart_and_diagram():
    assert client.post("/api/render", json={"kind": "diagram", "spec": "graph LR;A-->B"}).json()["kind"] == "mermaid"
    r = client.post("/api/render", json={"kind": "chart", "spec": '{"data":[],"layout":{}}'}).json()
    assert r["kind"] == "plotly"


def _export_body():
    return {"briefs": [{
        "slide": _SLIDE,
        "options": [{"layout": "assertion-evidence", "label": "O", "description": "d", "rationale": "",
                     "elements": [{"kind": "diagram", "spec": "graph LR;A-->B"}]}],
        "selected_index": 0, "refined_description": "", "options_model": "", "image_model": "",
    }], "settings": _SETTINGS, "images": {}}


def test_compile_markdown():
    body = client.post("/api/compile", json={"briefs": _export_body()["briefs"], "settings": _SETTINGS}).json()
    assert "# Slide Deck Build Spec" in body["markdown"]
    assert body["filename"] == "test-deck_brief.md"


def test_export_json_html_pptx():
    j = client.post("/api/export/json", json=_export_body()).json()
    assert j["data"]["slides"][0]["option"]["layout"] == "assertion-evidence"
    h = client.post("/api/export/html", json=_export_body())
    assert "<!doctype html>" in h.text
    p = client.post("/api/export/pptx", json=_export_body())
    assert p.content[:2] == b"PK"


def test_export_unknown_format():
    assert client.post("/api/export/xml", json=_export_body()).status_code == 400


def test_projects_and_autosave(tmp_path, monkeypatch):
    monkeypatch.setenv("SLIDEMAKER_AUTOSAVE", str(tmp_path / "slide_project.autosave.json"))
    client.post("/api/autosave", json={"snapshot": {"version": 2, "slides": [{"title": "x"}]},
                                       "project_name": "Test Deck"})
    got = client.get("/api/autosave", params={"project_name": "Test Deck"}).json()
    assert got["snapshot"]["slides"][0]["title"] == "x"
    assert client.get("/api/projects").status_code == 200
