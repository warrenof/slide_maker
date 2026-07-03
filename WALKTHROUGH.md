## Slide Enrichment Pipeline

A guided pipeline that takes raw slide decks in any format and produces AI-generated diagram options per slide. The result is a structured brief that any designer or AI tool can execute directly.

The tool handles parsing, flow review, visual option generation, and export. It is built for technical users who produce slide decks regularly and want to improve quality without rebuilding from scratch. It connects to any LLM and image model available on OpenRouter.

## The Problem With Slide Decks

Teams that produce slide decks regularly face three compounding problems. First, diagram selection is arbitrary — people pick what they know, not what works best for the content. Second, the person who knows the content is rarely the same person who makes it look good, so the handoff is lossy and the final deck drifts from the original intent. Third, rebuilding the same slide formats from scratch every week wastes hours that should go into thinking.

The result is decks that are inconsistent in quality, mismatched to their audience, and slow to produce. The pipeline solves all three problems in a single workflow.

## Who Uses This

Consultants turn rough client notes into structured briefs before handing off to design. Product managers communicate roadmaps and strategy to mixed audiences of engineers and executives. Trainers convert documentation and SOPs into learning material. Researchers make data-heavy findings accessible to non-technical stakeholders. Sales teams produce pitch decks that match the sophistication level of each prospect. Any team that produces decks regularly and cares about clarity benefits from a structured enrichment step.

## Parse — Upload and Edit

Supports PPTX, HTML, Markdown and plain text uploads. The parser extracts slide titles and body content from structured formats automatically. For plain text, a language model splits the content into logical slides. A PowerPoint-style editor shows a scrollable slide sidebar and a focused editor, so you can correct titles, content and notes, and drag to reorder, before confirming. This walkthrough deck is the built-in sample — load it with one click from the upload screen to follow along without preparing a file first.

Accepted file types: .pptx, .html, .htm, .md, .txt. Maximum recommended size is around 50 slides — larger decks work but generation time scales linearly with slide count.

## Structure — Information Architecture

The Structure step turns loose slides into a coherent argument. Pick an information-architecture framework and the AI restructures the whole deck to fit it, giving every slide one clear assertion and its supporting key points. Choose the Minto Pyramid to lead with a governing thought and group arguments beneath it; Assertion-Evidence to make each slide a single full-sentence claim backed by a visual; or Progressive Disclosure to reveal complexity gradually from a simple frame to detail. The model may merge, split, or reorder slides to follow the framework, but it does not invent facts.

If your content mode is amend or rewrite, the original-versus-rewritten comparison appears here first so you can accept or reject each rewrite before structuring. The restructured deck — each slide's assertion and points — is previewed before you move on to Design.

## Design — Composed Slides

Design is where each slide becomes a real composition. Instead of a single diagram, a slide is a layout of elements — an assertion headline, supporting bullets, a metric, a chart, a diagram, or an image — arranged to fit the slide canvas. Open a slide and press Compose to generate one option; press Refine with an optional prompt such as "use a timeline" to add alternative options as tabs. Generate all fills every remaining slide at once with bounded concurrency.

Everything renders in a greyscale wireframe — Arial headings, Georgia body, no colour — so you compare information architecture, not styling. Crucially, the design always fits the aspect ratio: if a slide's content is too dense it is scaled to fit and shows an overflow badge, and one click on Reformat asks the model to condense it. The slide format you chose controls density — Minimal Text keeps a few large elements, Self Explanatory allows more and smaller ones.

You have fine-grained control. Edit any element directly — fix a chart's data, a diagram's nodes, or an assertion's wording — and the canvas re-renders. Charts are authored as Plotly figures and diagrams as Mermaid; the model gives a working starting point so you rarely need to touch the syntax. Override the options and image model per slide, and generate an image for any image element from its editable prompt.

## Export

Export lives in the collapsible drawer, revealed once your deck is ready. Four formats are available. The Markdown build spec compiles all slides into a single document with each slide's assertion, the chosen layout, and every element — Mermaid code, Plotly chart JSON, bullets, embedded images. PPTX produces a real PowerPoint deck: each composed slide is rasterised in your browser and embedded as a full-slide image, one slide per brief. HTML produces a self-contained deck that opens offline in any browser. JSON produces the structured final selection for programmatic use. Across every format, rejected options are left out so whatever you hand it to is not confused by alternatives, and the file is named after your project.

The Markdown output is designed to be pasted directly into a prompt for an AI design tool, sent to a human designer as a one-page brief, or committed to a repository as the source of truth for the deck; PPTX and HTML give you an immediately viewable deck; JSON feeds downstream automation.

## Tips — Context and Audience

The context field at the top of the setup screen has more influence on output quality than anything else. A vague context like "presentation" produces generic options that apply to any deck. A specific context — who is presenting, to whom, in what setting, for what purpose — produces options that are immediately usable.

Audience matters equally. For expert technical audiences graph and diagram types usually land best. For executive or investor audiences chart and layout types are more effective. For training and onboarding material cartoon and combo types add approachability. When the audience setting does not match the context field the model will sometimes flag the mismatch in the flow review.

## Tips — Working Efficiently

Choose the information-architecture framework deliberately in the Structure step — it sets each slide's assertion and supporting points, which the Design step composes around. Restructuring is the cheapest way to improve a deck before you spend on composing slides.

For large decks, compose the slides that matter first rather than the whole deck — design is per slide and on demand, so you only pay for what you use, or press Generate all when you are ready. Set a fast, cheap default options model for the bulk of the deck, then override the model on the handful of slides that need a stronger composition using the per-slide model dropdown. Changing a model takes effect the next time you compose or refine that slide.

Remember that settings only apply when you press Apply settings — change the audience, ratio, or default models freely, then apply once. Give the project a name in setup so your autosave and export are easy to find again.

Element specs support plain editing — there is no live syntax validation for Mermaid or Plotly. If an element fails to render, check for unclosed quotes or missing commas in the chart JSON, or invalid Mermaid node names containing spaces.

## Known Limitations

Image generation takes 15 to 30 seconds per image and requires an image-capable model (the default is a Gemini image model). Charts render in your browser with Plotly and diagrams with Mermaid, themed to the shared greyscale wireframe; if an element fails to construct, an inline error appears so you can correct the spec. Language models occasionally produce malformed JSON for complex chart figures; the app repairs and retries automatically, but if a slide keeps failing, editing the element or reformatting the slide usually resolves it. When a slide's content is too dense to fit the canvas it is scaled down with an overflow badge — use Reformat to have the model condense it.

Your work autosaves to disk on every change: reopen the app to resume your last session, use Restore last autosave to recover manually, or step backward and forward with undo and redo. So a crashed tab or a restarted server no longer means losing everything — though exporting the deck or saving the project file is still the durable record. Model availability and rate limits depend on your OpenRouter account balance.

## Next Steps — Try Your Own Deck

You have seen the full pipeline on a walkthrough deck designed to show each phase. Now try it with real content. Upload a deck you are actively working on, or write a rough outline in a plain text file and upload that — the model will split it into slides automatically.

Try changing the target audience setting to see how suggestions shift. Switch between content modes — keep, amend and rewrite — to control how aggressively the AI reworks your wording. Pick different models from the live OpenRouter catalogue, per stage or per slide, to find the best quality-to-cost trade-off for your workflow.

When you find a combination that works well, note the model names — you can set them as defaults in src/llm/models.py so they pre-select the dropdowns at the start of every session.
