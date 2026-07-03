![An AI Design Guru following the Gestalt Principles of Design to Make a Slide](src/design_guru.png)

#Slide Maker
---
For Data Science, Product Management and other stake-holder orientated fields, slides are a key tool in communicating complex ideas, clarifying value and aligning on solutions. However, though AI is powerful, the tooling to make these slides feels immature.

Tools like Claude Design tend to choose the same layouts and styles for every slide and does not allow for quick simple iterations with various options in view.
Slide Maker is designed to give a more intuitive slide-making interface, it fits between Slide-Writing (writing the key flows and ideas) and Slide-Design (making the final visuals).
The overall process is:
- Write out your slide deck in some way, i.e. chat with an LLM to get the content clear
- Upload in some format to Slide Maker and iterate more naturally
- Provide the output to Claude Design, Marvel, Slides.com or any other automated tool
- Get a more refined output
---

## Slide Enrichment Pipeline

Upload a slide deck or outline and get AI-generated diagram options per slide — producing a structured brief ready for any slide maker or designer.

## What it does

**Phase 0 — Setup** — Set a project name, deck context, audience, content/format modes, and slide ratio (16:9 or 4:3). Settings only take effect when you press **Apply settings**, so editing a field never triggers an accidental regeneration. Model dropdowns list the **live OpenRouter catalogue** (searchable) — pick any model. **Clear all / New deck** resets everything to start fresh.

**Phase 1 — Upload & Parse** — Accepts `.pptx`, `.html`, `.md`, or `.txt`. Splits content into editable per-slide forms; add, delete, and reorder slides before confirming. Click **Load walkthrough deck** to demo the full pipeline instantly without preparing a file.

**Phase 1.5 — Content Rewrite** — When the content mode is *amend* or *rewrite*, the AI rewrites each slide's text for the chosen audience and format, shown original-vs-rewritten with per-slide accept/reject. *Keep* skips this step (no extra API call).

**Phase 2 — Flow Review** — A smart model reviews the full deck as both critic and audience member, flagging narrative gaps and density issues. Accept/dismiss per suggestion. When it suggests a slide is overloaded, a **Split into two** toggle has the AI divide that slide into two — both flow into Phase 3.

**Phase 3 — Enrich** — Diagram options are generated **per slide, on demand** (or **Generate all** slides at once with bounded concurrency): open a slide and press **Generate options** for three approaches (graph, chart, diagram, cartoon, layout, or combo) with live previews (Mermaid / Vega-lite / HTML), editable specs, and AI image generation for cartoons. Override the **model per slide**, **regenerate** a whole slide with a steering hint, or change one option's **type** (e.g. Diagram → Cartoon) and regenerate just that option. Outputs use a deliberate greyscale wireframe style (Arial/Georgia, no colour) so you compare layout and information architecture, not branding.

**Phase 4 — Export** — Choose your format: a self-contained Markdown **build spec** (only the chosen visual per slide, with Mermaid code, chart spec **plus a data table**, layout HTML, and embedded images), a **PPTX** deck (one slide per brief with the chosen visual rasterised and embedded), a self-contained **HTML** deck (opens offline), or structured **JSON** (final selections for programmatic use). No rejected options, so a downstream tool isn't confused by alternatives.

**Save / Load & Autosave** — Save the whole session (slides, selections, refined text, generated images, per-slide models) to a `.json` file and restore it later, or switch between saved **projects**. Work **autosaves to disk on every change**, offers to **resume your last session** on load, and supports **undo/redo** (⌘Z / ⌘⇧Z). A running **token + cost tally**, a **phase-progress stepper**, and a **dark-mode** toggle round out the UI.

## Architecture

The app is a **Vue 3 single-page front-end** (Vite + PrimeVue + Pinia) talking to a **FastAPI**
backend that wraps the pure-Python `src/` library. The Pinia store is the single source of truth for
deck state; the API endpoints are thin transforms over `src/` (parse, rewrite, review, options,
image, render, compile, autosave). Diagrams render natively in the browser — Mermaid via mermaid.js,
charts via vega-embed, layouts as sanitised HTML, cartoons as `<img>` — all themed by the shared
greyscale wireframe helpers in `src/diagrams/wireframe.py` (reused server-side via
`src/diagrams/web.py`). The original Marimo app (`app.py`) is retained as a legacy entry point during
the transition (`make marimo`).

## Quick start

```bash
# 1. Clone and configure
git clone <repo-url> && cd slide-maker
cp .env.example .env
# Edit .env — add your OPENROUTER_API_KEY

make install           # pip install -r requirements.txt
make frontend-install  # npm install (in frontend/)
make dev               # FastAPI :8000 + Vite :5173 — open http://localhost:5173
```

For a single-port production-style local run:

```bash
make run   # builds the Vue bundle, then FastAPI serves it + /api on :8080
```

## Requirements

- Python 3.11+
- Node 18+ / npm (for the Vue front-end)
- An [OpenRouter](https://openrouter.ai) API key

## All commands

```bash
make install          # Install Python dependencies
make frontend-install # Install front-end dependencies (npm)
make frontend-build   # Build the Vue bundle → frontend/dist
make test             # Run the Python test suite (pytest)
make dev              # Dev: FastAPI (:8000) + Vite hot-reload (:5173)
make run              # Single-port local run: FastAPI serves built SPA + /api (:8080)
make marimo           # Legacy Marimo app (marimo edit app.py)
make docker-build     # Build Docker image (multi-stage: Node build → Python serve)
make docker-run       # Run Docker container with .env
```

Or with Docker Compose:

```bash
docker compose up --build
```

App available at `http://localhost:8080`.

## Configuration

Copy `.env.example` to `.env` and set:

```
OPENROUTER_API_KEY=sk-or-...
# optional — where autosave snapshots are written (default: slide_project.autosave.json)
# SLIDEMAKER_AUTOSAVE=/path/to/my-project.autosave.json
```

The defaults below (in `src/llm/models.py`) just pre-select the dropdowns — every model picker lists the **live OpenRouter catalogue**, so you can choose any model per stage, and override the options/image model **per slide** in Phase 3.

| Phase | Default model |
|---|---|
| Phase 1 — Text split | `openai/gpt-4o-mini` |
| Phase 2 — Review | `anthropic/claude-sonnet-4-6` |
| Phase 3 — Options | `anthropic/claude-sonnet-4-6` |
| Cartoon images | `google/gemini-2.5-flash-image` |

## Supported input formats

| Format | Parser |
|---|---|
| `.pptx` | python-pptx |
| `.html` / `.htm` | BeautifulSoup (lxml → html.parser fallback) |
| `.md` | Markdown heading-split |
| `.txt` | LLM-based split via Phase 1 model |

## Diagram types

All four renderers apply a shared greyscale **wireframe** theme (Arial headings / Georgia body, no colour) and frame previews to the chosen slide ratio.

| Type | Renderer (Vue front-end) |
|---|---|
| graph / diagram | mermaid.js, fed the greyscale-themed Mermaid source from `src/diagrams/web.py` |
| chart | vega-embed, fed the greyscale Vega-Lite spec (sized to slide ratio) |
| cartoon | OpenRouter image API via `/chat/completions` (image-capable chat model, e.g. `google/gemini-2.5-flash-image`); forced greyscale + downscaled JPEG, shown as `<img>` |
| layout / combo | Sanitised inline HTML wrapped in the wireframe CSS frame (`v-html`) |

## Walkthrough

`WALKTHROUGH.md` is the built-in training deck. It covers product description, problem statement, use cases, each phase, tips, known limitations, and next steps — structured as a slide deck so you can run it through the full pipeline and see the enrichment working on real content. Click **Load walkthrough deck** in Phase 1 to load it.

## Project structure

```
frontend/           # Vue 3 SPA (Vite + PrimeVue + Pinia)
  src/
    stores/deck.ts  # Pinia store — single source of truth for deck state + pipeline actions
    api.ts          # Typed axios client for the FastAPI endpoints
    composables/
      useRenderer.ts # Lazy mermaid/vega loaders + renderToImage (browser rasterisation for export)
    components/      # One component per phase + PhaseNav + DiagramPreview (mermaid/vega/html/img dispatcher)
server/             # FastAPI backend
  main.py           # App + static SPA mount (serves frontend/dist in prod)
  routes.py         # /api endpoints — thin transforms over src/ (parse, review, options, render, export, projects, …)
  schemas.py        # Pydantic mirrors of the src dataclasses
app.py              # Legacy Marimo reactive app (retained during transition)
WALKTHROUGH.md      # Built-in training deck (loads via "Load walkthrough deck")
src/
  models.py         # Slide, DiagramOption, SlideBrief dataclasses + JSON (de)serialization
  llm/
    client.py       # chat(), chat_json(), generate_image(), list_models() via OpenRouter
    prompts.py      # Prompt templates (pure functions)
    models.py       # Default model IDs, curated fallback lists, split_catalogue()
  parsers/          # pptx / html / markdown / text parsers
  diagrams/         # mermaid / chart / cartoon / renderer (Marimo) + web.py (pure browser payloads) + wireframe
  export/
    markdown.py     # compile_brief() → self-contained Markdown build spec
    pptx.py         # compile_pptx() → .pptx bytes (embeds browser-rasterised visuals)
    html_deck.py    # compile_html() → self-contained offline HTML deck
    json_export.py  # compile_json() → structured final-selection JSON
    autosave.py     # incremental disk autosave + project list/delete
Dockerfile
docker-compose.yml
```
