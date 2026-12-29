"""The files of a series: the plan and the posts. They are all in output/."""

import re
from pathlib import Path

from smolagents import tool

from models import BlogPostOutline, BlogRoadmap

OUTPUT = Path("output")
PLAN_FILE = "Blog_Series_Roadmap.md"


def _inside_output(path: Path) -> Path:
    if OUTPUT.is_symlink() or not path.resolve().is_relative_to(OUTPUT.resolve()):
        raise ValueError("File must stay inside the output directory")
    return path


def save(name: str, text: str) -> Path:
    """Write a file into output/ and return its path."""
    path = _inside_output(OUTPUT / name)
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@tool
def read_file(filepath: str) -> str:
    """Read a file of this series, for example a post that is already written.

    Args:
        filepath: The path of the file, for example output/Blog_Post_1_Title.md
    """
    try:
        return _inside_output(Path(filepath)).read_text(encoding="utf-8")
    except FileNotFoundError:
        return f"File not found: {filepath}"


def post_file_name(number: int, title: str) -> str:
    """Signs such as "/" become "_", so that a title cannot name another folder."""
    words = re.sub(r"\W+", "_", title).strip("_")
    return f"Blog_Post_{number}_{words[:80]}.md"


def format_roadmap(roadmap: BlogRoadmap) -> str:
    """Write a plan in the form that parse_roadmap reads."""
    posts = "\n".join(
        f"### {number}. {post.title}\n\n{post.description}\n"
        for number, post in enumerate(roadmap.posts, 1)
    )
    return (
        "# Blog Series Roadmap\n\n"
        f"## Topic: {roadmap.topic}\n\n"
        f"## Goal\n{roadmap.goal}\n\n"
        f"## Planned Posts\n\n{posts}"
    )


def parse_roadmap(text: str) -> BlogRoadmap:
    """Read a plan. Each "###" heading is one post, the text below it the description."""

    def section(name: str) -> str:
        """The text after "## Topic:", or the lines below "## Goal"."""
        pattern = rf"^## {name}:?\s+([^\s#].*?)(?=^##|\Z)"
        match = re.search(pattern, text, re.MULTILINE | re.DOTALL)
        return match[1].strip() if match else ""

    topic, goal = section("Topic"), section("Goal")
    # split returns the text before the first post, then title, description, title, ...
    # The number in front of a title is optional.
    _, *posts = re.split(r"^### (?:\d+\. )?(.+)$", text, flags=re.MULTILINE)
    if not (topic and goal and posts):
        raise ValueError(
            'A plan needs a line "## Topic: ...", a heading "## Goal" with the goal '
            'below it, and a heading "### 1. Title" for each post.'
        )
    return BlogRoadmap(
        topic=topic,
        goal=goal,
        posts=[
            BlogPostOutline(title=title.strip(), description=description.strip())
            for title, description in zip(posts[::2], posts[1::2], strict=True)
        ],
    )
