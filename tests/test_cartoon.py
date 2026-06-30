import base64
import io

from PIL import Image

from src.diagrams.cartoon import to_display_src, _to_wireframe


def test_data_uri_decoded_to_bytes():
    payload = b"\x89PNG\r\n\x1a\nsome-binary"
    uri = "data:image/png;base64," + base64.b64encode(payload).decode()
    assert to_display_src(uri) == payload


def test_plain_url_passthrough():
    url = "https://example.com/image.png"
    assert to_display_src(url) == url


def test_empty_passthrough():
    assert to_display_src("") == ""


def test_malformed_data_uri_falls_back_to_string():
    bad = "data:image/png;base64,not-valid-base64!!!"
    # Should not raise; returns the original so mo.image can decide.
    assert to_display_src(bad) == bad


def _color_png_uri(size=(2000, 1500), color=(200, 50, 50)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def test_to_wireframe_greyscales_and_downscales():
    uri = _color_png_uri()
    out = _to_wireframe(uri)
    assert out.startswith("data:image/jpeg;base64,")
    img = Image.open(io.BytesIO(base64.b64decode(out.split(",", 1)[1])))
    assert img.mode == "L"            # greyscale enforced
    assert max(img.size) <= 1024      # downscaled to cap
    assert len(out) < len(uri)        # smaller payload


def test_to_wireframe_passes_through_urls():
    url = "https://example.com/image.png"
    assert _to_wireframe(url) == url


def test_to_wireframe_survives_garbage():
    bad = "data:image/png;base64,not-a-real-image"
    assert _to_wireframe(bad) == bad  # never breaks a successful generation
