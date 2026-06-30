from __future__ import annotations
import json
import os
import re
import tempfile

# Incremental autosave of the project snapshot to disk, so a kernel crash or a
# cell error never loses generated options / images. The app writes on every
# state change; this module is pure I/O (no marimo dependency).

ENV_VAR = "SLIDEMAKER_AUTOSAVE"
DEFAULT_FILENAME = "slide_project.autosave.json"


def default_path() -> str:
    """Where autosaves are written — overridable via $SLIDEMAKER_AUTOSAVE."""
    return os.environ.get(ENV_VAR) or DEFAULT_FILENAME


def slugify(name: str) -> str:
    """Filesystem-safe slug from a project name ("My Deck!" -> "my-deck"); "" if empty."""
    slug = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return slug


def path_for(name: str) -> str:
    """Autosave path derived from a project name, falling back to default_path().

    $SLIDEMAKER_AUTOSAVE still wins (explicit override) when set.
    """
    if os.environ.get(ENV_VAR):
        return os.environ[ENV_VAR]
    slug = slugify(name)
    return f"{slug}.autosave.json" if slug else DEFAULT_FILENAME


def write_snapshot(path: str, snapshot: dict) -> None:
    """Atomically write a project snapshot to `path`.

    Writes to a temp file in the same directory, then os.replace() — so a crash
    mid-write can never corrupt the existing autosave.
    """
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".autosave-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(snapshot, fh, indent=2)
        os.replace(tmp, path)
    except BaseException:
        # Don't leave a stray temp file behind if the write fails.
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_snapshot(path: str) -> dict | None:
    """Load a previously autosaved snapshot, or None if missing/unreadable."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None
