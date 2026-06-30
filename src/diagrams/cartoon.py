from __future__ import annotations
import base64
import binascii
import io
import marimo as mo
from src.llm import client as llm_client
from src.diagrams import wireframe

# Cap the stored image so a deck of cartoons stays small in memory, in the saved
# JSON snapshot, and in the exported brief — and to limit generation/transfer cost.
_MAX_DIM = 1024       # longest side, px
_JPEG_QUALITY = 80


def render_image(image_data: str) -> mo.Html:
    """Render a base64 data URI or URL as an <img> tag."""
    return mo.Html(
        f'<img src="{image_data}" style="max-width:100%;border-radius:8px;" />'
    )


def to_display_src(image_data: str) -> bytes | str:
    """Convert stored image data into a source `mo.image` can host cheaply.

    A base64 data URI is decoded to raw bytes so marimo serves it as a virtual
    file (a short URL reference) instead of inlining megabytes of base64 into
    the cell output — which otherwise blows past marimo's output size limit once
    a few cartoons exist. Plain URLs are returned unchanged.
    """
    if image_data.startswith("data:"):
        _, _, b64 = image_data.partition(",")
        try:
            return base64.b64decode(b64)
        except (ValueError, base64.binascii.Error):
            return image_data
    return image_data


def _to_wireframe(data_uri: str) -> str:
    """Greyscale → downscale to _MAX_DIM → recompress a base64 image data URI.

    Guarantees the greyscale wireframe look regardless of what the model returned
    and shrinks the payload ~10-30x (memory, saved snapshot, exported brief).
    Returns the input unchanged if it isn't a decodable image data URI (e.g. a
    plain URL), and never lets post-processing break a successful generation.
    """
    if not data_uri.startswith("data:"):
        return data_uri
    try:
        from PIL import Image

        _, _, b64 = data_uri.partition(",")
        img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("L")  # L = greyscale
        img.thumbnail((_MAX_DIM, _MAX_DIM))  # preserves aspect ratio, in place
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=_JPEG_QUALITY, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except (ValueError, binascii.Error, OSError):
        return data_uri


def generate(prompt: str, model: str) -> str:
    """Generate a greyscale wireframe mockup and return a compact data URI.

    The shared wireframe directive is appended to the prompt, and the result is
    forced to greyscale + downscaled to keep it small (see _to_wireframe)."""
    styled = (prompt or "").strip() + wireframe.IMAGE_DIRECTIVE
    return _to_wireframe(llm_client.generate_image(styled, model))
