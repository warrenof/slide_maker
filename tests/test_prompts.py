from src.models import Slide
from src.llm import prompts


def _slide():
    return Slide(index=0, title="Overloaded slide", content="A. B. C. D. E. F.")


def test_split_slide_messages_shape():
    msgs = prompts.split_slide_messages(_slide(), "ctx", "experts", "keep", "Quick Read")
    assert [m["role"] for m in msgs] == ["system", "user"]
    user = msgs[1]["content"]
    assert "TWO" in user and '"slides"' in user
    assert "Overloaded slide" in user


def test_option_messages_single_requests_one_of_type():
    msgs = prompts.option_messages_single(
        _slide(), "ctx", "experts", "keep", "Quick Read", "cartoon", ratio="4:3"
    )
    user = msgs[1]["content"]
    assert "ONE" in user
    assert '"cartoon"' in user
    assert "4:3" in user  # ratio directive threaded through


def test_options_messages_includes_ratio_directive():
    msgs = prompts.options_messages(_slide(), "ctx", "experts", "keep", "Quick Read", ratio="16:9")
    assert "16:9" in msgs[1]["content"]


def test_review_messages_requests_split_flag():
    msgs = prompts.review_messages([_slide()], "ctx", "experts", "keep", "Quick Read")
    assert '"split"' in msgs[1]["content"]
