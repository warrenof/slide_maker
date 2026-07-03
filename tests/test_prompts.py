from src.models import Slide
from src.llm import prompts


def _slide():
    return Slide(index=0, title="Overloaded slide", content="A. B. C. D. E. F.",
                 assertion="The pipeline reduces handoff loss.", key_points=["p1", "p2"])


def test_all_message_builders_return_role_pairs():
    builders = [
        prompts.split_messages("raw", "c", "t", "keep", "Quick Read"),
        prompts.rewrite_messages([_slide()], "c", "t", "amend", "Quick Read"),
        prompts.structure_messages([_slide()], "Minto Pyramid", "c", "t", "keep", "Quick Read"),
        prompts.slide_option_messages(_slide(), "c", "t", "keep", "Quick Read"),
    ]
    for msgs in builders:
        assert [m["role"] for m in msgs] == ["system", "user"]


def test_structure_messages_names_framework_and_schema():
    user = prompts.structure_messages([_slide()], "Minto Pyramid", "c", "t", "keep", "Quick Read")[1]["content"]
    assert "Minto" in user
    assert '"assertion"' in user and '"key_points"' in user


def test_framework_ids():
    ids = prompts.framework_ids()
    assert "Assertion-Evidence" in ids and "Progressive Disclosure" in ids


def test_slide_option_messages_threads_ratio_format_layouts():
    user = prompts.slide_option_messages(
        _slide(), "c", "t", "keep", "Self Explanatory", framework="Assertion-Evidence", ratio="4:3")[1]["content"]
    assert "4:3" in user                      # ratio directive
    assert "Self Explanatory" in user         # format directive
    assert "assertion-evidence" in user       # layout catalogue
    assert '"elements"' in user               # element schema
    assert "pipeline reduces handoff" in user  # uses the slide assertion


def test_refine_option_avoids_existing():
    user = prompts.refine_option_messages(
        _slide(), ["two-column — Compare"], "c", "t", "keep", "Quick Read", steer="use a timeline")[1]["content"]
    assert "DIFFERENT" in user
    assert "two-column — Compare" in user
    assert "use a timeline" in user


def test_reformat_option_asks_to_fit():
    user = prompts.reformat_option_messages(
        _slide(), '{"layout":"grid","elements":[]}', "c", "t", "keep", "Minimal Text")[1]["content"]
    assert "overflow" in user.lower() or "fit" in user.lower()
    assert '"elements"' in user
