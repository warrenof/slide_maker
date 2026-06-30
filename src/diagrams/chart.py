from __future__ import annotations
import json
import marimo as mo
from src.diagrams import wireframe


def render(spec: str, ratio: str = "16:9") -> mo.Html | object:
    """
    Parse a Vega-lite JSON spec string and return an Altair chart wrapped
    for Marimo. A greyscale + basic-font config is merged in so the chart
    matches the shared wireframe look, sized to the slide `ratio`. Falls back to a
    raw JSON code block if altair is not available or the spec is invalid.
    """
    try:
        import altair as alt
        spec_dict = json.loads(spec) if isinstance(spec, str) else spec
        chart = alt.Chart.from_dict(wireframe.themed_vega(spec_dict, ratio))
        return mo.ui.altair_chart(chart)
    except Exception as exc:
        return mo.Html(
            f"<pre style='color:red'>Chart render error: {exc}\n\n{spec}</pre>"
        )
