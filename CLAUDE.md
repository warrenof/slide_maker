# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
make install          # pip install -r requirements.txt
make frontend-install # npm install (in frontend/)
make dev              # FastAPI :8000 + Vite :5173 (hot-reload) — open http://localhost:5173
make run              # frontend-build, then FastAPI serves the SPA + /api on :8080 (single port)
make test             # pytest
make docker-build     # multi-stage image (Node build → Python serve)
make docker-run       # docker run -p 8080:8080 --env-file .env slide-maker
```

Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` before running. (The app was previously a
Marimo notebook; that has been fully replaced by the Vue SPA + FastAPI below.)

## Architecture — Vue SPA + FastAPI over a pure-Python core

A **Vue 3 SPA** (`frontend/`, Vite + PrimeVue + Pinia) on a **FastAPI** backend (`server/`) that wraps
the pure-Python `src/` library. The Pinia store (`frontend/src/stores/deck.ts`) is the single source of
truth for all deck state; `server/routes.py` endpoints are thin, mostly-pure transforms over `src/`.

### Composed-slide data model (the core concept)

A slide **option** is a composition, not a single visual:

- `SlideOption` = `{ layout, label, description, rationale, elements: list[SlideElement] }`
  (`src/models.py`).
- `SlideElement.kind ∈ assertion | paragraph | bullets | metric | quote | chart | diagram | image`.
  Chart `spec` is a Plotly figure JSON string; diagram `spec` is Mermaid; image carries
  `image_prompt`/`image_data`.
- `layout` is one of the templates in `src/layout/templates.py` (assertion-evidence, two-column,
  comparison, single-visual, big-number, timeline, grid). `src/layout/format_rules.py` holds the
  per-format element/density budget shared by prompts and the canvas.
- `Slide` carries `assertion` + `key_points` (set by the Structure step). `SlideBrief` holds a slide,
  its `options`, `selected_index`, and per-slide model overrides. `*_to_dict/_from_dict` handle
  save/load; `option_from_dict` **migrates** the old single-visual (v1) option to a one-element option.

### Workflow (three tabs + utility drawer)

- **Parse** (`PhaseParse.vue`) — upload/parse → editable slides in a thumbnail rail + focus editor
  (`SlideThumbnailList.vue`), drag-reorder, confirm.
- **Structure** (`PhaseStructure.vue`) — pick an IA framework (Minto / Assertion-Evidence /
  Progressive Disclosure); `/api/structure` (`prompts.structure_messages`) restructures the deck,
  giving each slide an `assertion` + `key_points`. The Phase-1.5 rewrite accept/reject UI lives here.
- **Design** (`PhaseDesign.vue`) — one composed option per slide (`/api/options` →
  `prompts.slide_option_messages`); **Refine** (`/api/refine-option`) adds alternates as tabs;
  **Reformat** (`/api/reformat-option`) condenses an overflowing slide; per-element editing; per-slide
  model override; **Generate all** (bounded client concurrency).
- **Utility drawer** (`UtilityDrawer.vue`, PrimeVue `Drawer`) — Settings (`Phase0Setup.vue`),
  Save/Load/Projects (`SaveLoad.vue`), Export (`ExportPanel.vue`); auto-reveal when export-ready.
  `TopNav.vue` has the tabs + live cost tracker + dark/undo/redo.

### Rendering & fit

- **`SlideCanvas.vue`** renders a `SlideOption` into a fixed design frame (1000×563 for 16:9), applies
  the layout arrangement (CSS), then **scale-to-fit**: it measures content vs frame and applies a CSS
  `transform: scale()` with an overflow badge (%). It `defineExpose`s `frameEl()` for rasterisation.
- Element renderers live in `frontend/src/components/elements/`: `ChartEl.vue` (Plotly), `DiagramEl.vue`
  (Mermaid), and `SlideElementView.vue` (text/metric/quote inline + dispatch). Charts/diagrams fetch
  their **greyscale-themed** payload from `POST /api/render` → `src/diagrams/web.py` `render_payload`
  (`themed_plotly` / `themed_mermaid` in `src/diagrams/wireframe.py`).
- **`composables/useRenderer.ts`** — lazy `getPlotly`/`getMermaid` (code-split chunks) + `captureSlide`
  (html2canvas of a `SlideCanvas` frame). Element chart libs are only fetched when a chart/diagram
  shows.

### Endpoints (`server/routes.py`, schemas in `server/schemas.py`)

`key-status`, `models`, `usage`(+`/reset`), `parse`, `walkthrough`, `rewrite`, `structure`, `options`,
`refine-option`, `reformat-option`, `image`, `render`, `compile`, `export/{pptx|html|json}`,
`autosave` (GET/POST/DELETE), `projects`. Every LLM route echoes `client.get_usage()`; the store folds
it into the top-nav cost tracker.

### Exports (`src/export/`)

`compile_brief` (Markdown), `compile_json` (structured), `compile_html` (self-contained deck),
`compile_pptx` (python-pptx). PPTX/HTML embed **one rasterised composed slide per slide**: the browser
captures each `SlideCanvas` via `ExportPanel.vue`'s hidden capture rail and posts the `images` map — so
there is **no server-side headless browser**.

### Store patterns to preserve (`deck.ts`)

- All async actions go through **`run(key, label, fn)`**: registers a per-op `inFlight` key (enables
  concurrency + per-button spinners via `isBusy(key)`), routes errors to a **toast** (`registerErrorSink`,
  wired in `App.vue`), always clears. Never reintroduce a single global busy flag.
- **Undo/redo** = a debounced history of `snapshot()` restored via `hydrate()` (dedupe guard, no
  "restoring" flag). **Autosave** debounced to `/api/autosave`. Snapshot is **version 2**; `hydrate`
  migrates v1 options client-side (`migrateOption`).

## OpenRouter integration

All LLM and image calls go through `src/llm/client.py`; the API key is read from
`os.environ["OPENROUTER_API_KEY"]` at call time. Text uses `/v1/chat/completions`; **image generation
also** uses `/v1/chat/completions` with `modalities: ["image","text"]` (no usable `/images/generations`
endpoint) — the image returns as `choices[0].message.images[0].image_url.url` (a base64 data URI), so
`IMAGE_MODELS` must be image-capable chat models. `chat_json()` tries JSON mode then falls back to a
plain call + `_extract_json()`. `list_models()` fetches the public catalogue (cached, graceful empty).
Model defaults in `src/llm/models.py`; every picker lists the live catalogue and is overridable
per-stage and per-slide.

## Tests

`make test` (pytest). Pure-function suites cover models + migration (`test_models`), layout rules
(`test_layout`), prompts (`test_prompts`), render payloads (`test_diagrams_web`), wireframe theming
incl. `themed_plotly` (`test_wireframe`), exports (`test_export`, `test_exports_extra`), parsers,
autosave/projects, and the API via FastAPI `TestClient` with `src.llm.client` monkeypatched
(`test_api`). Keep them green when changing the model or routes. CI in `.github/workflows/ci.yml`.
