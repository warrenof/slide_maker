import json
import os

from src.export import autosave


def test_default_path_env_override(monkeypatch):
    monkeypatch.delenv(autosave.ENV_VAR, raising=False)
    assert autosave.default_path() == autosave.DEFAULT_FILENAME
    monkeypatch.setenv(autosave.ENV_VAR, "/tmp/custom.json")
    assert autosave.default_path() == "/tmp/custom.json"


def test_write_then_read_roundtrip(tmp_path):
    path = str(tmp_path / "proj.json")
    snap = {"version": 1, "slides": [{"title": "A"}], "images": {"0": "data:..."}}
    autosave.write_snapshot(path, snap)
    assert autosave.read_snapshot(path) == snap
    # Stored as readable JSON.
    assert json.loads((tmp_path / "proj.json").read_text())["slides"][0]["title"] == "A"


def test_write_is_atomic_overwrite(tmp_path):
    path = str(tmp_path / "proj.json")
    autosave.write_snapshot(path, {"n": 1})
    autosave.write_snapshot(path, {"n": 2})
    assert autosave.read_snapshot(path) == {"n": 2}
    # No leftover temp files in the directory.
    leftovers = [f for f in os.listdir(tmp_path) if f.startswith(".autosave-")]
    assert leftovers == []


def test_read_missing_returns_none(tmp_path):
    assert autosave.read_snapshot(str(tmp_path / "nope.json")) is None


def test_read_invalid_json_returns_none(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not valid json")
    assert autosave.read_snapshot(str(bad)) is None


def test_write_creates_missing_directory(tmp_path):
    path = str(tmp_path / "nested" / "dir" / "proj.json")
    autosave.write_snapshot(path, {"ok": True})
    assert autosave.read_snapshot(path) == {"ok": True}


def test_slugify():
    assert autosave.slugify("My Deck!") == "my-deck"
    assert autosave.slugify("  A__B  ") == "a-b"
    assert autosave.slugify("") == ""


def test_path_for_uses_slug(monkeypatch):
    monkeypatch.delenv(autosave.ENV_VAR, raising=False)
    assert autosave.path_for("My Deck") == "my-deck.autosave.json"
    assert autosave.path_for("") == autosave.DEFAULT_FILENAME


def test_path_for_env_override_wins(monkeypatch):
    monkeypatch.setenv(autosave.ENV_VAR, "/tmp/forced.json")
    assert autosave.path_for("My Deck") == "/tmp/forced.json"


def test_list_projects(tmp_path, monkeypatch):
    # Point the autosave dir at a temp dir via the env override.
    monkeypatch.setenv(autosave.ENV_VAR, str(tmp_path / "slide_project.autosave.json"))
    autosave.write_snapshot(str(tmp_path / "alpha.autosave.json"),
                            {"settings": {"project_name": "Alpha"}, "slides": [{"title": "x"}]})
    autosave.write_snapshot(str(tmp_path / "beta.autosave.json"),
                            {"settings": {"project_name": "Beta"}, "briefs": [1, 2, 3]})
    names = {p["project_name"]: p["slides"] for p in autosave.list_projects()}
    assert names == {"Alpha": 1, "Beta": 3}


def test_delete_project(tmp_path, monkeypatch):
    monkeypatch.delenv(autosave.ENV_VAR, raising=False)
    monkeypatch.chdir(tmp_path)
    autosave.write_snapshot(autosave.path_for("Gone"), {"settings": {}, "slides": []})
    assert autosave.delete_project("Gone") is True
    assert autosave.delete_project("Gone") is False  # already gone
