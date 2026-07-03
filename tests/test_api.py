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


def test_usage_endpoint():
    assert client.get("/api/usage").json()["calls"] == 1


def test_usage_reset(monkeypatch):
    called = {"n": 0}
    monkeypatch.setattr(llm_client, "reset_usage", lambda: called.__setitem__("n", called["n"] + 1))
    client.post("/api/usage/reset")
    assert called["n"] == 1


def test_parse_markdown_no_llm():
    files = {"file": ("deck.md", io.BytesIO(b"# One\nA\n\n# Two\nB"), "text/markdown")}
    body = client.post("/api/parse", files=files).json()
    assert body["error"] == ""
    assert len(body["slides"]) == 2
    assert body["slides"][0]["title"] == "One"


def test_parse_txt_uses_llm_split(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json",
                        lambda msgs, model: {"slides": [{"title": "T", "content": "C"}]})
    files = {"file": ("notes.txt", io.BytesIO(b"some raw text"), "text/plain")}
    body = client.post("/api/parse", files=files).json()
    assert body["error"] == ""
    assert body["slides"][0]["title"] == "T"


def test_walkthrough_loads():
    body = client.get("/api/walkthrough").json()
    assert body["error"] == ""
    assert len(body["slides"]) > 0


def test_rewrite(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json",
                        lambda m, model: {"slides": [{"index": 0, "title": "R", "content": "rw"}]})
    req = {"slides": [{"index": 0, "title": "O", "content": "orig"}],
           "settings": _SETTINGS, "model": "m"}
    body = client.post("/api/rewrite", json=req).json()
    assert body["slides"][0]["title"] == "R"
    assert body["usage"]["calls"] == 1


def test_review(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {
        "overall_feedback": "ok", "audience_fit_score": 7,
        "per_slide": [{"index": 0, "issue": "x", "suggestion": "y", "priority": "high", "split": True}],
    })
    req = {"slides": [{"index": 0, "title": "O", "content": "c"}],
           "settings": _SETTINGS, "model": "m"}
    body = client.post("/api/review", json=req).json()
    assert body["audience_fit_score"] == 7
    assert body["per_slide"][0]["split"] is True


def test_split_slide(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {
        "slides": [{"title": "A", "content": "a"}, {"title": "B", "content": "b"}, {"title": "C"}],
    })
    req = {"slide": {"index": 0, "title": "O", "content": "c"}, "settings": _SETTINGS, "model": "m"}
    body = client.post("/api/split-slide", json=req).json()
    assert len(body["slides"]) == 2  # capped at 2


def test_options_stringifies_chart_spec(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {"options": [
        {"type": "chart", "label": "L", "description": "d", "spec": {"mark": "bar"}},
        {"type": "graph", "label": "G", "description": "d", "spec": "graph LR;A-->B"},
    ]})
    req = {"slide": {"index": 0, "title": "O", "content": "c"},
           "settings": _SETTINGS, "model": "m", "steer": "", "ratio": "16:9"}
    body = client.post("/api/options", json=req).json()
    assert isinstance(body["options"][0]["spec"], str)  # chart dict → JSON string
    assert '"mark"' in body["options"][0]["spec"]


def test_option_single(monkeypatch):
    monkeypatch.setattr(llm_client, "chat_json", lambda m, model: {"options": [
        {"type": "diagram", "label": "D", "description": "d", "spec": "flowchart TD;X-->Y"},
    ]})
    req = {"slide": {"index": 0, "title": "O", "content": "c"}, "settings": _SETTINGS,
           "model": "m", "option_type": "diagram", "steer": "", "ratio": "16:9"}
    body = client.post("/api/option-single", json=req).json()
    assert body["option"]["type"] == "diagram"


def test_image(monkeypatch):
    monkeypatch.setattr(cartoon_mod, "generate", lambda prompt, model: "data:image/jpeg;base64,ZZ")
    req = {"prompt": "a wireframe", "model": "im"}
    body = client.post("/api/image", json=req).json()
    assert body["image_data"].startswith("data:image")


def test_render_graph():
    body = client.post("/api/render", json={"type": "graph", "spec": "graph LR;A-->B"}).json()
    assert body["kind"] == "mermaid"


def test_compile_returns_markdown():
    req = {"briefs": [{
        "slide": {"index": 0, "title": "S1", "content": "content"},
        "options": [{"type": "graph", "label": "G", "description": "d", "spec": "graph LR;A-->B"}],
        "selected_index": 0, "refined_description": "", "image_data": "",
        "options_model": "", "image_model": "",
    }], "settings": _SETTINGS}
    body = client.post("/api/compile", json=req).json()
    assert "# Slide Deck Build Spec" in body["markdown"]
    assert body["filename"] == "test-deck_brief.md"


def _export_body():
    return {"briefs": [{
        "slide": {"index": 0, "title": "S1", "content": "content", "notes": "", "source_format": "md"},
        "options": [{"type": "graph", "label": "G", "description": "d", "spec": "graph LR;A-->B", "image_prompt": ""}],
        "selected_index": 0, "refined_description": "", "image_data": "",
        "options_model": "", "image_model": "",
    }], "settings": _SETTINGS, "images": {}}


def test_export_json_route():
    r = client.post("/api/export/json", json=_export_body())
    assert r.status_code == 200
    body = r.json()
    assert body["filename"] == "test-deck_deck.json"
    assert body["data"]["slides"][0]["visual"]["type"] == "graph"


def test_export_html_route():
    r = client.post("/api/export/html", json=_export_body())
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "<!doctype html>" in r.text


def test_export_pptx_route():
    r = client.post("/api/export/pptx", json=_export_body())
    assert r.status_code == 200
    assert r.content[:2] == b"PK"  # zip magic


def test_export_unknown_format():
    assert client.post("/api/export/xml", json=_export_body()).status_code == 400


def test_projects_list(tmp_path, monkeypatch):
    monkeypatch.setenv("SLIDEMAKER_AUTOSAVE", str(tmp_path / "slide_project.autosave.json"))
    from src.export import autosave
    autosave.write_snapshot(str(tmp_path / "a.autosave.json"),
                            {"settings": {"project_name": "A"}, "slides": [{"title": "x"}]})
    projects = client.get("/api/projects").json()["projects"]
    assert any(p["project_name"] == "A" for p in projects)


def test_autosave_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("SLIDEMAKER_AUTOSAVE", str(tmp_path / "snap.json"))
    snap = {"version": 1, "slides": [{"title": "x"}]}
    client.post("/api/autosave", json={"snapshot": snap, "project_name": "Test Deck"})
    got = client.get("/api/autosave", params={"project_name": "Test Deck"}).json()
    assert got["snapshot"]["slides"][0]["title"] == "x"
