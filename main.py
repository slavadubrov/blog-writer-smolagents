"""Plan a series of blog posts with one agent, then write each post with another one."""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from smolagents import AgentError

from agents import ModelWithoutStop, plan_series, write_post
from tools import PLAN_FILE, format_roadmap, parse_roadmap, post_file_name, save


def read_options(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--topic", help="topic of the series; an agent plans the posts")
    source.add_argument(
        "--roadmap-file", type=Path, help="your own plan; no agent plans the posts"
    )
    parser.add_argument("--goal", help="what the series should do; needed with --topic")
    parser.add_argument(
        "--plan-only", action="store_true", help="stop after the plan, write no posts"
    )
    parser.add_argument(
        "--model-name", default="gpt-6-luna", help="OpenAI model (default: %(default)s)"
    )
    options = parser.parse_args(argv)
    if options.topic and not options.goal:
        parser.error("--topic needs --goal")
    return options


def create_model(name: str) -> ModelWithoutStop:
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("OPENAI_API_KEY is missing. Put it into .env, see .env-example.")
    return ModelWithoutStop(model_id=name)


def main(argv: list[str] | None = None) -> None:
    load_dotenv()
    options = read_options(argv)
    if options.roadmap_file:
        path = options.roadmap_file
        roadmap = parse_roadmap(path.read_text(encoding="utf-8"))
    else:
        roadmap = plan_series(
            create_model(options.model_name), options.topic, options.goal
        )
        path = save(PLAN_FILE, format_roadmap(roadmap))
    print(f"Plan with {len(roadmap.posts)} posts: {path}")
    if options.plan_only:
        return

    model = create_model(options.model_name)
    written: list[Path] = []
    for number, outline in enumerate(roadmap.posts, 1):
        post = write_post(model, roadmap, number, earlier=written)
        written.append(save(post_file_name(number, outline.title), post.markdown()))
        print(f"Post {number} of {len(roadmap.posts)}: {written[-1]}")


if __name__ == "__main__":
    try:
        main()
    except (AgentError, OSError, ValueError) as error:
        sys.exit(f"Stopped: {error}")
