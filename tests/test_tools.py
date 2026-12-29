from pathlib import Path

import pytest

from models import BlogPostOutline, BlogRoadmap
from tools import format_roadmap, parse_roadmap, post_file_name, read_file, save

EXAMPLE = Path(__file__).parent.parent / "examples/roadmap.md"
ROADMAP = BlogRoadmap(
    topic="Kafka",
    goal="Teach it.\n\nIn two posts.",
    posts=[
        BlogPostOutline(title="Topics", description="One.\n\nTwo."),
        BlogPostOutline(title="Consumers", description=""),
    ],
)


def test_the_example_is_in_the_form_that_the_program_writes():
    text = EXAMPLE.read_text(encoding="utf-8")
    example = parse_roadmap(text)
    assert format_roadmap(example) == text
    assert [post.title for post in example.posts] == [
        "When a cache helps",
        "When to expire it",
    ]


def test_a_written_plan_can_be_read_again():
    assert parse_roadmap(format_roadmap(ROADMAP)) == ROADMAP


def test_a_plan_by_hand_needs_no_numbers_and_no_empty_lines():
    text = "## Topic: Kafka\n## Goal\nTeach it.\n### Topics\nOne.\n### 2. Consumers\n"
    plan = parse_roadmap(text)
    assert (plan.topic, plan.goal) == ("Kafka", "Teach it.")
    assert [(post.title, post.description) for post in plan.posts] == [
        ("Topics", "One."),
        ("Consumers", ""),
    ]


@pytest.mark.parametrize(
    "missing", ["## Topic: Kafka", "Teach it.\n\nIn two posts.", "### "]
)
def test_an_incomplete_plan_is_refused(missing):
    text = format_roadmap(ROADMAP).replace(missing, "")
    with pytest.raises(ValueError, match="A plan needs"):
        parse_roadmap(text)


def test_a_title_becomes_one_safe_file_name():
    assert post_file_name(3, "C++/Rust: ../faster?") == "Blog_Post_3_C_Rust_faster.md"
    assert len(post_file_name(3, "long " * 100)) < 100


def test_files_stay_in_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    outside = tmp_path / "source.md"
    outside.write_text("original")
    save("draft.md", "draft")
    assert read_file("output/draft.md") == "draft"
    assert read_file("output/no.md") == "File not found: output/no.md"
    (tmp_path / "output" / "link.md").symlink_to(outside)
    for name in ("../source.md", "link.md", str(outside)):
        with pytest.raises(ValueError, match="output directory"):
            save(name, "changed")
        with pytest.raises(ValueError, match="output directory"):
            read_file(f"output/{name}" if name != str(outside) else name)
    assert outside.read_text() == "original"
