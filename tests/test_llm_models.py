from src.llm.models import split_catalogue, CHAT_MODELS, IMAGE_MODELS


def test_split_catalogue_classifies_by_output_modality():
    raw = [
        {"id": "a/text", "architecture": {"output_modalities": ["text"]}},
        {"id": "b/img", "architecture": {"output_modalities": ["text", "image"]}},
        {"id": "c/arrow", "architecture": {"modality": "text->image"}},
        {"id": None},  # ignored
        {"architecture": {}},  # no id, ignored
    ]
    chat, image = split_catalogue(raw)
    assert chat == ["a/text"]
    assert image == ["b/img", "c/arrow"]


def test_split_catalogue_empty_falls_back_to_curated():
    chat, image = split_catalogue([])
    assert chat == list(CHAT_MODELS)
    assert image == list(IMAGE_MODELS)


def test_split_catalogue_dedupes_and_sorts():
    raw = [
        {"id": "z/model", "architecture": {"output_modalities": ["text"]}},
        {"id": "a/model", "architecture": {"output_modalities": ["text"]}},
        {"id": "a/model", "architecture": {"output_modalities": ["text"]}},
    ]
    chat, _ = split_catalogue(raw)
    assert chat == ["a/model", "z/model"]
