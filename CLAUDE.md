# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
make install          # pip install -r requirements.txt
make frontend-install # npm install (in frontend/)
make dev              # FastAPI :8000 + Vite :5173 (hot-reload) — open http://localhost:5173
make run              # frontend-build, then FastAPI serves the SPA + /api on :8080 (single port)
make test             # pytest
make marimo           # legacy Marimo app (marimo edit app.py)
make docker-build     # multi-stage image (Node build → Python serve)
make docker-run       # docker run -p 8080:8080 --env-file .env slide-maker
```

Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` before running.

## Current architecture — Vue SPA + FastAPI

The primary app is a **Vue 3 SPA** (`frontend/`, Vite + PrimeVue + Pinia) on a **FastAPI** backend
(`server/`) that wraps the pure-Python `src/` library. The **Marimo app (`app.py`) is legacy**, kept
runnable during the transition (`make marimo`) — the section below documents it and still describes
the shared `src/` pipeline, which both front-ends use.

- **State lives in the Pinia store** (`frontend/src/stores/deck.ts`), not on the server — it is the
  single source of truth for settings, slides, briefs, images and selections. This removes all the
  Marimo `mo.state`/handler/`run_button` complexity: each user action is a normal request/response.
- **`server/routes.py`** exposes thin `/api` endpoints that are mostly-pure transforms over `src/`
  (`parse`, `walkthrough`, `rewrite`, `review`, `split-slide`, `options`, `option-single`, `image`,
  `render`, `compile`, `autosave`, `models`, `key-status`, `usage`). Every LLM route echoes the
  refreshed `client.get_usage()` tally, which the store folds into the footer.
- **`server/schemas.py`** are Pydantic mirrors of the `Slide`/`DiagramOption`/`SlideBrief`
  dataclasses; they convert via the existing `*_from_dict` helpers so serialization stays in
  `src/models.py`.
- **Diagram rendering** — `src/diagrams/web.py` (`render_payload`, pure, no marimo) reuses the
  `wireframe.py` theming and returns `{kind, payload}`; the Vue `DiagramPreview.vue` switches on
  `kind` → mermaid.js / vega-embed / sanitised `v-html` / `<img>`. The marimo renderers
  (`renderer.py`/`mermaid.py`/`chart.py`/`cartoon.render_image`) are untouched and only used by
  `app.py`.
- **Save/Load/Autosave/Projects** — the store serializes to the same JSON snapshot shape the Marimo
  app used; `POST/GET/DELETE /api/autosave` and `GET /api/projects` reuse `src/export/autosave.py`
  (`list_projects`/`delete_project`). The store adds **undo/redo** (history of `snapshot()` restored
  via `hydrate()`), **auto-resume**, and **Generate all** (bounded client concurrency over
  `/api/options`).
- **Exports** — `POST /api/export/{pptx|html|json}` (Markdown stays on `/api/compile`). Pure builders
  in `src/export/{pptx,html_deck,json_export}.py`. PPTX/HTML embed the chosen visual: the browser
  **rasterises** each diagram to PNG (`frontend/src/composables/useRenderer.ts` `renderToImage`:
  mermaid→canvas PNG, vega→`toImageURL`, layout→`html2canvas`, cartoon→existing data URI) and posts
  the `images` map — so there's **no server-side headless browser**.
- **Robustness/perf** — all async store actions go through a `run(key,label,fn)` wrapper (errors →
  PrimeVue toast via `registerErrorSink`; per-op `inFlight` set gives concurrency + per-button
  spinners). `DiagramPreview` debounces `/api/render` and lazy-loads mermaid/vega (code-split, ~70%
  smaller initial bundle). Layout HTML gets DOMPurify defense-in-depth on top of server sanitisation.
- **Serving** — dev runs Vite (`:5173`) proxying `/api` → FastAPI (`:8000`); `make run` builds the
  bundle and FastAPI serves `frontend/dist` + `/api` on one port (`:8080`). Backend tests:
  `tests/test_api.py` (FastAPI `TestClient`, `src.llm.client` monkeypatched) and
  `tests/test_diagrams_web.py`.

## Legacy Marimo architecture (`app.py`)

The pipeline is a single Marimo reactive app (`app.py`) backed by a pure-Python `src/` library. Marimo cells re-run automatically when their upstream values change. Phases are gated by user actions routed through `mo.state` (see reactivity rules) — `mo.stop()` is used only in leaf/display cells, never in cells whose outputs feed downstream.

### Phase flow

| Phase | What happens |
|---|---|
| 0 — Setup | Project name, context, audience, content/format modes, **slide ratio** (16:9/4:3), default model overrides. **Settings are state-backed and only take effect on an explicit "Apply settings" click** (`_phase0_settings_state` + `_phase0_apply_handler`), so editing a dropdown never cascades a regeneration. Model dropdowns list the **live OpenRouter catalogue** (`_models_catalogue` → `client.list_models` + `split_catalogue`, searchable, curated fallback). "Clear all / New deck" resets every state setter and bumps a session epoch so Phase 0/upload widgets rebuild fresh. |
| 1 — Parse | File upload → parser → working slide list in `mo.state` → editable forms with add/delete/reorder controls → user confirms |
| 1.5 — Rewrite | If content mode ≠ keep: `rewrite_messages()` transforms each slide; original-vs-rewritten shown with accept toggles → `effective_slides` feeds Phase 2/3 (keep mode skips the call). Mid-chain cells use conditionals, never `mo.stop` (see reactivity rules). |
| 2 — Review | Full deck sent to smart model (critic + audience role) → per-slide suggestions with accept toggles. Suggestions flagged `split` (or whose text says "split") show a **"Split into two"** toggle; on Proceed `_phase2_apply_handler` LLM-splits those slides (`split_slide_messages`) and **re-indexes** the deck. "Proceed to enrichment" is state-backed (`_phase2_reviewed_*`). |
| 3 — Enrich | `_phase3_generate` seeds one **empty** `SlideBrief` per slide (no LLM call); each slide is generated **on demand** via its "Generate options" button (`_phase3_generate_one`) and regenerated with a steering hint. Each slide can override its **options/image model** (per-slide dropdowns, persisted on `SlideBrief`), and each individual option's **type** can be changed and that one option regenerated (`_phase3_regen_option` + `option_messages_single`). UI: the 3 options sit in `mo.ui.tabs` (defaulting to the selected approach); slides are collapsed accordions with numbered `Slide i/N` + status titles and `---` dividers; the just-generated slide (tracked in `_phase3_lastgen_state`) renders expanded in a highlighted callout with a top banner (marimo has no scroll API). Briefs/images live in `mo.state` keyed by slide index. |
| 4 — Export | `finalize_briefs()` folds widget values into briefs → `compile_brief()` → `mo.download()` (filename from project name) |
| Save/Load | `finalize_briefs()` → JSON snapshot via `mo.download()`; upload re-seeds the slide/brief/image state (`*_to_dict`/`*_from_dict` in `src/models.py`). **Autosave** (`_autosave`) writes the snapshot to disk on every state change via `src/export/autosave.py`; "Restore last autosave" reloads it. |

### Marimo reactivity rules (important)

- **Never mutate objects across cells.** Downstream cells get the value from the producing cell, not from a cell that mutated it. Phase 3 reads `option_radios.value`, `refined_texts.value`, `cartoon_prompts.value` in Phase 4 instead of mutating `all_briefs`.
- **Use `mo.ui.array` / `mo.ui.dictionary` for collections of widgets**, not plain Python lists/dicts. Plain containers are not reactive.
- **`mo.ui.radio.value` returns the selected key string**, not a dict value. Options are passed as a list of strings.
- **`mo.download()`** — not `mo.ui.download()` (the latter does not exist in marimo 0.23).
- **`mo.accordion()`** — not `mo.ui.accordion()`. Accordion lives at the top-level `mo` namespace.
- **`gap` in `mo.hstack`/`mo.vstack` is a `float` (rem units)**, not a CSS string. Use `gap=1`, not `gap="1rem"`.
- **Never read `.value` of a widget in the cell that created it.** Marimo raises `RuntimeError` if you access `widget.value` in the same cell that constructed the widget. Create widgets in one cell, read `.value` in a downstream cell.
- **Editable collections that survive re-runs live in `mo.state`** (slides, briefs, images). A "handler" cell reads the state getter and the widget `.value`s, applies a change, and calls the setter; `mo.state` defaults to `allow_self_loops=False` so the setter doesn't re-trigger the handler. Widgets initialise their `value=` from state so a state change (regenerate / load) re-seeds the UI. `finalize_briefs()` is the single place that folds widget values back into `SlideBrief`s (used by regenerate, export, and save).
- **CRITICAL — `mo.stop()` only in leaf/display cells.** `mo.stop` removes the defs of *all descendant cells* from program memory (not just the current cell). So a cell whose output variables feed downstream (`confirmed_slides`, `effective_slides`, `review_raw`, `rewrite_toggles`, …) must **never** call `mo.stop` — use plain conditionals and always define the outputs. Only cells with no downstream consumers (status callouts, final displays) may `mo.stop`.
- **CRITICAL — gate run-buttons through `mo.state`, not `mo.stop`.** `mo.ui.run_button` sets `.value=True` on click then **auto-resets to False**, re-running every cell that references it. If such a cell calls `mo.stop` (or is the sole producer of a downstream var), the reset cycle cancels the work it just scheduled. Pattern used throughout (confirm, proceed, generate, regenerate, clear, restore): a **button-referencing handler cell with no `mo.stop`** that writes `mo.state` only inside `if btn.value:`, a separate value cell that reads the getter, and a separate leaf status cell.
- **CRITICAL — `return` in `@app.cell` is STRIPPED by Marimo 0.23.** The `cell_factory` extracts the function body up to (not including) the trailing `return` statement. The cell's display output is the **last expression statement** in the extracted body. A `return mo.vstack([...])` as the only/last statement results in a blank cell. Correct pattern:
  ```python
  @app.cell
  def _my_cell(mo):
      widget = mo.ui.text(...)   # auto-exported (body assignment)
      mo.vstack([widget])        # last expression → cell display (NO return)
  ```
  Logic-only cells (no display needed) can still have a trailing `return (var,)` — it is stripped harmlessly and variables are exported via body assignments.

### Key source files

- `src/models.py` — `Slide`, `DiagramOption`, `SlideBrief` dataclasses; `format_option_label()`; `*_to_dict`/`*_from_dict` JSON serialization helpers (save/load); no I/O
- `tests/` — pytest suite for the pure functions (parsers, `compile_brief`, `_extract_json`, renderer dispatch, model round-trips). Run with `make test`. CI in `.github/workflows/ci.yml`.
- `src/llm/client.py` — `chat()`, `chat_json()`, `generate_image()` via OpenRouter. Includes `_with_retry()` for transient errors (429, timeout). `chat_json()` first tries JSON mode, then falls back to a plain call + `_extract_json()` (handles models that reject `response_format`); raises `ValueError` only if still unparseable. `list_models()` fetches the public `/models` catalogue (session-cached, graceful empty on failure; uses `_base_headers()` — no API key). Requests `usage: {include: true}` and accumulates a thread-safe token/cost tally — `get_usage()` / `reset_usage()`.
- `src/llm/prompts.py` — all prompt templates as pure functions returning `list[dict]`: `split_messages`, `rewrite_messages` (Phase 1.5), `review_messages` (per-slide `split` flag), `options_messages` (optional `steer`, `ratio`), `option_messages_single` (one option of a chosen type for per-option regen), `split_slide_messages` (divide a slide into two)
- `src/llm/models.py` — default model IDs per phase; `CHAT_MODELS` / `IMAGE_MODELS` curated fallback; `split_catalogue(models)` → (chat_ids, image_ids) classified by `output_modalities`
- `src/parsers/{pptx,html,markdown,text}.py` — each exports `parse(data: bytes) -> list[Slide]`
- `src/diagrams/renderer.py` — dispatches `DiagramOption` to correct renderer; strips `<script>` tags from LLM-generated HTML, then wraps layout/combo HTML in the wireframe theme before calling `mo.Html()`
- `src/diagrams/mermaid.py` — renders via Marimo's built-in `mo.mermaid()` (raw `<script>` injection does not execute), with a collapsible source view below; prepends the wireframe greyscale init directive
- `src/diagrams/wireframe.py` — **shared "unstyled wireframe" design language** (greyscale ramp, Arial headings / Georgia body) applied to every diagram type so the user compares layout & information architecture, not branding. Pure (no marimo dep): `wrap_html(html, ratio)` (grayscale-filter + font cascade + slide-ratio frame), `themed_mermaid()` (greyscale `%%{init}%%`), `themed_vega(spec, ratio)` (greyscale config + ratio sizing), `chart_size`/`ratio_tuple`/`ratio_directive` (slide-ratio helpers), `STYLE_DIRECTIVE` (Phase 3 prompt), `IMAGE_DIRECTIVE` (cartoon prompt suffix)
- `src/diagrams/cartoon.py` — `generate()` appends `IMAGE_DIRECTIVE` then `_to_wireframe()` forces greyscale + downscales to ≤1024px + recompresses to JPEG (cuts payload ~10-30× for memory/snapshot/export and cell-output limits); `to_display_src()` decodes the data URI to bytes so `mo.image` hosts a virtual file instead of inlining base64
- `src/export/markdown.py` — `compile_brief()` turns `list[SlideBrief]` → a **self-contained final build spec**: only the chosen visual per slide (no rejected options), with all assets/data needed to build it — Mermaid code, chart spec **plus a rendered data table** (`_chart_data_table`), layout HTML, and base64-embedded cartoon images
- `src/export/autosave.py` — pure-I/O disk autosave: `default_path()` (env `SLIDEMAKER_AUTOSAVE`), `slugify()` / `path_for(name)` (autosave/export/save filenames from the project name), `write_snapshot()` (atomic temp-file + `os.replace`), `read_snapshot()`. The `_autosave` cell writes on every state change; "Restore last autosave" reads it back

### Diagram type rendering

All four renderers apply the shared **greyscale wireframe theme** (`src/diagrams/wireframe.py`) — Arial headings / Georgia body, no colour — so options read as low-fidelity layouts the user can mentally re-brand.

| Type | Renderer | Output |
|---|---|---|
| graph / diagram | `mo.mermaid()` | rendered diagram (greyscale init) + collapsible source view |
| chart | altair / vega-lite | `mo.ui.altair_chart()` with greyscale config merged in |
| cartoon | OpenRouter image API | greyscale + downscaled JPEG via `mo.image()`; editable prompt |
| layout / combo | sanitised HTML wrapped in wireframe CSS | `mo.Html()` |

### OpenRouter integration

All LLM and image calls go through `src/llm/client.py`. The API key is read from `os.environ["OPENROUTER_API_KEY"]` at call time. Text uses OpenAI-compatible `/v1/chat/completions`. **Image generation also goes through `/v1/chat/completions`** with `modalities: ["image", "text"]` — OpenRouter has no usable `/images/generations` endpoint; the image returns as `choices[0].message.images[0].image_url.url` (a base64 data URI). `IMAGE_MODELS` must therefore be image-capable chat models (e.g. `google/gemini-2.5-flash-image`). All model slugs in `src/llm/models.py` are verified against the live OpenRouter catalogue; users can override any model in the collapsed accordion in Phase 0.
