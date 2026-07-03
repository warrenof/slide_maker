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

The workflow is three tabs — **Parse → Structure → Design** — with a collapsible utility drawer for
**Settings, Save/Load, and Export**, and a live cost tracker in the top nav.

**Parse** — Upload a `.pptx`, `.html`, `.md`, or `.txt` (or **Load walkthrough deck**). A PowerPoint-
style editor shows a scrollable slide sidebar and a focused editor; add, delete, drag-reorder, and
edit each slide, then **Confirm**.

**Structure** — Pick an **information-architecture framework** (Minto Pyramid, Assertion-Evidence, or
Progressive Disclosure) and the AI **restructures the deck** into it — giving each slide a single
**assertion** and its supporting **key points** (merging/splitting/reordering as needed). If the
content mode is *amend*/*rewrite*, the original-vs-rewritten review appears here first.

**Design** — Each slide is composed as a **layout of elements** (an assertion, bullets, a metric, a
chart, a diagram, an image…) that always **fits the slide canvas**; content that would overflow is
scaled to fit with a badge and a one-click **Reformat**. Generation is **one option per slide**;
**Refine** (with a prompt) adds alternatives as tabs. Edit any element, regenerate an image, override
the **model per slide**, or **Generate all** at once. Slide **format** controls element density
(Minimal Text = few, large; Self Explanatory = more, denser). Charts render with **Plotly**, diagrams
with **Mermaid**, all in a greyscale wireframe style (Arial/Georgia, no colour) so you compare
information architecture, not branding.

**Export** (in the drawer, revealed when the deck is ready) — a self-contained Markdown **build
spec**, a **PPTX** deck, a self-contained **HTML** deck, or structured **JSON**. PPTX/HTML rasterise
each composed slide in the browser and embed it. No rejected options are included.

**Save / Load & Autosave** — Save/restore the session to `.json`, or switch between saved
**projects**. Work **autosaves to disk on every change**, offers to **resume your last session**, and
supports **undo/redo** (⌘Z / ⌘⇧Z), plus a **dark-mode** toggle and live **token + cost tally**.

## Architecture

The app is a **Vue 3 single-page front-end** (Vite + PrimeVue + Pinia) talking to a **FastAPI**
backend that wraps the pure-Python `src/` library. The Pinia store is the single source of truth for
deck state; the API endpoints are thin transforms over `src/` (parse, rewrite, structure, options,
refine, reformat, image, render, compile, export, autosave). A slide **option** is a composition:
a `layout` (`src/layout/templates.py`) plus a list of typed **elements** (`src/models.py`). The
frontend renders them into a fixed canvas (`SlideCanvas.vue`, scale-to-fit) — charts via **Plotly**,
diagrams via **Mermaid**, text/metric/quote directly — all themed by the greyscale wireframe helpers
in `src/diagrams/wireframe.py` (reused server-side via `src/diagrams/web.py`). Slide format density
lives in `src/layout/format_rules.py`.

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

The defaults below (in `src/llm/models.py`) just pre-select the dropdowns — every model picker lists the **live OpenRouter catalogue**, so you can choose any model per stage, and override the options/image model **per slide** in the Design tab.

| Stage | Default model |
|---|---|
| Text split (parse) | `openai/gpt-4o-mini` |
| Structure + rewrite | `anthropic/claude-sonnet-4-6` |
| Compose options | `anthropic/claude-sonnet-4-6` |
| Element images | `google/gemini-2.5-flash-image` |

## Supported input formats

| Format | Parser |
|---|---|
| `.pptx` | python-pptx |
| `.html` / `.htm` | BeautifulSoup (lxml → html.parser fallback) |
| `.md` | Markdown heading-split |
| `.txt` | LLM-based split via the split model |

## Element types

Each slide option is a layout populated with typed elements, all themed in a shared greyscale
**wireframe** style (Arial headings / Georgia body, no colour) and scaled to fit the slide canvas.

| Element | Renderer (Vue front-end) |
|---|---|
| assertion / paragraph / bullets / metric / quote | rendered directly as greyscale HTML |
| chart | **Plotly**, fed the greyscale-themed figure from `src/diagrams/web.py` |
| diagram | **Mermaid**, fed the greyscale-themed source from `src/diagrams/web.py` |
| image | OpenRouter image API via `/chat/completions` (image-capable model); forced greyscale + downscaled JPEG, shown as `<img>` |

## Walkthrough

`WALKTHROUGH.md` is the built-in training deck. Click **Load walkthrough deck** in the Parse tab to
run it through the full Parse → Structure → Design pipeline on real content.

## Project structure

```
frontend/           # Vue 3 SPA (Vite + PrimeVue + Pinia)
  src/
    stores/deck.ts  # Pinia store — single source of truth for deck state + pipeline actions
    api.ts          # Typed axios client for the FastAPI endpoints
    composables/
      useRenderer.ts # Lazy Plotly/Mermaid loaders + captureSlide (browser rasterisation for export)
    components/
      TopNav.vue, UtilityDrawer.vue          # tabbed nav + collapsible Settings/Save/Export drawer
      PhaseParse/PhaseStructure/PhaseDesign.vue # the three workflow tabs
      SlideCanvas.vue, SlideThumbnailList.vue   # composed-slide renderer + slide rail (scale-to-fit)
      elements/                                 # per-element renderers (ChartEl=Plotly, DiagramEl=Mermaid, …)
server/             # FastAPI backend
  main.py           # App + static SPA mount (serves frontend/dist in prod)
  routes.py         # /api endpoints — thin transforms over src/ (parse, structure, options, refine, render, export, …)
  schemas.py        # Pydantic mirrors of the src dataclasses
WALKTHROUGH.md      # Built-in training deck (loads via "Load walkthrough deck")
src/
  models.py         # Slide, SlideElement, SlideOption, SlideBrief dataclasses + JSON (de)serialization
  layout/
    templates.py    # layout catalogue (assertion-evidence, two-column, big-number, …)
    format_rules.py # slide-format density budget (element count/size)
  llm/
    client.py       # chat(), chat_json(), generate_image(), list_models() via OpenRouter
    prompts.py      # structure / slide_option / refine / reformat prompt builders (pure)
    models.py       # Default model IDs, curated fallback lists, split_catalogue()
  parsers/          # pptx / html / markdown / text parsers
  diagrams/         # web.py (pure element render payloads), wireframe (greyscale + themed_plotly), cartoon (images)
  export/
    markdown.py     # compile_brief() → self-contained Markdown build spec
    pptx.py         # compile_pptx() → .pptx bytes (embeds browser-rasterised slides)
    html_deck.py    # compile_html() → self-contained offline HTML deck
    json_export.py  # compile_json() → structured final-selection JSON
    autosave.py     # incremental disk autosave + project list/delete
Dockerfile
docker-compose.yml
```
