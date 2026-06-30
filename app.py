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
        CHAT_MODELS, IMAGE_MODELS,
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
def _phase0_controls(
    CHAT_MODELS,
    IMAGE_GEN,
    IMAGE_MODELS,
    PHASE2_REVIEW,
    PHASE3_OPTIONS,
    get_epoch,
    mo,
):
    get_epoch()  # depend on the session epoch so "Clear all" rebuilds these widgets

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
    review_model_input = mo.ui.dropdown(
        label="Review model (Phase 2)",
        options=CHAT_MODELS,
        value=PHASE2_REVIEW,
    )
    options_model_input = mo.ui.dropdown(
        label="Options model (Phase 3)",
        options=CHAT_MODELS,
        value=PHASE3_OPTIONS,
    )
    image_model_input = mo.ui.dropdown(
        label="Image model (Cartoon)",
        options=IMAGE_MODELS,
        value=IMAGE_GEN,
    )

    _advanced = mo.accordion({
        "⚙ Advanced: Model configuration": mo.vstack([
            mo.hstack([review_model_input, options_model_input, image_model_input], gap=1),
        ])
    })

    mo.vstack([
        context_input,
        mo.hstack([target_input, content_mode_input, format_mode_input], gap=1),
        _advanced,
    ])
    return (
        content_mode_input,
        context_input,
        format_mode_input,
        image_model_input,
        options_model_input,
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
    content_mode_input,
    context_input,
    format_mode_input,
    get_settings,
    image_model_input,
    mo,
    options_model_input,
    review_model_input,
    target_input,
):
    # Compare the live widgets to the applied settings so the user knows when a
    # change hasn't taken effect yet (nothing downstream re-runs until Apply).
    _applied = get_settings()
    _current = {
        "context": context_input.value or "",
        "target": target_input.value,
        "content_mode": content_mode_input.value,
        "format_mode": format_mode_input.value,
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
        "context": "",
        "target": "generalists",
        "content_mode": "keep",
        "format_mode": "Quick Read",
        "review_model": PHASE2_REVIEW,
        "options_model": PHASE3_OPTIONS,
        "image_model": IMAGE_GEN,
    }
    get_settings, set_settings = mo.state(dict(SETTINGS_DEFAULTS))
    return SETTINGS_DEFAULTS, get_settings, set_settings


@app.cell
def _phase0_apply_handler(
    apply_settings_btn,
    content_mode_input,
    context_input,
    format_mode_input,
    image_model_input,
    options_model_input,
    review_model_input,
    set_settings,
    target_input,
):
    # Button-referencing handler (no mo.stop): folds widget values into settings
    # state only on click, so the auto-reset is a harmless no-op.
    if apply_settings_btn.value:
        set_settings({
            "context": context_input.value or "",
            "target": target_input.value,
            "content_mode": content_mode_input.value,
            "format_mode": format_mode_input.value,
            "review_model": review_model_input.value,
            "options_model": options_model_input.value,
            "image_model": image_model_input.value,
        })
    return


@app.cell
def _phase0_values(get_settings):
    _s = get_settings()
    ctx = _s["context"] or "General presentation"
    target = _s["target"]
    content_mode = _s["content_mode"]
    format_mode = _s["format_mode"]
    review_model = _s["review_model"]
    options_model = _s["options_model"]
    image_model = _s["image_model"]
    return (
        content_mode,
        ctx,
        format_mode,
        image_model,
        options_model,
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
    # Always define per_slide / suggestion_toggles (consumed downstream); use
    # conditionals, not mo.stop, so this cell never drops descendants' defs.
    suggestion_toggles = mo.ui.array([])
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

        _cards = []
        for _i, _s in enumerate(per_slide):
            _priority = _s.get("priority", "medium")
            _kind = {"high": "danger", "medium": "warn", "low": "info"}.get(_priority, "info")
            _cards.append(
                mo.callout(
                    mo.vstack([
                        mo.md(f"**Slide {_s.get('index', 0) + 1}** [{_priority.upper()}]: {_s.get('issue', '')}"),
                        mo.md(f"_Suggestion:_ {_s.get('suggestion', '')}"),
                        suggestion_toggles[_i],
                    ]),
                    kind=_kind,
                )
            )

        _out = mo.vstack([
            mo.md(f"### Overall feedback  ·  Audience fit: {_score}/10"),
            mo.md(_overall),
            mo.md("### Per-slide suggestions") if _cards else mo.Html(""),
            *_cards,
        ])

    _out
    return per_slide, suggestion_toggles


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
    effective_slides,
    per_slide: list,
    proceed_btn,
    set_reviewed,
    suggestion_toggles,
):
    # Button-referencing handler — no mo.stop, writes state only on actual click.
    if proceed_btn.value:
        import dataclasses as _dataclasses
        _slides_work = [_dataclasses.replace(s) for s in effective_slides]
        _accepted = suggestion_toggles.value
        for _i, (_suggestion, _accepted_flag) in enumerate(zip(per_slide, _accepted)):
            if _accepted_flag:
                _idx = _suggestion.get("index", -1)
                if 0 <= _idx < len(_slides_work):
                    _note = f"[Review suggestion] {_suggestion.get('suggestion', '')}"
                    _slides_work[_idx].notes = (
                        (_slides_work[_idx].notes + "\n" if _slides_work[_idx].notes else "")
                        + _note
                    )
        set_reviewed(_slides_work)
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
    format_option_label,
    gen_error: str,
    get_option_spec,
    mo,
):
    """Create all Phase 3 widgets. .value must be read in a separate cell."""
    option_radios = mo.ui.array([])
    refined_texts = mo.ui.array([])
    cartoon_prompts = mo.ui.array([])
    generate_image_btns = mo.ui.array([])
    label_lists: list = []
    spec_editors = mo.ui.array([])
    steer_texts = mo.ui.array([])
    regen_btns = mo.ui.array([])
    generate_opt_btns = mo.ui.array([])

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
    return (
        cartoon_prompts,
        generate_image_btns,
        generate_opt_btns,
        label_lists,
        option_radios,
        refined_texts,
        regen_btns,
        spec_editors,
        steer_texts,
    )


@app.cell
def _finalize_helper(SlideBrief, format_option_label):
    import dataclasses as _dcf

    def finalize_briefs(briefs, label_lists, option_radios, refined_texts,
                        cartoon_prompts, spec_editors, images):
        """Fold live widget values (selection, refined text, edited specs, cartoon
        prompt, generated image) back into a list of SlideBriefs. Single source of
        truth reused by regenerate, export, and save."""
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
            ))
        return out

    return (finalize_briefs,)


@app.cell
def _phase3_regen(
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
    _err = ""
    with mo.status.spinner(f"Regenerating options for slide {_slide.index + 1}…"):
        try:
            _raw = llm_client.chat_json(
                llm_prompts.options_messages(_slide, ctx, target, content_mode, format_mode, steer=_steer),
                options_model,
            )
            # Preserve other slides' selections by folding current widget state in first.
            _folded = finalize_briefs(_briefs, label_lists, option_radios, refined_texts,
                                      cartoon_prompts, spec_editors, get_images())
            _folded[_idx] = _dc.replace(
                _folded[_idx], options=opts_from_raw(_raw.get("options", [])),
                selected_index=None, refined_description="",
            )
            set_briefs(_folded)
        except Exception as _e:
            _err = f"{type(_e).__name__}: {_e}"

    mo.callout(mo.md(f"**Regenerate failed:** {_err}"), kind="danger") if _err else mo.Html("")
    return


@app.cell
def _phase3_generate_one(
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
    _err = ""
    with mo.status.spinner(f"Generating options for slide {_slide.index + 1}…"):
        try:
            _raw = llm_client.chat_json(
                llm_prompts.options_messages(_slide, ctx, target, content_mode, format_mode, steer=_steer),
                options_model,
            )
            # Fold current widget state so other slides' selections survive.
            _folded = finalize_briefs(_briefs, label_lists, option_radios, refined_texts,
                                      cartoon_prompts, spec_editors, get_images())
            _folded[_idx] = _dc.replace(
                _folded[_idx], options=opts_from_raw(_raw.get("options", [])),
                selected_index=None, refined_description="",
            )
            set_briefs(_folded)
        except Exception as _e:
            _err = f"{type(_e).__name__}: {_e}"

    mo.callout(mo.md(f"**Generation failed:** {_err}"), kind="danger") if _err else mo.Html("")
    return


@app.cell
def _phase3_panels(
    all_briefs,
    cartoon_mod,
    cartoon_prompts,
    diagram_renderer,
    format_option_label,
    generate_image_btns,
    generate_opt_btns,
    get_images,
    label_lists: list,
    mo,
    option_radios,
    refined_texts,
    regen_btns,
    spec_editors,
    steer_texts,
):
    """Read widget .values and render slide panels. Separate from widget creation per Marimo rules."""
    mo.stop(not all_briefs)

    _images = get_images()

    _panels = []
    _done = 0
    for _i, _brief in enumerate(all_briefs):
        _s = _brief.slide
        _opts = _brief.options
        _labels = label_lists[_i]
        _header_md = mo.md(f"**Content:** {_s.content[:300]}{'…' if len(_s.content) > 300 else ''}")

        if not _opts:
            # Not generated yet — show only the (optionally steered) generate button.
            _panel_content = mo.vstack([
                _header_md,
                mo.callout(mo.md("Generate 3 diagram options for this slide when ready."), kind="info"),
                steer_texts[_i],
                generate_opt_btns[_i],
            ])
            _panels.append(mo.accordion({f"Slide {_s.index + 1}: {_s.title}": _panel_content}))
            continue

        _done += 1
        _opt_cards = []
        for _j, _opt in enumerate(_opts):
            # Cartoon prompt is edited in the dedicated section below — don't
            # show a second editor here (single source of truth).
            if _opt.type.lower() == "cartoon":
                _editor = mo.md("_Edit the image prompt in the **Cartoon image prompt** box below._")
            else:
                _editor = mo.accordion({"✏ Edit spec": spec_editors[_i][_j]})
            _opt_cards.append(
                mo.vstack([
                    mo.md(f"**{format_option_label(_opt)}**"),
                    mo.md(_opt.description),
                    diagram_renderer.preview(_opt),
                    _editor,
                ])
            )

        _selected_label = option_radios[_i].value or (_labels[0] if _labels else "")
        _selected_opt = next((o for o in _opts if format_option_label(o) == _selected_label), None)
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
                generate_image_btns[_i],
                _img_preview,
            ])
        else:
            _cartoon_section = mo.Html("")

        _regen_section = mo.accordion({
            "↻ Not happy? Regenerate this slide's options": mo.vstack([
                steer_texts[_i],
                regen_btns[_i],
            ])
        })

        _panel_content = mo.vstack([
            _header_md,
            mo.hstack(_opt_cards, gap=1, wrap=True),
            option_radios[_i],
            refined_texts[_i],
            _cartoon_section,
            _regen_section,
        ])

        _panels.append(mo.accordion({
            f"Slide {_s.index + 1}: {_s.title}": _panel_content
        }))

    mo.vstack([
        mo.md(
            f"**{_done} of {len(all_briefs)} slides generated** — open a slide and press "
            "**Generate options**, then select an approach and export."
        ),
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
def _phase3_cartoon_images(
    all_briefs,
    cartoon_mod,
    cartoon_prompts,
    generate_image_btns,
    get_images,
    image_model,
    mo,
    set_images,
):
    mo.stop(not all_briefs)

    _errors: list = []
    _current = dict(get_images())  # start from previously generated images
    _changed = False

    for _i, (_brief, _gen_btn, _prompt_ta) in enumerate(
        zip(all_briefs, generate_image_btns, cartoon_prompts)
    ):
        if _gen_btn.value and _prompt_ta.value:
            with mo.status.spinner(f"Generating image for slide {_brief.slide.index + 1}…"):
                try:
                    _current[_brief.slide.index] = cartoon_mod.generate(_prompt_ta.value, image_model)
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
    refined_texts,
    spec_editors,
    target,
):
    mo.stop(not export_btn.value, mo.md("_Press **Generate brief** to compile and download._"))

    _final_briefs = finalize_briefs(
        all_briefs, label_lists, option_radios, refined_texts,
        cartoon_prompts, spec_editors, get_images(),
    )
    _md_content = compile_brief(_final_briefs, ctx, target, content_mode, format_mode)

    mo.vstack([
        mo.callout(mo.md("✅ Brief compiled — click below to download."), kind="success"),
        mo.download(
            data=_md_content.encode("utf-8"),
            filename="slide_brief.md",
            mimetype="text/markdown",
            label="Download slide_brief.md",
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
    cartoon_prompts,
    content_mode,
    ctx,
    finalize_briefs,
    format_mode,
    get_images,
    label_lists: list,
    mo,
    option_radios,
    refined_texts,
    spec_editors,
    target,
):
    import json as _json
    from src.models import brief_to_dict, slide_to_dict

    mo.stop(not all_briefs, mo.md("_Generate options (Phase 3) to enable saving._"))

    _final = finalize_briefs(
        all_briefs, label_lists, option_radios, refined_texts,
        cartoon_prompts, spec_editors, get_images(),
    )
    _snapshot = {
        "version": 1,
        "settings": {
            "context": ctx, "target": target,
            "content_mode": content_mode, "format_mode": format_mode,
        },
        "slides": [slide_to_dict(b.slide) for b in _final],
        "briefs": [brief_to_dict(b) for b in _final],
        "images": get_images(),  # int keys become strings in JSON; restored on load
    }
    _data = _json.dumps(_snapshot, indent=2).encode("utf-8")

    mo.vstack([
        mo.md("Save the full session (slides, selections, refined text, images) to resume later:"),
        mo.download(
            data=_data, filename="slide_project.json",
            mimetype="application/json", label="💾 Save project (.json)",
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
                "context": _s.get("context", ""), "target": _s.get("target", ""),
                "content_mode": _s.get("content_mode", ""), "format_mode": _s.get("format_mode", ""),
            },
            "slides": _slides_dump,
            "briefs": _briefs_dump,
            "images": get_images(),
        }
        try:
            _path = autosave.default_path()
            autosave.write_snapshot(_path, _snap)
            _out = mo.callout(
                mo.md(f"💾 Autosaved {_time.strftime('%H:%M:%S')} → `{_path}`"), kind="success"
            )
        except Exception as _e:
            _out = mo.callout(mo.md(f"**Autosave failed:** {type(_e).__name__}: {_e}"), kind="warn")
    _out
    return


@app.cell
def _autosave_restore_btn(autosave, mo):
    restore_btn = mo.ui.run_button(label="♻ Restore last autosave")
    mo.vstack([
        mo.md(f"Recover the most recent autosave (`{autosave.default_path()}`) after a crash:"),
        restore_btn,
    ])
    return (restore_btn,)


@app.cell
def _autosave_restore(autosave, mo, restore_btn, set_briefs, set_images, set_slides):
    _out = mo.md("")
    if restore_btn.value:
        from src.models import brief_from_dict as _brief_from_dict

        _snap = autosave.read_snapshot(autosave.default_path())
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
