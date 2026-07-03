## Slide Enrichment Pipeline

A guided pipeline that takes raw slide decks in any format and produces AI-generated diagram options per slide. The result is a structured brief that any designer or AI tool can execute directly.

The tool handles parsing, flow review, visual option generation, and export. It is built for technical users who produce slide decks regularly and want to improve quality without rebuilding from scratch. It connects to any LLM and image model available on OpenRouter.

## The Problem With Slide Decks

Teams that produce slide decks regularly face three compounding problems. First, diagram selection is arbitrary — people pick what they know, not what works best for the content. Second, the person who knows the content is rarely the same person who makes it look good, so the handoff is lossy and the final deck drifts from the original intent. Third, rebuilding the same slide formats from scratch every week wastes hours that should go into thinking.

The result is decks that are inconsistent in quality, mismatched to their audience, and slow to produce. The pipeline solves all three problems in a single workflow.

## Who Uses This

Consultants turn rough client notes into structured briefs before handing off to design. Product managers communicate roadmaps and strategy to mixed audiences of engineers and executives. Trainers convert documentation and SOPs into learning material. Researchers make data-heavy findings accessible to non-technical stakeholders. Sales teams produce pitch decks that match the sophistication level of each prospect. Any team that produces decks regularly and cares about clarity benefits from a structured enrichment step.

## Phase 1 — Upload and Parse

Supports PPTX, HTML, Markdown and plain text uploads. The parser extracts slide titles and body content from structured formats automatically. For plain text, a language model splits the content into logical slides. Every extracted slide appears in an editable form so you can correct titles, content and notes before proceeding. This walkthrough deck is the built-in sample — load it with one click from the upload screen to follow along without preparing a file first.

Accepted file types: .pptx, .html, .htm, .md, .txt. Maximum recommended size is around 50 slides — larger decks work but generation time scales linearly with slide count.

## Phase 2 — Flow Review

The review model reads your whole deck and evaluates it simultaneously as an expert slide creator and as a representative member of your stated audience. As a creator it checks narrative arc, information density, and whether slide order is logical. As an audience member it checks whether the content is appropriate for the level of expertise you described.

Each per-slide suggestion comes with a priority rating of high, medium or low. You can accept or dismiss each one individually. Accepted suggestions are added to slide notes and used by the enrichment model in Phase 3 to produce more targeted options. Dismissing a suggestion has no effect on the output — it is just filtered from the notes.

When the review judges a slide overloaded it flags it for splitting, and a "Split into two" toggle appears beside that suggestion. Turn it on and, when you proceed, the model divides that slide into two coherent slides, redistributing the content without inventing facts. The deck is re-numbered automatically and both new slides flow into Phase 3 with their own option sets.

## Phase 3 — Enrichment

Enrichment is per slide and on demand. Each slide starts empty; open it and press Generate options to produce three approaches for that slide alone. This keeps cost and load proportional to what you actually need, and avoids waiting for the whole deck before you can review anything. When you are ready to fill in the rest, Generate all runs every remaining slide at once with bounded concurrency. Available types are graph, chart, diagram, cartoon, layout and combo. Each option includes a live preview rendered directly in the app, a plain-language description explaining why this approach fits the slide content, and an editable spec field where you can refine the code before export.

Every option is rendered as a greyscale wireframe — Arial headings, Georgia body, no colour — and framed to your chosen slide ratio. The point is to compare layout and information architecture, not styling, so you can picture your own brand applied on top. The cartoon type calls an AI image model and includes an editable image generation prompt; generated images are forced to greyscale and downscaled so the project stays light.

You have fine-grained control here. Override the options model and image model per slide if one slide needs a more capable model than the rest. Regenerate a whole slide with an optional steering hint such as "use a timeline". Or change a single option's type — switch a diagram to a cartoon, say — and regenerate just that one option while leaving the other two untouched.

## Editing and Refining Options

The spec editor underneath each option preview is the most powerful part of the interface. If the Mermaid diagram has the wrong nodes or arrows, fix them directly in the text area and the preview re-renders. If the Vega-lite chart has the wrong axis labels or field names, change them before exporting. You do not need to know the exact syntax deeply — the model gives a working starting point and live preview confirms the result immediately.

The refined brief text area below the option selector is also editable. Use it to add context that should appear in the final export but does not belong in the diagram spec itself — for example, the talking point this slide should support, or a specific data source the designer should reference.

## Phase 4 — Export

When you have selected an approach for each slide and edited any specs that need refining, choose a format and export. Four formats are available. The Markdown build spec compiles all slides into a single document containing only the final requirements: for each slide, the final content, the one chosen visual with its complete spec — Mermaid code, layout HTML, or for charts the Vega-lite spec plus a rendered data table — and the refined description. PPTX produces a real PowerPoint deck, one slide per brief, with each chosen visual rasterised in your browser and embedded as an image. HTML produces a self-contained deck that opens offline in any browser. JSON produces the structured final selections for programmatic use. Across every format, rejected options and superseded content are deliberately left out so the model or designer you hand it to is not confused by alternatives, and the file is named after your project.

The Markdown output is designed to be pasted directly into a prompt for an AI design tool, sent to a human designer as a one-page brief, or committed to a repository as the source of truth for the deck; PPTX and HTML give you an immediately viewable deck; JSON feeds downstream automation.

## Tips — Context and Audience

The context field at the top of the setup screen has more influence on output quality than anything else. A vague context like "presentation" produces generic options that apply to any deck. A specific context — who is presenting, to whom, in what setting, for what purpose — produces options that are immediately usable.

Audience matters equally. For expert technical audiences graph and diagram types usually land best. For executive or investor audiences chart and layout types are more effective. For training and onboarding material cartoon and combo types add approachability. When the audience setting does not match the context field the model will sometimes flag the mismatch in the flow review.

## Tips — Working Efficiently

Run the flow review even if you do not intend to accept any suggestions. The audience fit score gives useful signal about whether your slide density and vocabulary level are calibrated correctly before you commit to enrichment.

For large decks, generate the slides that matter first rather than the whole deck — enrichment is per slide and on demand, so you only pay for what you use. Set a fast, cheap default options model for the bulk of the deck, then override the model on the handful of slides that need a more sophisticated option using the per-slide model dropdown. Changing a model takes effect the next time you generate or regenerate that slide.

Remember that settings only apply when you press Apply settings — change the audience, ratio, or default models freely, then apply once. Give the project a name in setup so your autosave and exported brief are easy to find again.

The spec editor supports plain editing only — there is no live syntax validation for Mermaid or Vega-lite. If a preview fails to render, check for unclosed quotes, missing commas in JSON, or invalid Mermaid node names containing spaces.

## Known Limitations

Cartoon image generation takes 15 to 30 seconds per image and requires an image-capable model (the default is a Gemini image model). Diagrams render in your browser — Mermaid via mermaid.js and charts via Vega-Lite — themed to the shared greyscale wireframe; if a diagram fails to construct, an inline error appears so you can correct the spec. Language models occasionally produce malformed JSON for complex Vega-lite specs; the app repairs and retries automatically, but if generation fails consistently for a slide, switching to a simpler diagram type resolves it in most cases.

Your work autosaves to disk on every change: reopen the app to resume your last session, use Restore last autosave to recover manually, or step backward and forward with undo and redo. So a crashed tab or a restarted server no longer means losing everything — though exporting the deck or saving the project file is still the durable record. Model availability and rate limits depend on your OpenRouter account balance.

## Next Steps — Try Your Own Deck

You have seen the full pipeline on a walkthrough deck designed to show each phase. Now try it with real content. Upload a deck you are actively working on, or write a rough outline in a plain text file and upload that — the model will split it into slides automatically.

Try changing the target audience setting to see how suggestions shift. Switch between content modes — keep, amend and rewrite — to control how aggressively the AI reworks your wording. Pick different models from the live OpenRouter catalogue, per stage or per slide, to find the best quality-to-cost trade-off for your workflow.

When you find a combination that works well, note the model names — you can set them as defaults in src/llm/models.py so they pre-select the dropdowns at the start of every session.
