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

**Phase 3 — Enrich** — Diagram options are generated **per slide, on demand**: open a slide and press **Generate options** for three approaches (graph, chart, diagram, cartoon, layout, or combo) with live previews (Mermaid / Vega-lite / HTML), editable specs, and AI image generation for cartoons. Override the **model per slide**, **regenerate** a whole slide with a steering hint, or change one option's **type** (e.g. Diagram → Cartoon) and regenerate just that option. Outputs use a deliberate greyscale wireframe style (Arial/Georgia, no colour) so you compare layout and information architecture, not branding.

**Phase 4 — Export** — Downloads a self-contained Markdown **build spec**: only the chosen visual per slide, with all assets and data needed to build it — Mermaid code, chart spec **plus a data table**, layout HTML, and embedded images. No rejected options, so a downstream slide-making model isn't confused by alternatives.

**Save / Load & Autosave** — Save the whole session (slides, selections, refined text, generated images, per-slide models) to a `.json` file and restore it later. Work also **autosaves to disk on every change**, with **Restore last autosave** to recover after a crash. A running **token + cost tally** is shown as you work.

## Quick start

```bash
# 1. Clone and install
git clone <repo-url> && cd slide-maker
cp .env.example .env
# Edit .env — add your OPENROUTER_API_KEY

make install   # pip install -r requirements.txt
make dev       # marimo edit app.py  (hot-reload, opens browser)
```

## Requirements

- Python 3.11+
- An [OpenRouter](https://openrouter.ai) API key

## All commands

```bash
make install      # Install dependencies
make test         # Run the test suite (pytest)
make dev          # Hot-reload developer mode (marimo edit)
make run          # Production mode (0.0.0.0:8080)
make docker-build # Build Docker image
make docker-run   # Run Docker container with .env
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

| Type | Renderer |
|---|---|
| graph / diagram | Marimo's built-in `mo.mermaid()` (greyscale init) + collapsible source view |
| chart | Vega-lite via Altair (greyscale config, sized to slide ratio) |
| cartoon | OpenRouter image API via `/chat/completions` (image-capable chat model, e.g. `google/gemini-2.5-flash-image`); forced greyscale + downscaled JPEG |
| layout / combo | Sanitised inline HTML wrapped in the wireframe CSS frame |

## Walkthrough

`WALKTHROUGH.md` is the built-in training deck. It covers product description, problem statement, use cases, each phase, tips, known limitations, and next steps — structured as a slide deck so you can run it through the full pipeline and see the enrichment working on real content. Click **Load walkthrough deck** in Phase 1 to load it.

## Project structure

```
app.py              # Marimo reactive app — all phases
WALKTHROUGH.md      # Built-in training deck (loads via "Load walkthrough deck")
src/
  models.py         # Slide, DiagramOption, SlideBrief dataclasses + JSON (de)serialization
  llm/
    client.py       # chat(), chat_json(), generate_image(), list_models() via OpenRouter
    prompts.py      # Prompt templates (pure functions)
    models.py       # Default model IDs, curated fallback lists, split_catalogue()
  parsers/          # pptx / html / markdown / text parsers
  diagrams/         # mermaid / chart / cartoon / renderer + wireframe (shared greyscale theme)
  export/
    markdown.py     # compile_brief() → self-contained Markdown build spec
    autosave.py     # incremental disk autosave (atomic write / restore)
Dockerfile
docker-compose.yml
```
