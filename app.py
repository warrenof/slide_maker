import marimo

__generated_with = "0.23.11"
app = marimo.App(width="full", app_title="Slide Enrichment Pipeline")


@app.cell
def _imports():
    import os
    import sys
    import json
    import marimo as mo
    from dotenv import load_dotenv

    load_dotenv()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    from src.models import Slide, DiagramOption, SlideBrief, format_option_label, get_option_spec
    from src.llm import client as llm_client, prompts as llm_prompts
    from src.llm.models import (
        PHASE1_SPLIT, PHASE2_REVIEW, PHASE3_OPTIONS, IMAGE_GEN,
        CHAT_MODELS, IMAGE_MODELS, split_catalogue,
    )
    from src.diagrams import renderer as diagram_renderer
    from src.diagrams import cartoon as cartoon_mod
    from src.export.markdown import compile_brief
    from src.export import autosave    # No return needed — all names above are auto-exported via body assignments

    return (
        CHAT_MODELS,
        DiagramOption,
        IMAGE_GEN,
        IMAGE_MODELS,
        PHASE1_SPLIT,
        PHASE2_REVIEW,
        PHASE3_OPTIONS,
        SlideBrief,
        split_catalogue,
        cartoon_mod,
        compile_brief,
        autosave,
        diagram_renderer,
        format_option_label,
        get_option_spec,
        json,
        llm_client,
        llm_prompts,
        mo,
        os,
    )


@app.cell
def _header(mo):
    mo.md("""
    # Slide Enrichment Pipeline
    Upload a slide deck or outline and we'll enrich each slide with smart diagram options —
    producing a clear, exportable brief for any slide maker.
    """)
    return


@app.cell
def _phase0_header(mo):
    mo.md("""
    ## Setup
    """)
    return


@app.cell
def _phase0_key_status(mo, os):
    _key = os.environ.get("OPENROUTER_API_KEY", "")
    mo.callout(
        mo.md("✅ API key loaded" if _key else "❌ `OPENROUTER_API_KEY` not set — add it to `.env` and restart"),
        kind="success" if _key else "danger",
    )
    return


@app.cell
def _session_epoch_state(mo):
    # Bumped by "Clear all" so Phase 0 / upload widgets rebuild fresh (empty).
    get_epoch, set_epoch = mo.state(0)
    return get_epoch, set_epoch


@app.cell
def _clear_all(mo):
    clear_all_btn = mo.ui.run_button(label="🗑 Clear all / New deck", kind="danger")
    clear_all_btn
    return (clear_all_btn,)


@app.cell
def _clear_all_handler(
    SETTINGS_DEFAULTS,
    clear_all_btn,
    set_briefs,
    set_confirmed,
    set_epoch,
    set_images,
    set_reviewed,
    set_seed_sig,
    set_settings,
    set_slides,
):
    # Button-referencing handler (no mo.stop): full reset only on an actual click.
    if clear_all_btn.value:
        set_slides([])
        set_seed_sig(None)
        set_briefs([])
        set_images({})
        set_confirmed([])
        set_reviewed([])
        set_settings(dict(SETTINGS_DEFAULTS))
        set_epoch(lambda v: v + 1)  # rebuild Phase 0 / upload widgets fresh
    return


@app.cell
def _models_catalogue(
    IMAGE_GEN,
    PHASE2_REVIEW,
    PHASE3_OPTIONS,
    llm_client,
    mo,
    split_catalogue,
):
    # Live OpenRouter catalogue (cached); falls back to the curated lists on
    # failure. Every model dropdown selects from chat_models / image_models.
    _raw = llm_client.list_models()
    chat_models, image_models = split_catalogue(_raw)
    # Guarantee the configured defaults are always selectable.
    for _d in (PHASE3_OPTIONS, PHASE2_REVIEW):
        if _d not in chat_models:
            chat_models = [_d] + chat_models
    if IMAGE_GEN not in image_models:
        image_models = [IMAGE_GEN] + image_models
    mo.md(
        f"_{len(_raw)} models loaded from OpenRouter._" if _raw
        else "_Using built-in model list (OpenRouter catalogue unavailable)._"
    )
    return chat_models, image_models


@app.cell
def _phase0_controls(
    IMAGE_GEN,
    PHASE2_REVIEW,
    PHASE3_OPTIONS,
    chat_models,
    get_epoch,
    image_models,
    mo,
):
    get_epoch()  # depend on the session epoch so "Clear all" rebuilds these widgets

    project_name_input = mo.ui.text(
        label="Project name",
        placeholder="e.g. Series A pitch",
        full_width=True,
    )
    context_input = mo.ui.text_area(
        label="Deck context (who, what, why)",
        placeholder="e.g. A 10-slide pitch for Series A investors explaining our B2B SaaS product",
        rows=3,
        full_width=True,
    )
    target_input = mo.ui.dropdown(
        label="Target audience",
        options=["experts", "generalists", "laypeople", "children (ELI5)"],
        value="generalists",
    )
    content_mode_input = mo.ui.dropdown(
        label="Content approach",
        options=["keep", "amend", "rewrite"],
        value="keep",
    )
    format_mode_input = mo.ui.dropdown(
        label="Slide format",
        options=["Minimal Text", "Quick Read", "Self Explanatory"],
        value="Quick Read",
    )
    aspect_ratio_input = mo.ui.dropdown(
        label="Slide ratio",
        options=["16:9", "4:3"],
        value="16:9",
    )
    review_model_input = mo.ui.dropdown(
        label="Review model (Phase 2)",
        options=chat_models,
        value=PHASE2_REVIEW,
        searchable=True,
    )
    options_model_input = mo.ui.dropdown(
        label="Options model (Phase 3 default)",
        options=chat_models,
        value=PHASE3_OPTIONS,
        searchable=True,
    )
    image_model_input = mo.ui.dropdown(
        label="Image model (Cartoon default)",
        options=image_models,
        value=IMAGE_GEN,
        searchable=True,
    )

    _advanced = mo.accordion({
        "⚙ Advanced: Model configuration": mo.vstack([
            mo.hstack([review_model_input, options_model_input, image_model_input], gap=1),
        ])
    })

    mo.vstack([
        project_name_input,
        context_input,
        mo.hstack([target_input, content_mode_input, format_mode_input, aspect_ratio_input], gap=1),
        _advanced,
    ])
    return (
        aspect_ratio_input,
        content_mode_input,
        context_input,
        format_mode_input,
        image_model_input,
        options_model_input,
        project_name_input,
        review_model_input,
        target_input,
    )


@app.cell
def _phase0_apply(mo):
    apply_settings_btn = mo.ui.run_button(label="✓ Apply settings")
    apply_settings_btn
    return (apply_settings_btn,)


@app.cell
def _phase0_dirty(
    aspect_ratio_input,
    content_mode_input,
    context_input,
    format_mode_input,
    get_settings,
    image_model_input,
    mo,
    options_model_input,
    project_name_input,
    review_model_input,
    target_input,
):
    # Compare the live widgets to the applied settings so the user knows when a
    # change hasn't taken effect yet (nothing downstream re-runs until Apply).
    _applied = get_settings()
    _current = {
        "project_name": project_name_input.value or "",
        "context": context_input.value or "",
        "target": target_input.value,
        "content_mode": content_mode_input.value,
        "format_mode": format_mode_input.value,
        "aspect_ratio": aspect_ratio_input.value,
        "review_model": review_model_input.value,
        "options_model": options_model_input.value,
        "image_model": image_model_input.value,
    }
    (
        mo.callout(
            mo.md("⚠️ Unsaved setting changes — click **Apply settings** to use them."),
            kind="warn",
        )
        if _current != _applied
        else mo.md("")
    )


@app.cell
def _phase0_settings_state(IMAGE_GEN, PHASE2_REVIEW, PHASE3_OPTIONS, mo):
    # Settings live in state and only change on an explicit "Apply settings" click,
    # so editing a dropdown can't cascade a full deck regeneration / OpenRouter
    # calls. Defaults are seeded so the pipeline works before the first click.
    SETTINGS_DEFAULTS = {
        "project_name": "",
        "context": "",
        "target": "generalists",
        "content_mode": "keep",
        "format_mode": "Quick Read",
        "aspect_ratio": "16:9",
        "review_model": PHASE2_REVIEW,
        "options_model": PHASE3_OPTIONS,
        "image_model": IMAGE_GEN,
    }
    get_settings, set_settings = mo.state(dict(SETTINGS_DEFAULTS))
    return SETTINGS_DEFAULTS, get_settings, set_settings


@app.cell
def _phase0_apply_handler(
    apply_settings_btn,
    aspect_ratio_input,
    content_mode_input,
    context_input,
    format_mode_input,
    image_model_input,
    options_model_input,
    project_name_input,
    review_model_input,
    set_settings,
    target_input,
):
    # Button-referencing handler (no mo.stop): folds widget values into settings
    # state only on click, so the auto-reset is a harmless no-op.
    if apply_settings_btn.value:
        set_settings({
            "project_name": project_name_input.value or "",
            "context": context_input.value or "",
            "target": target_input.value,
            "content_mode": content_mode_input.value,
            "format_mode": format_mode_input.value,
            "aspect_ratio": aspect_ratio_input.value,
            "review_model": review_model_input.value,
            "options_model": options_model_input.value,
            "image_model": image_model_input.value,
        })
    return


@app.cell
def _phase0_values(get_settings):
    _s = get_settings()
    project_name = _s.get("project_name", "")
    ctx = _s["context"] or "General presentation"
    target = _s["target"]
    content_mode = _s["content_mode"]
    format_mode = _s["format_mode"]
    aspect_ratio = _s.get("aspect_ratio", "16:9")
    review_model = _s["review_model"]
    options_model = _s["options_model"]
    image_model = _s["image_model"]
    return (
        aspect_ratio,
        content_mode,
        ctx,
        format_mode,
        image_model,
        options_model,
        project_name,
        review_model,
        target,
    )


@app.cell
def _phase1_header(mo):
    mo.md("""
    ---
    ## Phase 1 — Upload & Parse
    """)
    return


@app.cell
def _sample_deck():
    import pathlib
    from src.parsers import markdown as _md_parser
    from src.models import Slide as _Slide

    # Resolve relative to this source file, not the process CWD, so the
    # walkthrough loads regardless of where `marimo run` is launched.
    _path = pathlib.Path(__file__).resolve().parent / "WALKTHROUGH.md"
    try:
        WALKTHROUGH_SLIDES = _md_parser.parse(_path.read_bytes())
    except Exception:
        WALKTHROUGH_SLIDES = [_Slide(
            0, "Walkthrough unavailable",
            "WALKTHROUGH.md was not found. Upload a file to continue.",
            source_format="md",
        )]
    return (WALKTHROUGH_SLIDES,)


@app.cell
def _phase1_upload(get_epoch, mo):
    get_epoch()  # rebuild a fresh (empty) upload widget when "Clear all" is clicked

    file_upload = mo.ui.file(
        filetypes=[".pptx", ".html", ".htm", ".md", ".txt"],
        label="Upload your slide deck or outline",
    )
    use_sample_btn = mo.ui.run_button(label="Load walkthrough deck →")
    mo.vstack([
        file_upload,
        mo.md("_— or —_"),
        use_sample_btn,
    ])
    return file_upload, use_sample_btn


@app.cell
def _phase1_parse(
    PHASE1_SPLIT,
    WALKTHROUGH_SLIDES,
    content_mode,
    ctx,
    file_upload,
    format_mode,
    llm_client,
    llm_prompts,
    target,
    use_sample_btn,
):
    from src.parsers import pptx as _pptx_p, html as _html_p
    from src.parsers import markdown as _md_p, text as _txt_p

    parsed_slides: list = []
    parse_error: str = ""

    if use_sample_btn.value:
        parsed_slides = list(WALKTHROUGH_SLIDES)
    elif file_upload.value:
        _f = file_upload.value[0]
        _name: str = _f.name.lower()
        _data: bytes = _f.contents
        try:
            if _name.endswith(".pptx"):
                parsed_slides = _pptx_p.parse(_data)
            elif _name.endswith((".html", ".htm")):
                parsed_slides = _html_p.parse(_data)
            elif _name.endswith(".md"):
                parsed_slides = _md_p.parse(_data)
            else:
                def _llm_split(text: str):
                    msgs = llm_prompts.split_messages(text, ctx, target, content_mode, format_mode)
                    result = llm_client.chat_json(msgs, PHASE1_SPLIT)
                    return result.get("slides", [])
                try:
                    parsed_slides = _txt_p.parse(_data, _llm_split)
                except Exception:
                    parsed_slides = _txt_p.parse_local(_data)
        except Exception as _e:
            parse_error = f"{type(_e).__name__}: {_e}"
    return parse_error, parsed_slides


@app.cell
def _phase1_slide_state(mo):
    # Working slide list (list of dicts) — the editable source of truth for Phase 1.
    # Kept in mo.state so add/delete/reorder survive re-runs (and feed save/load).
    get_slides, set_slides = mo.state([])
    get_seed_sig, set_seed_sig = mo.state(None)
    return get_seed_sig, get_slides, set_seed_sig, set_slides


@app.cell
def _phase1_seed(get_seed_sig, parsed_slides: list, set_seed_sig, set_slides):
    import hashlib
    import json as _json

    # Re-seed the working list only when the parsed *content* actually changes,
    # so unrelated re-parses (e.g. changing the audience dropdown) don't wipe edits.
    _payload = [
        {"title": s.title, "content": s.content, "notes": s.notes, "source_format": s.source_format}
        for s in parsed_slides
    ]
    _sig = hashlib.md5(_json.dumps(_payload, sort_keys=True).encode()).hexdigest()
    # Only seed from a non-empty parse, so an empty re-parse can't clobber a
    # loaded project (load sets slides directly without touching parsed_slides).
    if _payload and _sig != get_seed_sig():
        set_slides(_payload)
        set_seed_sig(_sig)
    return


@app.cell
def _phase1_edit_ui(get_slides, mo, parse_error: str):
    _slides = get_slides()

    mo.stop(
        not _slides and not parse_error,
        mo.callout(mo.md("Upload a file or load the walkthrough deck to begin."), kind="info"),
    )
    if parse_error:
        mo.stop(True, mo.callout(mo.md(f"**Parse error:** {parse_error}"), kind="danger"))

    slide_editors = mo.ui.array([
        mo.ui.dictionary({
            "title": mo.ui.text(value=s.get("title", ""), label="Title", full_width=True),
            "content": mo.ui.text_area(value=s.get("content", ""), label="Content", rows=4, full_width=True),
            "notes": mo.ui.text(value=s.get("notes", ""), label="Notes (optional)", full_width=True),
        })
        for s in _slides
    ])
    del_btns = mo.ui.array([mo.ui.run_button(label="✕ Delete") for _ in _slides])
    up_btns = mo.ui.array([mo.ui.run_button(label="↑ Up") for _ in _slides])
    down_btns = mo.ui.array([mo.ui.run_button(label="↓ Down") for _ in _slides])
    add_btn = mo.ui.run_button(label="＋ Add blank slide")

    _items = {}
    for _i, _s in enumerate(_slides):
        _items[f"Slide {_i + 1}: {_s.get('title', '') or 'Untitled'}"] = mo.vstack([
            slide_editors[_i],
            mo.hstack([up_btns[_i], down_btns[_i], del_btns[_i]], justify="start", gap=0.5),
        ])

    mo.vstack([
        mo.md(f"**{len(_slides)} slide(s)** — edit text, reorder, add or delete, then confirm."),
        mo.accordion(_items),
        add_btn,
    ])
    return add_btn, del_btns, down_btns, slide_editors, up_btns


@app.cell
def _phase1_structural(
    add_btn,
    del_btns,
    down_btns,
    get_slides,
    set_slides,
    slide_editors,
    up_btns,
):
    # Fold current text edits back into the list, then apply at most one structural
    # action. set_slides re-renders the editors (self-loops disabled, so no cycle).
    _cur = [dict(_d) for _d in get_slides()]
    for _i, _e in enumerate(slide_editors.value):
        if _i < len(_cur):
            _cur[_i].update(_e)

    _changed = False
    for _i, _b in enumerate(del_btns):
        if _b.value and _i < len(_cur):
            _cur.pop(_i)
            _changed = True
            break
    if not _changed:
        for _i, _b in enumerate(up_btns):
            if _b.value and 0 < _i < len(_cur):
                _cur[_i - 1], _cur[_i] = _cur[_i], _cur[_i - 1]
                _changed = True
                break
    if not _changed:
        for _i, _b in enumerate(down_btns):
            if _b.value and _i < len(_cur) - 1:
                _cur[_i + 1], _cur[_i] = _cur[_i], _cur[_i + 1]
                _changed = True
                break
    if not _changed and add_btn.value:
        _cur.append({"title": "New slide", "content": "", "notes": "", "source_format": "manual"})
        _changed = True

    if _changed:
        set_slides(_cur)
    return


@app.cell
def _phase1_confirm_btn(mo):
    confirm_slides_btn = mo.ui.run_button(label="Confirm slides ✓")
    confirm_slides_btn
    return (confirm_slides_btn,)


@app.cell
def _phase1_confirm_state(mo):
    # Confirmation lives in state so it survives the run_button's auto-reset.
    # Gating the pipeline directly on the transient button + mo.stop lets the
    # reset cycle cancel the already-scheduled Phase 1.5 rewrite (mo.stop drops
    # descendants), which is why confirm appeared to do nothing.
    get_confirmed, set_confirmed = mo.state([])
    return get_confirmed, set_confirmed


@app.cell
def _phase1_confirm_handler(
    confirm_slides_btn,
    get_slides,
    set_confirmed,
    slide_editors,
):
    # Button-referencing handler — runs on click AND on the auto-reset. It must
    # NOT call mo.stop (that would cancel descendants on reset) and only writes
    # state when actually clicked, so the reset leaves confirmation intact.
    if confirm_slides_btn.value:
        from src.models import Slide as _Slide2
        # Fold the latest text edits into the working list at confirm time.
        _cur = [dict(_d) for _d in get_slides()]
        for _i, _e in enumerate(slide_editors.value):
            if _i < len(_cur):
                _cur[_i].update(_e)
        set_confirmed([
            _Slide2(
                index=_i,
                title=_row.get("title", f"Slide {_i+1}"),
                content=_row.get("content", ""),
                notes=_row.get("notes", ""),
                source_format=_row.get("source_format", ""),
            )
            for _i, _row in enumerate(_cur)
        ])
    return


@app.cell
def _phase1_confirmed_slides(get_confirmed):
    # Plain value read (no mo.stop) so downstream cells always see the confirmed
    # list; Phase 1.5/2 do their own gating on it.
    confirmed_slides = get_confirmed()
    return (confirmed_slides,)


@app.cell
def _phase1_confirm_status(confirmed_slides, mo):
    mo.stop(
        not confirmed_slides,
        mo.md("_Review the slides above, then press **Confirm slides** to proceed._"),
    )
    mo.callout(mo.md(f"✅ {len(confirmed_slides)} slides confirmed."), kind="success")


@app.cell
def _phase15_rewrite(
    confirmed_slides: list,
    content_mode,
    ctx,
    format_mode,
    llm_client,
    llm_prompts,
    mo,
    review_model,
    target,
):
    rewrite_raw: dict = {}
    rewrite_error: str = ""

    # Only amend/rewrite modes transform content; "keep" skips the call. Use a
    # conditional (not mo.stop) so this cell always completes — mo.stop here
    # would drop the defs of descendants (effective_slides → Phase 2 review).
    if confirmed_slides and content_mode != "keep":
        with mo.status.spinner(f"Applying '{content_mode}' rewrite to slide content…"):
            try:
                _msgs = llm_prompts.rewrite_messages(confirmed_slides, ctx, target, content_mode, format_mode)
                rewrite_raw = llm_client.chat_json(_msgs, review_model)
            except Exception as _e:
                rewrite_error = f"{type(_e).__name__}: {_e}"
    return rewrite_error, rewrite_raw


@app.cell
def _phase15_display(
    confirmed_slides: list,
    content_mode,
    mo,
    rewrite_error: str,
    rewrite_raw: dict,
):
    # Always define rewrite_toggles (consumed by _phase15_effective). Use
    # conditionals, not mo.stop, so this cell never drops descendants' defs.
    rewrite_toggles = mo.ui.array([])

    if content_mode == "keep" or (not rewrite_raw and not rewrite_error):
        _out = mo.md("")
    elif rewrite_error:
        _out = mo.callout(
            mo.md(f"**Rewrite failed (keeping originals):** {rewrite_error}"), kind="danger"
        )
    else:
        _items = rewrite_raw.get("slides", [])
        _map = {it.get("index", _i): it for _i, it in enumerate(_items)}

        rewrite_toggles = mo.ui.array([
            mo.ui.switch(label="Use rewritten version", value=True)
            for _ in confirmed_slides
        ])

        _cards = []
        for _i, _s in enumerate(confirmed_slides):
            _rw = _map.get(_i, {})
            _cards.append(mo.callout(
                mo.vstack([
                    mo.md(f"**Slide {_i + 1}: {_s.title}**"),
                    mo.hstack([
                        mo.vstack([mo.md("**Original**"), mo.md(_s.content or "_empty_")]),
                        mo.vstack([mo.md("**Rewritten**"), mo.md(_rw.get("content", "_(no rewrite returned)_"))]),
                    ], gap=1, widths="equal"),
                    rewrite_toggles[_i],
                ]),
                kind="neutral",
            ))

        _out = mo.vstack([
            mo.md(f"## Phase 1.5 — Content Rewrite ({content_mode})"),
            mo.md("Compare original vs rewritten and accept or reject each, then continue to review."),
            *_cards,
        ])

    _out
    return (rewrite_toggles,)


@app.cell
def _phase15_effective(
    confirmed_slides: list,
    content_mode,
    rewrite_raw: dict,
    rewrite_toggles,
):
    import dataclasses as _dc

    if content_mode == "keep":
        effective_slides = list(confirmed_slides)
    else:
        _items = rewrite_raw.get("slides", [])
        _map = {it.get("index", _i): it for _i, it in enumerate(_items)}
        _accepts = rewrite_toggles.value
        effective_slides = []
        for _i, _s in enumerate(confirmed_slides):
            _accept = _accepts[_i] if _i < len(_accepts) else False
            _rw = _map.get(_i)
            if _accept and _rw:
                effective_slides.append(_dc.replace(
                    _s, title=_rw.get("title", _s.title), content=_rw.get("content", _s.content)
                ))
            else:
                effective_slides.append(_s)
    return (effective_slides,)


@app.cell
def _phase2_header(mo):
    mo.md("""
    ---
    ## Phase 2 — Flow Review
    """)
    return


@app.cell
def _phase2_review(
    content_mode,
    ctx,
    effective_slides,
    format_mode,
    llm_client,
    llm_prompts,
    mo,
    review_model,
    target,
):
    review_raw: dict = {}
    review_error: str = ""

    # Conditional, not mo.stop: review_raw/review_error feed downstream cells.
    if effective_slides:
        with mo.status.spinner("Reviewing deck flow with AI…"):
            try:
                _msgs = llm_prompts.review_messages(effective_slides, ctx, target, content_mode, format_mode)
                review_raw = llm_client.chat_json(_msgs, review_model)
            except Exception as _e:
                review_error = f"{type(_e).__name__}: {_e}"
    return review_error, review_raw


@app.cell
def _phase2_display(mo, review_error: str, review_raw: dict):
    # Always define per_slide / suggestion_toggles / split_toggles (consumed
    # downstream); use conditionals, not mo.stop, so descendants' defs survive.
    suggestion_toggles = mo.ui.array([])
    split_toggles = mo.ui.array([])
    per_slide: list = []

    if not review_raw and not review_error:
        _out = mo.md("")
    elif review_error:
        _out = mo.callout(mo.md(f"**Review failed:** {review_error}"), kind="danger")
    else:
        _score = review_raw.get("audience_fit_score", "?")
        _overall = review_raw.get("overall_feedback", "")
        per_slide = review_raw.get("per_slide", [])

        suggestion_toggles = mo.ui.array([
            mo.ui.switch(label="Accept this suggestion", value=False)
            for _ in per_slide
        ])
        split_toggles = mo.ui.array([
            mo.ui.switch(label="➕ Split this slide into two", value=False)
            for _ in per_slide
        ])

        def _is_split(s):
            return bool(s.get("split")) or "split" in (s.get("suggestion", "").lower())

        _cards = []
        for _i, _s in enumerate(per_slide):
            _priority = _s.get("priority", "medium")
            _kind = {"high": "danger", "medium": "warn", "low": "info"}.get(_priority, "info")
            _rows = [
                mo.md(f"**Slide {_s.get('index', 0) + 1}** [{_priority.upper()}]: {_s.get('issue', '')}"),
                mo.md(f"_Suggestion:_ {_s.get('suggestion', '')}"),
                suggestion_toggles[_i],
            ]
            if _is_split(_s):
                _rows.append(split_toggles[_i])
            _cards.append(mo.callout(mo.vstack(_rows), kind=_kind))

        _out = mo.vstack([
            mo.md(f"### Overall feedback  ·  Audience fit: {_score}/10"),
            mo.md(_overall),
            mo.md("### Per-slide suggestions") if _cards else mo.Html(""),
            *_cards,
        ])

    _out
    return per_slide, split_toggles, suggestion_toggles


@app.cell
def _phase2_proceed_btn(mo, review_raw: dict):
    # Always define proceed_btn (consumed by the apply handler); only display it
    # once a review exists — a mo.stop here would drop the button's def.
    proceed_btn = mo.ui.run_button(label="Proceed to enrichment →")
    proceed_btn if review_raw else mo.md("")
    return (proceed_btn,)


@app.cell
def _phase2_reviewed_state(mo):
    # Like confirmation, the proceed step lives in state so it survives the
    # run_button's auto-reset (which would otherwise cancel Phase 3 generation).
    get_reviewed, set_reviewed = mo.state([])
    return get_reviewed, set_reviewed


@app.cell
def _phase2_apply_handler(
    content_mode,
    ctx,
    effective_slides,
    format_mode,
    llm_client,
    llm_prompts,
    mo,
    per_slide: list,
    proceed_btn,
    review_model,
    set_reviewed,
    split_toggles,
    suggestion_toggles,
    target,
):
    # Button-referencing handler — no mo.stop, writes state only on actual click.
    if proceed_btn.value:
        import dataclasses as _dataclasses
        from src.models import Slide as _Slide

        _slides_work = [_dataclasses.replace(s) for s in effective_slides]
        _accepted = suggestion_toggles.value
        _splits = split_toggles.value
        # Apply accepted textual suggestions as notes (by original slide index).
        for _i, _suggestion in enumerate(per_slide):
            if _i < len(_accepted) and _accepted[_i]:
                _idx = _suggestion.get("index", -1)
                if 0 <= _idx < len(_slides_work):
                    _note = f"[Review suggestion] {_suggestion.get('suggestion', '')}"
                    _slides_work[_idx].notes = (
                        (_slides_work[_idx].notes + "\n" if _slides_work[_idx].notes else "")
                        + _note
                    )

        # Slides flagged for splitting (deduped so a slide is split at most once).
        _split_idxs = {
            per_slide[_i].get("index", -1)
            for _i in range(len(per_slide))
            if _i < len(_splits) and _splits[_i]
        }

        _out = []
        for _s in _slides_work:
            if _s.index in _split_idxs:
                try:
                    with mo.status.spinner(f"Splitting slide {_s.index + 1} into two…"):
                        _raw = llm_client.chat_json(
                            llm_prompts.split_slide_messages(_s, ctx, target, content_mode, format_mode),
                            review_model,
                        )
                    _parts = (_raw.get("slides") or [])[:2]
                except Exception:
                    _parts = []
                if len(_parts) == 2:
                    _out.append(_dataclasses.replace(
                        _s, title=_parts[0].get("title", _s.title),
                        content=_parts[0].get("content", _s.content)))
                    _out.append(_Slide(
                        index=0, title=_parts[1].get("title", _s.title + " (cont.)"),
                        content=_parts[1].get("content", ""), notes="",
                        source_format=_s.source_format))
                else:
                    _out.append(_s)  # split failed → keep the original
            else:
                _out.append(_s)

        # Re-index 0..n-1 so Phase 3 (keyed by slide.index) stays consistent.
        for _k, _s in enumerate(_out):
            _s.index = _k
        set_reviewed(_out)
    return


@app.cell
def _phase2_reviewed_value(get_reviewed):
    # Plain value read (no mo.stop) so Phase 3 always sees the reviewed list.
    reviewed_slides = get_reviewed()
    return (reviewed_slides,)


@app.cell
def _phase2_apply_status(mo, reviewed_slides):
    mo.stop(
        not reviewed_slides,
        mo.md("_Review suggestions above, then press **Proceed**._"),
    )
    mo.callout(mo.md("✅ Proceeding to per-slide enrichment."), kind="success")


@app.cell
def _phase3_header(mo):
    mo.md("""
    ---
    ## Phase 3 — Per-Slide Enrichment
    """)
    return


@app.cell
def _phase3_options_helper(DiagramOption, json):
    # Shared raw-options → [DiagramOption] conversion (used by full-deck gen and
    # per-slide regenerate). chart specs arrive as nested dicts; others as strings.
    def opts_from_raw(opts_raw):
        options = []
        for j, o in enumerate((opts_raw or [])[:3]):
            _spec_raw = o.get("spec", "")
            _spec = json.dumps(_spec_raw, indent=2) if isinstance(_spec_raw, dict) else str(_spec_raw)
            options.append(DiagramOption(
                type=o.get("type", "graph"),
                label=o.get("label", f"Option {j+1}"),
                description=o.get("description", ""),
                spec=_spec,
                image_prompt=o.get("image_prompt", ""),
            ))
        return options

    return (opts_from_raw,)


@app.cell
def _phase3_briefs_state(mo):
    # Phase 3 briefs live in state so per-slide regenerate replaces one entry
    # without re-running the whole deck (and so save/load can re-seed them).
    get_briefs, set_briefs = mo.state([])
    return get_briefs, set_briefs


@app.cell
def _phase3_generate(SlideBrief, get_briefs, reviewed_slides: list, set_briefs):
    # Per-slide generation: seed one empty-option brief per reviewed slide — no
    # LLM call here. Each slide is generated on demand via its own button, which
    # keeps API spend and cell-output size proportional to what the user asks for.
    # Only seed when the brief set doesn't match the current slides, so we never
    # clobber already-generated options or a loaded project.
    gen_error: str = ""
    if reviewed_slides:
        _have = [b.slide.index for b in get_briefs()]
        _want = [s.index for s in reviewed_slides]
        if _have != _want:
            set_briefs([SlideBrief(slide=_s, options=[]) for _s in reviewed_slides])
    return (gen_error,)


@app.cell
def _phase3_briefs_value(get_briefs):
    # Convenience alias so downstream cells read a plain list.
    all_briefs = get_briefs()
    return (all_briefs,)


@app.cell
def _phase3_widgets(
    all_briefs,
    chat_models,
    format_option_label,
    gen_error: str,
    get_option_spec,
    image_model,
    image_models,
    mo,
    options_model,
):
    """Create all Phase 3 widgets. .value must be read in a separate cell."""
    _OPT_TYPES = ["graph", "chart", "diagram", "cartoon", "layout", "combo"]

    option_radios = mo.ui.array([])
    refined_texts = mo.ui.array([])
    cartoon_prompts = mo.ui.array([])
    generate_image_btns = mo.ui.array([])
    label_lists: list = []
    spec_editors = mo.ui.array([])
    steer_texts = mo.ui.array([])
    regen_btns = mo.ui.array([])
    generate_opt_btns = mo.ui.array([])
    slide_opt_models = mo.ui.array([])
    slide_img_models = mo.ui.array([])
    opt_type_selectors = mo.ui.array([])
    opt_regen_btns = mo.ui.array([])

    mo.stop(not all_briefs and not gen_error)

    if gen_error:
        mo.stop(True, mo.callout(mo.md(f"**Option generation failed:** {gen_error}"), kind="danger"))

    label_lists = [
        [format_option_label(o) for o in brief.options]
        for brief in all_briefs
    ]

    def _initial_label(brief, labels):
        # Honour a previously stored selection (set by regenerate / load); else first.
        if brief.selected_index is not None and 0 <= brief.selected_index < len(brief.options):
            return format_option_label(brief.options[brief.selected_index])
        return labels[0] if labels else None

    option_radios = mo.ui.array([
        mo.ui.radio(
            options=label_lists[_k],
            value=_initial_label(brief, label_lists[_k]),
            label="Select approach",
        )
        for _k, brief in enumerate(all_briefs)
    ])

    refined_texts = mo.ui.array([
        mo.ui.text_area(
            value=(brief.refined_description
                   or (brief.options[0].description if brief.options else "")),
            label="Refined brief (edit or leave as-is)",
            rows=3,
            full_width=True,
        )
        for brief in all_briefs
    ])

    cartoon_prompts = mo.ui.array([
        mo.ui.text_area(
            value=next((o.image_prompt for o in brief.options if o.type.lower() == "cartoon"), ""),
            label="Image generation prompt (editable)",
            rows=3,
            full_width=True,
        )
        for brief in all_briefs
    ])

    generate_image_btns = mo.ui.array([
        mo.ui.run_button(label="Generate cartoon image")
        for _ in all_briefs
    ])

    spec_editors = mo.ui.array([
        mo.ui.array([
            mo.ui.text_area(
                value=get_option_spec(opt),
                label=f"Edit spec — {format_option_label(opt)}",
                rows=5,
                full_width=True,
            )
            for opt in brief.options
        ])
        for brief in all_briefs
    ])

    steer_texts = mo.ui.array([
        mo.ui.text(
            value="",
            placeholder="e.g. use a timeline / make it more visual",
            label="Steer regeneration (optional)",
            full_width=True,
        )
        for _ in all_briefs
    ])

    regen_btns = mo.ui.array([
        mo.ui.run_button(label="↻ Regenerate options")
        for _ in all_briefs
    ])

    generate_opt_btns = mo.ui.array([
        mo.ui.run_button(label="✨ Generate options")
        for _ in all_briefs
    ])

    # Per-slide model overrides (default to the configured model; guard the value
    # against a stale model id that isn't in the current catalogue).
    slide_opt_models = mo.ui.array([
        mo.ui.dropdown(
            options=chat_models,
            value=(brief.options_model if brief.options_model in chat_models else options_model),
            label="Options model (this slide)",
            searchable=True,
        )
        for brief in all_briefs
    ])
    slide_img_models = mo.ui.array([
        mo.ui.dropdown(
            options=image_models,
            value=(brief.image_model if brief.image_model in image_models else image_model),
            label="Image model (this slide)",
            searchable=True,
        )
        for brief in all_briefs
    ])

    # Per-option type selector + single-option regenerate (nested, like spec_editors).
    opt_type_selectors = mo.ui.array([
        mo.ui.array([
            mo.ui.dropdown(
                options=_OPT_TYPES,
                value=(opt.type.lower() if opt.type.lower() in _OPT_TYPES else "graph"),
                label="Type",
            )
            for opt in brief.options
        ])
        for brief in all_briefs
    ])
    opt_regen_btns = mo.ui.array([
        mo.ui.array([
            mo.ui.run_button(label="↻ Regenerate this option")
            for _ in brief.options
        ])
        for brief in all_briefs
    ])
    return (
        cartoon_prompts,
        generate_image_btns,
        generate_opt_btns,
        label_lists,
        opt_regen_btns,
        opt_type_selectors,
        option_radios,
        refined_texts,
        regen_btns,
        slide_img_models,
        slide_opt_models,
        spec_editors,
        steer_texts,
    )


@app.cell
def _finalize_helper(SlideBrief, format_option_label):
    import dataclasses as _dcf

    def finalize_briefs(briefs, label_lists, option_radios, refined_texts,
                        cartoon_prompts, spec_editors, images,
                        slide_opt_models=None, slide_img_models=None):
        """Fold live widget values (selection, refined text, edited specs, cartoon
        prompt, generated image, per-slide models) back into a list of SlideBriefs.
        Single source of truth reused by regenerate, export, and save."""
        def _wval(arr, i, fallback):
            return arr.value[i] if (arr is not None and arr.value and i < len(arr.value)
                                    and arr.value[i]) else fallback

        out = []
        for i, b in enumerate(briefs):
            labels = label_lists[i] if i < len(label_lists) else []
            sel_label = (
                option_radios.value[i]
                if (option_radios.value and i < len(option_radios.value))
                else (labels[0] if labels else None)
            )
            sel_opt = next((o for o in b.options if format_option_label(o) == sel_label), None)
            sel_idx = b.options.index(sel_opt) if (sel_opt in b.options) else None

            updated = []
            for j, opt in enumerate(b.options):
                edited = (
                    spec_editors.value[i][j]
                    if (spec_editors.value and i < len(spec_editors.value)
                        and j < len(spec_editors.value[i]))
                    else None
                )
                if opt.type.lower() == "cartoon":
                    newp = (
                        cartoon_prompts.value[i]
                        if (cartoon_prompts.value and i < len(cartoon_prompts.value))
                        else opt.image_prompt
                    )
                    updated.append(_dcf.replace(opt, image_prompt=newp))
                elif edited is not None:
                    updated.append(_dcf.replace(opt, spec=edited))
                else:
                    updated.append(opt)

            refined = (
                refined_texts.value[i]
                if (refined_texts.value and i < len(refined_texts.value))
                else ""
            )
            out.append(SlideBrief(
                slide=b.slide, options=updated, selected_index=sel_idx,
                refined_description=refined, image_data=images.get(b.slide.index, ""),
                options_model=_wval(slide_opt_models, i, b.options_model),
                image_model=_wval(slide_img_models, i, b.image_model),
            ))
        return out

    return (finalize_briefs,)


@app.cell
def _phase3_regen(
    aspect_ratio,
    cartoon_prompts,
    content_mode,
    ctx,
    finalize_briefs,
    format_mode,
    get_briefs,
    get_images,
    label_lists: list,
    llm_client,
    llm_prompts,
    mo,
    option_radios,
    options_model,
    opts_from_raw,
    refined_texts,
    regen_btns,
    set_briefs,
    set_last_gen,
    slide_img_models,
    slide_opt_models,
    spec_editors,
    steer_texts,
    target,
):
    import dataclasses as _dc

    _briefs = get_briefs()
    mo.stop(not _briefs)

    # Act on the first slide whose regenerate button was clicked.
    _idx = next((i for i, b in enumerate(regen_btns) if b.value), None)
    mo.stop(_idx is None)

    _slide = _briefs[_idx].slide
    _steer = steer_texts.value[_idx] if _idx < len(steer_texts.value) else ""
    _model = (slide_opt_models.value[_idx]
              if (slide_opt_models.value and _idx < len(slide_opt_models.value)
                  and slide_opt_models.value[_idx]) else options_model)
    _err = ""
    with mo.status.spinner(f"Regenerating options for slide {_slide.index + 1}…"):
        try:
            _raw = llm_client.chat_json(
                llm_prompts.options_messages(_slide, ctx, target, content_mode, format_mode,
                                             steer=_steer, ratio=aspect_ratio),
                _model,
            )
            # Preserve other slides' selections by folding current widget state in first.
            _folded = finalize_briefs(_briefs, label_lists, option_radios, refined_texts,
                                      cartoon_prompts, spec_editors, get_images(),
                                      slide_opt_models, slide_img_models)
            _folded[_idx] = _dc.replace(
                _folded[_idx], options=opts_from_raw(_raw.get("options", [])),
                selected_index=None, refined_description="",
            )
            set_briefs(_folded)
            set_last_gen(_idx)
        except Exception as _e:
            _err = f"{type(_e).__name__}: {_e}"

    mo.callout(mo.md(f"**Regenerate failed:** {_err}"), kind="danger") if _err else mo.Html("")
    return


@app.cell
def _phase3_generate_one(
    aspect_ratio,
    cartoon_prompts,
    content_mode,
    ctx,
    finalize_briefs,
    format_mode,
    generate_opt_btns,
    get_briefs,
    get_images,
    label_lists: list,
    llm_client,
    llm_prompts,
    mo,
    option_radios,
    options_model,
    opts_from_raw,
    refined_texts,
    set_briefs,
    set_last_gen,
    slide_img_models,
    slide_opt_models,
    spec_editors,
    steer_texts,
    target,
):
    import dataclasses as _dc

    _briefs = get_briefs()
    mo.stop(not _briefs)

    # Generate options for the first slide whose "Generate options" button was clicked.
    _idx = next((i for i, b in enumerate(generate_opt_btns) if b.value), None)
    mo.stop(_idx is None)

    _slide = _briefs[_idx].slide
    _steer = steer_texts.value[_idx] if _idx < len(steer_texts.value) else ""
    _model = (slide_opt_models.value[_idx]
              if (slide_opt_models.value and _idx < len(slide_opt_models.value)
                  and slide_opt_models.value[_idx]) else options_model)
    _err = ""
    with mo.status.spinner(f"Generating options for slide {_slide.index + 1}…"):
        try:
            _raw = llm_client.chat_json(
                llm_prompts.options_messages(_slide, ctx, target, content_mode, format_mode,
                                             steer=_steer, ratio=aspect_ratio),
                _model,
            )
            # Fold current widget state so other slides' selections survive.
            _folded = finalize_briefs(_briefs, label_lists, option_radios, refined_texts,
                                      cartoon_prompts, spec_editors, get_images(),
                                      slide_opt_models, slide_img_models)
            _folded[_idx] = _dc.replace(
                _folded[_idx], options=opts_from_raw(_raw.get("options", [])),
                selected_index=None, refined_description="",
            )
            set_briefs(_folded)
            set_last_gen(_idx)
        except Exception as _e:
            _err = f"{type(_e).__name__}: {_e}"

    mo.callout(mo.md(f"**Generation failed:** {_err}"), kind="danger") if _err else mo.Html("")
    return


@app.cell
def _phase3_regen_option(
    aspect_ratio,
    cartoon_prompts,
    content_mode,
    ctx,
    finalize_briefs,
    format_mode,
    get_briefs,
    get_images,
    label_lists: list,
    llm_client,
    llm_prompts,
    mo,
    opt_regen_btns,
    opt_type_selectors,
    option_radios,
    options_model,
    opts_from_raw,
    refined_texts,
    set_briefs,
    set_last_gen,
    slide_img_models,
    slide_opt_models,
    spec_editors,
    steer_texts,
    target,
):
    import dataclasses as _dc

    _briefs = get_briefs()
    mo.stop(not _briefs)

    # Find the first (slide i, option j) whose per-option regenerate button is set.
    _hit = next(
        ((i, j) for i, _row in enumerate(opt_regen_btns)
         for j, _b in enumerate(_row) if _b.value),
        None,
    )
    mo.stop(_hit is None)
    _i, _j = _hit

    _slide = _briefs[_i].slide
    _type = opt_type_selectors.value[_i][_j]
    _steer = steer_texts.value[_i] if _i < len(steer_texts.value) else ""
    _model = (slide_opt_models.value[_i]
              if (slide_opt_models.value and _i < len(slide_opt_models.value)
                  and slide_opt_models.value[_i]) else options_model)
    _err = ""
    with mo.status.spinner(f"Regenerating option {_j + 1} ({_type}) on slide {_slide.index + 1}…"):
        try:
            _raw = llm_client.chat_json(
                llm_prompts.option_messages_single(_slide, ctx, target, content_mode, format_mode,
                                                   _type, steer=_steer, ratio=aspect_ratio),
                _model,
            )
            _gen = opts_from_raw(_raw.get("options", []))
            if not _gen:
                raise ValueError("model returned no option")
            # Fold widget state, then swap only option j on slide i.
            _folded = finalize_briefs(_briefs, label_lists, option_radios, refined_texts,
                                      cartoon_prompts, spec_editors, get_images(),
                                      slide_opt_models, slide_img_models)
            _new_opts = list(_folded[_i].options)
            _new_opts[_j] = _gen[0]
            _folded[_i] = _dc.replace(_folded[_i], options=_new_opts)
            set_briefs(_folded)
            set_last_gen(_i)
        except Exception as _e:
            _err = f"{type(_e).__name__}: {_e}"

    mo.callout(mo.md(f"**Regenerate failed:** {_err}"), kind="danger") if _err else mo.Html("")
    return


@app.cell
def _phase3_panels(
    all_briefs,
    aspect_ratio,
    cartoon_mod,
    cartoon_prompts,
    diagram_renderer,
    format_option_label,
    generate_image_btns,
    generate_opt_btns,
    get_images,
    get_last_gen,
    label_lists: list,
    mo,
    opt_regen_btns,
    opt_type_selectors,
    option_radios,
    refined_texts,
    regen_btns,
    slide_img_models,
    slide_opt_models,
    spec_editors,
    steer_texts,
):
    """Read widget .values and render slide panels. Separate from widget creation per Marimo rules."""
    mo.stop(not all_briefs)

    _images = get_images()
    _last = get_last_gen()
    _total = len(all_briefs)

    def _build_body(_i, _brief):
        _s = _brief.slide
        _opts = _brief.options
        _labels = label_lists[_i]
        _header_md = mo.md(f"**Content:** {_s.content[:300]}{'…' if len(_s.content) > 300 else ''}")

        if not _opts:
            return mo.vstack([
                _header_md,
                mo.callout(mo.md("Press **Generate options** for three approaches."), kind="info"),
                slide_opt_models[_i],
                steer_texts[_i],
                generate_opt_btns[_i],
            ])

        # Each option in its own tab so it can be reviewed at a comfortable size.
        _keys, _tabs = [], {}
        for _j, _opt in enumerate(_opts):
            if _opt.type.lower() == "cartoon":
                _editor = mo.md("_Edit the image prompt in the **Cartoon image prompt** box below._")
            else:
                _editor = mo.accordion({"✏ Edit spec": spec_editors[_i][_j]})
            _k = format_option_label(_opt)
            if _k in _tabs:  # keep tab keys unique
                _k = f"{_k} ({_j + 1})"
            _keys.append(_k)
            _tabs[_k] = mo.vstack([
                mo.md(_opt.description),
                diagram_renderer.preview(_opt, ratio=aspect_ratio),
                _editor,
                mo.accordion({"🔄 Change type & regenerate this option": mo.vstack([
                    opt_type_selectors[_i][_j],
                    opt_regen_btns[_i][_j],
                ])}),
            ])

        _selected_label = option_radios[_i].value or (_labels[0] if _labels else "")
        _selected_opt = next((o for o in _opts if format_option_label(o) == _selected_label), None)
        _sel_idx = _opts.index(_selected_opt) if _selected_opt in _opts else 0
        _opt_tabs = mo.ui.tabs(_tabs, value=_keys[_sel_idx] if _keys else None)

        _is_cartoon = _selected_opt and _selected_opt.type.lower() == "cartoon"
        if _is_cartoon:
            _img = _images.get(_s.index, "")
            # Pass raw bytes (not the data URI) so marimo hosts it as a virtual
            # file instead of inlining base64 into this cell's output.
            _img_preview = mo.image(src=cartoon_mod.to_display_src(_img), rounded=True) if _img else mo.callout(
                mo.md("No image yet — edit the prompt and press **Generate cartoon image**."),
                kind="info",
            )
            _cartoon_section = mo.vstack([
                mo.md("**Cartoon image prompt:**"),
                cartoon_prompts[_i],
                slide_img_models[_i],
                generate_image_btns[_i],
                _img_preview,
            ])
        else:
            _cartoon_section = mo.Html("")

        _regen_section = mo.accordion({
            "↻ Regenerate this slide's options": mo.vstack([
                slide_opt_models[_i],
                steer_texts[_i],
                regen_btns[_i],
            ])
        })

        return mo.vstack([
            _header_md,
            _opt_tabs,
            mo.md("**Selected approach (exported):**"),
            option_radios[_i],
            refined_texts[_i],
            _cartoon_section,
            _regen_section,
        ])

    def _status(_i, _brief):
        if not _brief.options:
            return "○ not generated"
        _sel = option_radios[_i].value
        return f"✓ {_sel}" if _sel else "● pick an approach"

    _done = sum(1 for _b in all_briefs if _b.options)
    _panels = []
    for _i, _brief in enumerate(all_briefs):
        _s = _brief.slide
        _title = f"Slide {_i + 1} / {_total} — {_s.title}  ·  {_status(_i, _brief)}"
        _body = _build_body(_i, _brief)
        # Auto-expand + highlight the just-generated slide so it isn't missed
        # (marimo has no scroll API; the banner above names it).
        if _i == _last and _brief.options:
            _panels.append(mo.callout(
                mo.vstack([mo.md(f"### ✨ {_title}  _(just generated)_"), _body]),
                kind="success",
            ))
        else:
            _panels.append(mo.accordion({_title: _body}))
        _panels.append(mo.md("---"))  # clear break between slides

    _banner = (
        mo.callout(mo.md(f"✨ **Slide {_last + 1} just generated** — expanded below."), kind="success")
        if (_last is not None and 0 <= _last < _total and all_briefs[_last].options)
        else mo.Html("")
    )

    mo.vstack([
        mo.md(
            f"**{_done} of {_total} slides generated** — open a slide, generate options, "
            "pick an approach, then export."
        ),
        _banner,
        *_panels,
    ])
    return


@app.cell
def _phase3_image_state(mo):
    # Persistent map of {slide_index: image_data_uri}. Survives across re-runs
    # so generating a second cartoon doesn't wipe the first. Read via get_images().
    get_images, set_images = mo.state({})
    return get_images, set_images


@app.cell
def _phase3_lastgen_state(mo):
    # Index of the slide whose options were generated/regenerated most recently,
    # so the panels cell can expand + highlight it ("don't miss it happening").
    get_last_gen, set_last_gen = mo.state(None)
    return get_last_gen, set_last_gen


@app.cell
def _phase3_cartoon_images(
    all_briefs,
    cartoon_mod,
    cartoon_prompts,
    generate_image_btns,
    get_images,
    image_model,
    mo,
    set_images,
    slide_img_models,
):
    mo.stop(not all_briefs)

    _errors: list = []
    _current = dict(get_images())  # start from previously generated images
    _changed = False

    for _i, (_brief, _gen_btn, _prompt_ta) in enumerate(
        zip(all_briefs, generate_image_btns, cartoon_prompts)
    ):
        if _gen_btn.value and _prompt_ta.value:
            _imodel = (slide_img_models.value[_i]
                       if (slide_img_models.value and _i < len(slide_img_models.value)
                           and slide_img_models.value[_i]) else image_model)
            with mo.status.spinner(f"Generating image for slide {_brief.slide.index + 1}…"):
                try:
                    _current[_brief.slide.index] = cartoon_mod.generate(_prompt_ta.value, _imodel)
                    _changed = True
                except Exception as _e:
                    _errors.append(
                        f"Slide {_brief.slide.index + 1}: {type(_e).__name__}: {_e}"
                    )

    if _changed:
        set_images(_current)

    mo.callout(
        mo.md("**Image generation errors:**\n" + "\n".join(f"- {e}" for e in _errors)),
        kind="danger",
    ) if _errors else mo.Html("")
    return


@app.cell
def _phase4_header(mo):
    mo.md("""
    ---
    ## Phase 4 — Export Brief
    """)
    return


@app.cell
def _phase4_export_btn(all_briefs, mo):
    export_btn = mo.ui.run_button(label="Generate brief →")
    mo.stop(not all_briefs)
    export_btn
    return (export_btn,)


@app.cell
def _phase4_download(
    all_briefs,
    autosave,
    cartoon_prompts,
    compile_brief,
    content_mode,
    ctx,
    export_btn,
    finalize_briefs,
    format_mode,
    get_images,
    label_lists: list,
    mo,
    option_radios,
    project_name,
    refined_texts,
    slide_img_models,
    slide_opt_models,
    spec_editors,
    target,
):
    mo.stop(not export_btn.value, mo.md("_Press **Generate brief** to compile and download._"))

    _final_briefs = finalize_briefs(
        all_briefs, label_lists, option_radios, refined_texts,
        cartoon_prompts, spec_editors, get_images(),
        slide_opt_models, slide_img_models,
    )
    _md_content = compile_brief(_final_briefs, ctx, target, content_mode, format_mode)
    _fname = f"{autosave.slugify(project_name) or 'slide'}_brief.md"

    mo.vstack([
        mo.callout(mo.md("✅ Brief compiled — click below to download."), kind="success"),
        mo.download(
            data=_md_content.encode("utf-8"),
            filename=_fname,
            mimetype="text/markdown",
            label=f"Download {_fname}",
        ),
        mo.md("### Preview"),
        mo.md(_md_content),
    ])
    return


@app.cell
def _save_load_header(mo):
    mo.md("""
    ---
    ## Save / Load Project
    """)
    return


@app.cell
def _save_project(
    all_briefs,
    aspect_ratio,
    autosave,
    cartoon_prompts,
    content_mode,
    ctx,
    finalize_briefs,
    format_mode,
    get_images,
    label_lists: list,
    mo,
    option_radios,
    project_name,
    refined_texts,
    slide_img_models,
    slide_opt_models,
    spec_editors,
    target,
):
    import json as _json
    from src.models import brief_to_dict, slide_to_dict

    mo.stop(not all_briefs, mo.md("_Generate options (Phase 3) to enable saving._"))

    _final = finalize_briefs(
        all_briefs, label_lists, option_radios, refined_texts,
        cartoon_prompts, spec_editors, get_images(),
        slide_opt_models, slide_img_models,
    )
    _snapshot = {
        "version": 1,
        "settings": {
            "project_name": project_name,
            "context": ctx, "target": target,
            "content_mode": content_mode, "format_mode": format_mode,
            "aspect_ratio": aspect_ratio,
        },
        "slides": [slide_to_dict(b.slide) for b in _final],
        "briefs": [brief_to_dict(b) for b in _final],
        "images": get_images(),  # int keys become strings in JSON; restored on load
    }
    _data = _json.dumps(_snapshot, indent=2).encode("utf-8")
    _fname = f"{autosave.slugify(project_name) or 'slide'}_project.json"

    mo.vstack([
        mo.md("Save the full session (slides, selections, refined text, images) to resume later:"),
        mo.download(
            data=_data, filename=_fname,
            mimetype="application/json", label=f"💾 Save {_fname}",
        ),
    ])
    return


@app.cell
def _load_project(mo):
    project_upload = mo.ui.file(filetypes=[".json"], label="Load a saved project (.json)")
    mo.vstack([
        mo.md("Restore a previously saved project (overwrites the current session):"),
        project_upload,
    ])
    return (project_upload,)


@app.cell
def _load_apply(mo, project_upload, set_briefs, set_images, set_slides):
    import json as _json
    from src.models import brief_from_dict

    mo.stop(not project_upload.value)

    try:
        _snap = _json.loads(project_upload.value[0].contents)
        _slides = _snap.get("slides", [])
        set_slides([
            {"title": s.get("title", ""), "content": s.get("content", ""),
             "notes": s.get("notes", ""), "source_format": s.get("source_format", "")}
            for s in _slides
        ])
        set_briefs([brief_from_dict(b) for b in _snap.get("briefs", [])])
        _imgs = _snap.get("images", {}) or {}
        set_images({int(k): v for k, v in _imgs.items()})
        _settings = _snap.get("settings", {})
        _out = mo.callout(
            mo.md(
                f"✅ Loaded **{len(_slides)} slides**. "
                f"Saved settings — context: _{_settings.get('context','?')}_, "
                f"audience: _{_settings.get('target','?')}_, "
                f"content: _{_settings.get('content_mode','?')}_, "
                f"format: _{_settings.get('format_mode','?')}_ "
                "(re-select these in Setup above if they differ)."
            ),
            kind="success",
        )
    except Exception as _e:
        _out = mo.callout(mo.md(f"**Load failed:** {type(_e).__name__}: {_e}"), kind="danger")
    _out
    return


@app.cell
def _autosave(autosave, get_briefs, get_images, get_settings, get_slides, mo):
    import time as _time
    from src.models import brief_to_dict as _brief_to_dict, slide_to_dict as _slide_to_dict

    # Incremental autosave: re-runs whenever project STATE changes (not on every
    # keystroke — it reads state getters, not live widgets). Generated options
    # and images are committed to state, so the irreplaceable work is captured.
    _briefs = get_briefs()
    if _briefs:
        _slides_dump = [_slide_to_dict(b.slide) for b in _briefs]
        _briefs_dump = [_brief_to_dict(b) for b in _briefs]
    else:
        _slides_dump = list(get_slides())  # Phase 1 working list (dicts)
        _briefs_dump = []

    if not _slides_dump and not _briefs_dump:
        _out = mo.md("_Autosave will start once you have slides._")
    else:
        _s = get_settings()
        _snap = {
            "version": 1,
            "settings": {
                "project_name": _s.get("project_name", ""),
                "context": _s.get("context", ""), "target": _s.get("target", ""),
                "content_mode": _s.get("content_mode", ""), "format_mode": _s.get("format_mode", ""),
                "aspect_ratio": _s.get("aspect_ratio", "16:9"),
            },
            "slides": _slides_dump,
            "briefs": _briefs_dump,
            "images": get_images(),
        }
        try:
            _path = autosave.path_for(_s.get("project_name", ""))
            autosave.write_snapshot(_path, _snap)
            _out = mo.callout(
                mo.md(f"💾 Autosaved {_time.strftime('%H:%M:%S')} → `{_path}`"), kind="success"
            )
        except Exception as _e:
            _out = mo.callout(mo.md(f"**Autosave failed:** {type(_e).__name__}: {_e}"), kind="warn")
    _out
    return


@app.cell
def _autosave_restore_btn(autosave, get_settings, mo):
    restore_btn = mo.ui.run_button(label="♻ Restore last autosave")
    _path = autosave.path_for(get_settings().get("project_name", ""))
    mo.vstack([
        mo.md(f"Recover the most recent autosave (`{_path}`) after a crash:"),
        restore_btn,
    ])
    return (restore_btn,)


@app.cell
def _autosave_restore(autosave, get_settings, mo, restore_btn, set_briefs, set_images, set_slides):
    _out = mo.md("")
    if restore_btn.value:
        from src.models import brief_from_dict as _brief_from_dict

        _snap = autosave.read_snapshot(autosave.path_for(get_settings().get("project_name", "")))
        if not _snap:
            _out = mo.callout(mo.md("No autosave file found to restore."), kind="warn")
        else:
            try:
                _slides = _snap.get("slides", [])
                set_slides([
                    {"title": s.get("title", ""), "content": s.get("content", ""),
                     "notes": s.get("notes", ""), "source_format": s.get("source_format", "")}
                    for s in _slides
                ])
                set_briefs([_brief_from_dict(b) for b in _snap.get("briefs", [])])
                _imgs = _snap.get("images", {}) or {}
                set_images({int(k): v for k, v in _imgs.items()})
                _out = mo.callout(
                    mo.md(f"✅ Restored autosave — **{len(_slides)} slides**."), kind="success"
                )
            except Exception as _e:
                _out = mo.callout(mo.md(f"**Restore failed:** {type(_e).__name__}: {_e}"), kind="danger")
    _out
    return


@app.cell
def _usage_footer(all_briefs, get_images, llm_client, mo, review_raw: dict):
    # Depends on phase outputs so the tally refreshes as work progresses.
    _ = (review_raw, all_briefs, get_images())
    _u = llm_client.get_usage()
    if not _u.get("calls"):
        _out = mo.Html("")
    else:
        _cost = f"${_u['cost']:.4f}" if _u.get("cost") else "n/a"
        _out = mo.callout(
            mo.md(
                f"**Session usage** · {_u['calls']} API calls · "
                f"{_u['prompt_tokens']:,} in / {_u['completion_tokens']:,} out tokens · "
                f"estimated cost {_cost}"
            ),
            kind="neutral",
        )
    _out
    return


if __name__ == "__main__":
    app.run()
