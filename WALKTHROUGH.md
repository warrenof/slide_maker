## Slide Enrichment Pipeline

A four-phase pipeline that takes raw slide decks in any format and produces AI-generated diagram options per slide. The result is a structured brief that any designer or AI tool can execute directly.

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

## Phase 3 — Enrichment

For each slide three diagram options are generated in parallel using a ThreadPoolExecutor. Available types are graph, chart, diagram, cartoon, layout and combo. Each option includes a live preview rendered directly in the app, a plain-language description explaining why this approach fits the slide content, and an editable spec field where you can refine the code before export.

The cartoon type calls an AI image model and includes an editable image generation prompt. All three options are generated at the same time so enrichment takes roughly the time of a single LLM call rather than three sequential ones regardless of deck size. If generation fails for a slide the other slides are unaffected.

## Editing and Refining Options

The spec editor underneath each option preview is the most powerful part of the interface. If the Mermaid diagram has the wrong nodes or arrows, fix them directly in the text area and the preview re-renders. If the Vega-lite chart has the wrong axis labels or field names, change them before exporting. You do not need to know the exact syntax deeply — the model gives a working starting point and live preview confirms the result immediately.

The refined brief text area below the option selector is also editable. Use it to add context that should appear in the final export but does not belong in the diagram spec itself — for example, the talking point this slide should support, or a specific data source the designer should reference.

## Phase 4 — Export

When you have selected an approach for each slide and edited any specs that need refining, press Generate Brief. The export compiles all slides into a single Markdown file. Each slide section contains the selected diagram type, the refined description, and the complete spec or image prompt. Cartoon images that have been generated in the session are embedded as base64 data so the brief is fully self-contained.

The output format is designed to be pasted directly into a prompt for an AI design tool, sent to a human designer as a one-page brief, or committed to a repository as the source of truth for the deck.

## Tips — Context and Audience

The context field at the top of the setup screen has more influence on output quality than anything else. A vague context like "presentation" produces generic options that apply to any deck. A specific context — who is presenting, to whom, in what setting, for what purpose — produces options that are immediately usable.

Audience matters equally. For expert technical audiences graph and diagram types usually land best. For executive or investor audiences chart and layout types are more effective. For training and onboarding material cartoon and combo types add approachability. When the audience setting does not match the context field the model will sometimes flag the mismatch in the flow review.

## Tips — Working Efficiently

Run the flow review even if you do not intend to accept any suggestions. The audience fit score gives useful signal about whether your slide density and vocabulary level are calibrated correctly before you commit to enrichment.

For large decks, set the options model to a faster and cheaper model for a first pass — gpt-4o-mini or a Llama model — and switch to a higher-quality model only for slides that need more sophisticated options. You can re-run enrichment for individual slides by returning to Phase 3 after changing the model in the accordion.

The spec editor supports plain editing only — there is no live syntax validation for Mermaid or Vega-lite. If a preview fails to render, check for unclosed quotes, missing commas in JSON, or invalid Mermaid node names containing spaces.

## Known Limitations

Cartoon image generation takes 15 to 30 seconds per image and requires an image-capable model. The Mermaid CDN is blocked in some corporate environments with strict content security policies — a plain-text spec fallback is shown automatically when this happens. Language models occasionally produce malformed JSON for complex Vega-lite specs; the app retries automatically, but if generation fails consistently for a slide, switching to a simpler diagram type resolves it in most cases.

The app does not save state between sessions. If you close the browser tab, all selections and generated images are lost. Export before closing. The session also resets if the Marimo server is restarted. Model availability and rate limits depend on your OpenRouter account balance.

## Next Steps — Try Your Own Deck

You have seen the full pipeline on a walkthrough deck designed to show each phase. Now try it with real content. Upload a deck you are actively working on, or write a rough outline in a plain text file and upload that — the model will split it into slides automatically.

Try changing the target audience setting to see how suggestions shift. Switch between content modes — keep, amend and rewrite — to control how aggressively the AI reworks your wording. Experiment with different models in the advanced accordion to find the best quality-to-cost trade-off for your workflow.

When you find a combination that works well, note the model names — you can set them as defaults in src/llm/models.py so they become your personal starting point for every session.
