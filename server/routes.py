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


# ── Phase 2 — review + split ────────────────────────────────────────────────

@router.post("/review")
def review(req: schemas.ReviewRequest) -> dict:
    slides = [s.to_slide() for s in req.slides]
    s = req.settings
    try:
        msgs = llm_prompts.review_messages(slides, s.context, s.target, s.content_mode, s.format_mode)
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {
        "overall_feedback": raw.get("overall_feedback", ""),
        "audience_fit_score": raw.get("audience_fit_score"),
        "per_slide": raw.get("per_slide", []),
        "usage": _usage(),
    }


@router.post("/split-slide")
def split_slide(req: schemas.SplitSlideRequest) -> dict:
    slide = req.slide.to_slide()
    s = req.settings
    try:
        msgs = llm_prompts.split_slide_messages(slide, s.context, s.target, s.content_mode, s.format_mode)
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {"slides": (raw.get("slides") or [])[:2], "usage": _usage()}


# ── Phase 3 — options / image / render ──────────────────────────────────────

@router.post("/options")
def options(req: schemas.OptionsRequest) -> dict:
    slide = req.slide.to_slide()
    s = req.settings
    try:
        msgs = llm_prompts.options_messages(
            slide, s.context, s.target, s.content_mode, s.format_mode,
            steer=req.steer, ratio=req.ratio,
        )
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    return {"options": _normalise_options(raw.get("options", [])), "usage": _usage()}


@router.post("/option-single")
def option_single(req: schemas.OptionSingleRequest) -> dict:
    slide = req.slide.to_slide()
    s = req.settings
    try:
        msgs = llm_prompts.option_messages_single(
            slide, s.context, s.target, s.content_mode, s.format_mode,
            req.option_type, steer=req.steer, ratio=req.ratio,
        )
        raw = llm_client.chat_json(msgs, req.model)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}")
    opts = _normalise_options(raw.get("options", []))
    if not opts:
        raise HTTPException(status_code=502, detail="Model returned no option.")
    return {"option": opts[0], "usage": _usage()}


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
        req.type, spec=req.spec, image_prompt=req.image_prompt,
        image_data=req.image_data, ratio=req.ratio,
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

def _normalise_options(opts_raw: list) -> list[dict]:
    """Coerce raw LLM option dicts into the DiagramOption wire shape.

    Chart specs arrive as nested JSON objects (per the prompt) — stringify them
    so `spec` is always a string, matching how the Marimo app's opts_from_raw
    behaves. Only the first 3 are kept.
    """
    import json
    out: list[dict] = []
    for o in (opts_raw or [])[:3]:
        spec = o.get("spec", "")
        if isinstance(spec, (dict, list)):
            spec = json.dumps(spec)
        out.append({
            "type": o.get("type", "graph"),
            "label": o.get("label", ""),
            "description": o.get("description", ""),
            "spec": spec if isinstance(spec, str) else str(spec),
            "image_prompt": o.get("image_prompt", ""),
        })
    return out
