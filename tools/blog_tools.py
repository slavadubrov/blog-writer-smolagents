"""Tools for the blog generation process"""

import re
from pathlib import Path

from smolagents import DuckDuckGoSearchTool, tool


def _output_file(path: Path) -> Path:
    output = Path("output")
    if output.is_symlink() or not path.resolve().is_relative_to(output.resolve()):
        raise ValueError("File must stay inside the output directory")
    return path


@tool
def save_to_file(filename: str, content: str) -> str:
    """Save content to a file in the output directory.

    Args:
        filename: The name of the file (including extension)
        content: The content to save to the file

    Returns:
        A message confirming the file was saved
    """
    filepath = _output_file(Path("output") / filename)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    with open(filepath, "w", encoding="utf-8") as file:
        file.write(content)

    return f"Content saved to {filepath}"


@tool
def read_file(filepath: str) -> str:
    """Read content from a file.

    Args:
        filepath: The path to the file to read

    Returns:
        The content of the file
    """
    try:
        return _output_file(Path(filepath)).read_text(encoding="utf-8")
    except FileNotFoundError:
        return f"File not found: {filepath}"


@tool
def parse_roadmap_file(roadmap_file_path: str) -> dict:
    """Parse a roadmap markdown file to extract topic, goal, and blog post outlines.

    Args:
        roadmap_file_path: Path to the roadmap markdown file

    Returns:
        dictionary containing the topic, goal, and list of blog post outlines
    """
    path = _output_file(Path(roadmap_file_path))
    return parse_roadmap(path.read_text(encoding="utf-8"))


def parse_roadmap(content: str) -> dict:

    # Extract topic
    topic_match = re.search(r"## Topic: (.+?)(?:\n|$)", content)
    topic = topic_match.group(1).strip() if topic_match else ""

    # Extract goal
    goal_match = re.search(r"## Goal\n(.*?)\n\n## Planned Posts", content, re.DOTALL)
    goal = goal_match.group(1).strip() if goal_match else ""

    # Extract planned posts
    post_outlines = []
    post_sections = re.finditer(
        r"### \d+\. (.+?)\n\n(.*?)(?=\n\n### \d+\.|$)", content, re.DOTALL
    )

    for match in post_sections:
        title = match.group(1).strip()
        description = match.group(2).strip()
        post_outlines.append({"title": title, "description": description})

    return {"topic": topic, "goal": goal, "post_outlines": post_outlines}


@tool
def create_roadmap_file(topic: str, goal: str, posts: list[dict]) -> str:
    """Create a roadmap file based on the provided topic, goal, and post outlines.

    Args:
        topic: The main topic of the blog series
        goal: The overall goal/purpose of the blog series
        posts: list of dictionaries containing blog post outlines with 'title' and 'description' keys

    Returns:
        Path to the saved roadmap file
    """
    # Create the roadmap content
    roadmap_content = "# Blog Series Roadmap\n\n"
    roadmap_content += f"## Topic: {topic}\n\n"
    roadmap_content += f"## Goal\n{goal}\n\n"
    roadmap_content += "## Planned Posts\n\n"

    for i, post in enumerate(posts, 1):
        roadmap_content += f"### {i}. {post['title']}\n\n"
        roadmap_content += f"{post['description']}\n\n"

    # Save the roadmap
    roadmap_path = "output/Blog_Series_Roadmap.md"
    _output_file(Path(roadmap_path)).parent.mkdir(exist_ok=True)

    with open(roadmap_path, "w", encoding="utf-8") as file:
        file.write(roadmap_content)

    return roadmap_path


# Create a specialized search tool for researching blog topics
@tool
def research_topic(topic: str, num_results: int | None = 5) -> str:
    """Research a topic using DuckDuckGo search.

    Args:
        topic: The topic to research
        num_results: Number of search results to return (default: 5)
    Returns:
        A string with search results about the topic
    """
    search_tool = DuckDuckGoSearchTool()
    results = search_tool(topic)

    # Process and limit results
    if num_results and isinstance(results, list) and len(results) > num_results:
        results = results[:num_results]

    if isinstance(results, list):
        return "\n\n".join(
            [
                f"Source: {r['link']}\nTitle: {r['title']}\nSnippet: {r['snippet']}"
                for r in results
            ]
        )
    return str(results)
