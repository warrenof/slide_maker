# Slide Enrichment Pipeline

Upload a slide deck or outline and get AI-generated diagram options per slide — producing a structured brief ready for any slide maker or designer.

## What it does

**Phase 1 — Upload & Parse** — Accepts `.pptx`, `.html`, `.md`, or `.txt`. Splits content into editable per-slide forms; add, delete, and reorder slides before confirming. Click **Load walkthrough deck** to demo the full pipeline instantly without preparing a file.

**Phase 1.5 — Content Rewrite** — When the content mode is *amend* or *rewrite*, the AI rewrites each slide's text for the chosen audience and format, shown original-vs-rewritten with per-slide accept/reject. *Keep* skips this step (no extra API call).

**Phase 2 — Flow Review** — A smart model reviews the full deck as both critic and audience member, flagging narrative gaps and density issues. Accept/dismiss per suggestion.

**Phase 3 — Enrich** — Three diagram options per slide generated in parallel: graph, chart, diagram, cartoon, layout, or combo. Options include live previews (Mermaid / Vega-lite / HTML), editable specs, and AI image generation for cartoon slides. Not happy with a slide? **Regenerate** its options with an optional steering hint (e.g. "use a timeline").

**Phase 4 — Export** — Downloads a structured Markdown brief with selected approach and spec per slide, ready to hand to a designer or AI.

**Save / Load** — Save the whole session (slides, selections, refined text, generated images) to a `.json` file and restore it later. A running **token + cost tally** is shown as you work.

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
```

Model defaults are set in `src/llm/models.py` and can be overridden per-session in the app's **Advanced** accordion (Phase 0).

| Phase | Default model |
|---|---|
| Phase 1 — Text split | `openai/gpt-4o-mini` |
| Phase 2 — Review | `anthropic/claude-sonnet-4-6` |
| Phase 3 — Options | `anthropic/claude-sonnet-4-6` |
| Cartoon images | `openai/dall-e-3` |

## Supported input formats

| Format | Parser |
|---|---|
| `.pptx` | python-pptx |
| `.html` / `.htm` | BeautifulSoup (lxml → html.parser fallback) |
| `.md` | Markdown heading-split |
| `.txt` | LLM-based split via Phase 1 model |

## Diagram types

| Type | Renderer |
|---|---|
| graph / diagram | Mermaid.js (CDN, with collapsible source fallback) |
| chart | Vega-lite via Altair |
| cartoon | OpenRouter image API (DALL-E 3 or Flux) |
| layout / combo | Sanitised inline HTML |

## Walkthrough

`WALKTHROUGH.md` is the built-in training deck. It covers product description, problem statement, use cases, each phase, tips, known limitations, and next steps — structured as a slide deck so you can run it through the full pipeline and see the enrichment working on real content. Click **Load walkthrough deck** in Phase 1 to load it.

## Project structure

```
app.py              # Marimo reactive app — all four phases
WALKTHROUGH.md      # Built-in training deck (loads via "Load walkthrough deck")
src/
  models.py         # Slide, DiagramOption, SlideBrief dataclasses
  llm/
    client.py       # chat(), chat_json(), generate_image() via OpenRouter
    prompts.py      # Prompt templates (pure functions)
    models.py       # Default model IDs and UI dropdown lists
  parsers/          # pptx / html / markdown / text parsers
  diagrams/         # mermaid / chart / cartoon / renderer
  export/
    markdown.py     # compile_brief() → Markdown string
Dockerfile
docker-compose.yml
```
