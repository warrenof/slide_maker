from __future__ import annotations
import os
import pathlib

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from src.llm import client as llm_client, prompts as llm_prompts
from src.llm.models import (
    PHASE1_SPLIT, PHASE2_REVIEW, PHASE3_OPTIONS, IMAGE_GEN, split_catalogue,
)
from src.models import slide_to_dict
from src.diagrams import cartoon as cartoon_mod, web as diagram_web
from src.parsers import (
    pptx as pptx_parser, html as html_parser,
    markdown as md_parser, text as txt_parser,
)
from src.export.markdown import compile_brief
from src.export.json_export import compile_json
from src.export.html_deck import compile_html
from src.export.pptx import compile_pptx
from src.export import autosave

from server import schemas

router = APIRouter(prefix="/api")

_WALKTHROUGH = pathlib.Path(__file__).resolve().parent.parent / "WALKTHROUGH.md"


def _usage() -> dict:
    return llm_client.get_usage()


def _slides_out(slides) -> list[dict]:
    return [slide_to_dict(s) for s in slides]


# ── Setup / catalogue ───────────────────────────────────────────────────────

@router.get("/key-status")
def key_status() -> dict:
    return {"present": bool(os.environ.get("OPENROUTER_API_KEY"))}


@router.get("/models")
def models() -> dict:
    raw = llm_client.list_models()
    chat_models, image_models = split_catalogue(raw)
    # Guarantee the configured defaults are always selectable.
    for d in (PHASE3_OPTIONS, PHASE2_REVIEW):
        if d not in chat_models:
            chat_models = [d] + chat_models
    if IMAGE_GEN not in image_models:
        image_models = [IMAGE_GEN] + image_models
    return {
        "chat_models": chat_models,
        "image_models": image_models,
        "count": len(raw),
        "defaults": {
            "split": PHASE1_SPLIT, "review": PHASE2_REVIEW,
            "options": PHASE3_OPTIONS, "image": IMAGE_GEN,
        },
    }


@router.get("/usage")
def usage() -> dict:
    return _usage()


@router.post("/usage/reset")
def usage_reset() -> dict:
    llm_client.reset_usage()
    return _usage()


# ── Phase 1 — parse ─────────────────────────────────────────────────────────

@router.get("/walkthrough")
def walkthrough() -> dict:
    try:
        slides = md_parser.parse(_WALKTHROUGH.read_bytes())
    except Exception as exc:  # noqa: BLE001 — surfaced to the UI
        return {"slides": [], "error": f"{type(exc).__name__}: {exc}"}
    return {"slides": _slides_out(slides), "error": ""}


@router.post("/parse")
async def parse(
    file: UploadFile = File(...),
    context: str = Form("General presentation"),
    target: str = Form("generalists"),
    content_mode: str = Form("keep"),
    format_mode: str = Form("Quick Read"),
    split_model: str = Form(PHASE1_SPLIT),
) -> dict:
    name = (file.filename or "").lower()
    data = await file.read()
    try:
        if name.endswith(".pptx"):
            slides = pptx_parser.parse(data)
        elif name.endswith((".html", ".htm")):
            slides = html_parser.parse(data)
        elif name.endswith(".md"):
            slides = md_parser.parse(data)
        else:
            def _llm_split(text: str):
                msgs = llm_prompts.split_messages(text, context, target, content_mode, format_mode)
                return llm_client.chat_json(msgs, split_model).get("slides", [])
            try:
                slides = txt_parser.parse(data, _llm_split)
            except Exception:  # noqa: BLE001 — fall back to offline split
                slides = txt_parser.parse_local(data)
    except Exception as exc:  # noqa: BLE001
        return {"slides": [], "error": f"{type(exc).__name__}: {exc}", "usage": _usage()}
    return {"slides": _slides_out(slides), "error": "", "usage": _usage()}


# ── Phase 1.5 — rewrite ─────────────────────────────────────────────────────

@router.post("/rewrite")
def rewrite(req: schemas.RewriteRequest) -> dict:
    slides = [s.to_slide() for s in req.slides]
    s = req.settings
    try:
        msgs = llm_prompts.rewrite_messages(slides, s.context, s.target, s.content_mode, s.format_mode)
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {"slides": raw.get("slides", []), "usage": _usage()}


# ── Phase 2 — IA structuring ────────────────────────────────────────────────

@router.post("/structure")
def structure(req: schemas.StructureRequest) -> dict:
    slides = [s.to_slide() for s in req.slides]
    s = req.settings
    try:
        msgs = llm_prompts.structure_messages(
            slides, req.framework, s.context, s.target, s.content_mode, s.format_mode)
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    out = []
    for i, sl in enumerate(raw.get("slides", []) or []):
        out.append({
            "index": i,
            "title": sl.get("title", ""),
            "assertion": sl.get("assertion", ""),
            "key_points": sl.get("key_points", []) or [],
            "content": sl.get("content", ""),
            "notes": "", "source_format": "structured",
        })
    return {"slides": out, "usage": _usage()}


# ── Phase 3 — composed options / image / render ─────────────────────────────

@router.post("/options")
def options(req: schemas.OptionRequest) -> dict:
    slide = req.slide.to_slide()
    s = req.settings
    try:
        msgs = llm_prompts.slide_option_messages(
            slide, s.context, s.target, s.content_mode, s.format_mode,
            framework=req.framework, ratio=req.ratio,
        )
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {"option": _normalise_option(raw), "usage": _usage()}


@router.post("/refine-option")
def refine_option(req: schemas.RefineRequest) -> dict:
    slide = req.slide.to_slide()
    s = req.settings
    try:
        msgs = llm_prompts.refine_option_messages(
            slide, req.existing_labels, s.context, s.target, s.content_mode, s.format_mode,
            steer=req.steer, framework=req.framework, ratio=req.ratio,
        )
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {"option": _normalise_option(raw), "usage": _usage()}


@router.post("/reformat-option")
def reformat_option(req: schemas.ReformatRequest) -> dict:
    import json
    slide = req.slide.to_slide()
    s = req.settings
    option_json = json.dumps(req.option.model_dump())
    try:
        msgs = llm_prompts.reformat_option_messages(
            slide, option_json, s.context, s.target, s.content_mode, s.format_mode, ratio=req.ratio)
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {"option": _normalise_option(raw), "usage": _usage()}


@router.post("/image")
def image(req: schemas.ImageRequest) -> dict:
    try:
        data_uri = cartoon_mod.generate(req.prompt, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {"image_data": data_uri, "usage": _usage()}


@router.post("/render")
def render(req: schemas.RenderRequest) -> dict:
    return diagram_web.render_payload(
        req.kind, spec=req.spec, image_data=req.image_data, ratio=req.ratio,
    )


# ── Phase 4 — compile ───────────────────────────────────────────────────────

@router.post("/compile")
def compile_route(req: schemas.CompileRequest) -> dict:
    briefs = [b.to_brief() for b in req.briefs]
    s = req.settings
    md = compile_brief(briefs, s.context, s.target, s.content_mode, s.format_mode)
    return {"markdown": md, "filename": f"{autosave.slugify(s.project_name) or 'slide'}_brief.md"}


@router.post("/export/{fmt}")
def export_route(fmt: str, req: schemas.ExportRequest):
    from fastapi.responses import JSONResponse, Response

    briefs = [b.to_brief() for b in req.briefs]
    s = req.settings
    images = {int(k): v for k, v in req.images.items()}
    stem = autosave.slugify(s.project_name) or "slide"

    if fmt == "json":
        return JSONResponse({
            "data": compile_json(briefs, s.context, s.target, s.content_mode, s.format_mode),
            "filename": f"{stem}_deck.json",
        })
    if fmt == "html":
        html = compile_html(briefs, s.context, s.target, s.content_mode, s.format_mode, images)
        return Response(
            content=html, media_type="text/html",
            headers={"Content-Disposition": f'attachment; filename="{stem}_deck.html"'},
        )
    if fmt == "pptx":
        data = compile_pptx(briefs, s.context, s.target, s.content_mode, s.format_mode,
                            images, ratio=s.aspect_ratio)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={"Content-Disposition": f'attachment; filename="{stem}_deck.pptx"'},
        )
    raise HTTPException(status_code=400, detail=f"Unknown export format: {fmt}")


# ── Autosave ────────────────────────────────────────────────────────────────

@router.post("/autosave")
def autosave_write(req: schemas.AutosaveRequest) -> dict:
    path = autosave.path_for(req.project_name)
    autosave.write_snapshot(path, req.snapshot)
    return {"path": path}


@router.get("/autosave")
def autosave_read(project_name: str = "") -> dict:
    return {"snapshot": autosave.read_snapshot(autosave.path_for(project_name))}


@router.delete("/autosave")
def autosave_delete(project_name: str = "") -> dict:
    return {"deleted": autosave.delete_project(project_name)}


@router.get("/projects")
def projects() -> dict:
    return {"projects": autosave.list_projects()}


# ── helpers ─────────────────────────────────────────────────────────────────

def _flatten_elements(raw_elements) -> list:
    """Flatten any element that is actually a GROUP of nested elements.

    Models sometimes emit e.g. a "grid" element whose `items` are nested metric
    objects (mixing the layout vocabulary with element kinds). Recursively hoist
    those nested elements to the top level so they render individually.
    """
    out = []
    for e in (raw_elements or []):
        if not isinstance(e, dict):
            continue
        items = e.get("items") or []
        if isinstance(items, list) and items and all(isinstance(x, dict) and "kind" in x for x in items):
            out.extend(_flatten_elements(items))
        else:
            out.append(e)
    return out


def _coerce_kind(e: dict, items: list) -> str:
    """Map an element to a valid kind, salvaging invalid/hallucinated kinds."""
    from src.models import ELEMENT_KINDS
    kind = (e.get("kind") or "paragraph").lower()
    if kind in ELEMENT_KINDS:
        return kind
    if e.get("value"):
        return "metric"
    if e.get("image_prompt") or e.get("image_data"):
        return "image"
    if items:
        return "bullets"
    if e.get("attribution"):
        return "quote"
    return "paragraph"


def _normalise_option(raw: dict) -> dict:
    """Coerce a raw LLM option into the SlideOption wire shape.

    Chart specs arrive as nested Plotly JSON (stringify them); bullet items that
    come back as a string are split; nested element groups are flattened; and any
    invalid element kind is salvaged to the closest valid one.
    """
    import json
    raw = raw or {}
    elements = []
    for e in _flatten_elements(raw.get("elements", [])):
        spec = e.get("spec", "")
        if isinstance(spec, (dict, list)):
            spec = json.dumps(spec)
        items = e.get("items", []) or []
        if isinstance(items, str):
            items = [ln for ln in items.splitlines() if ln.strip()]
        items = [x if isinstance(x, str) else (x.get("text") or x.get("label") or str(x))
                 for x in items]
        elements.append({
            "kind": _coerce_kind(e, items),
            "text": e.get("text", "") or "",
            "items": items,
            "value": e.get("value", "") or "",
            "label": e.get("label", "") or "",
            "attribution": e.get("attribution", "") or "",
            "spec": spec if isinstance(spec, str) else str(spec),
            "image_prompt": e.get("image_prompt", "") or "",
            "image_data": "",
        })
    return {
        "layout": raw.get("layout", "single-visual"),
        "label": raw.get("label", ""),
        "description": raw.get("description", ""),
        "rationale": raw.get("rationale", ""),
        "elements": elements,
    }
