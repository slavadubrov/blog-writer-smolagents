#!/usr/bin/env python
import argparse
import logging
import os

from smolagents import OpenAIServerModel

from agents.blog_manager_agent import BlogManager


def setup_logging(log_file="output/blog_generation.log"):
    """Set up logging to file and console"""
    # Create output directory if it doesn't exist
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    # Create logger
    log = logging.getLogger("blog_generator")
    log.setLevel(logging.DEBUG)

    # File handler
    file_handler = logging.FileHandler(log_file)

    # Console handler
    console_handler = logging.StreamHandler()

    # Formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Add handlers to logger
    log.addHandler(file_handler)
    log.addHandler(console_handler)

    return log


logger = setup_logging()


def main():
    """Main entry point for the blog generation process."""
    parser = argparse.ArgumentParser(description="Generate technical blog posts")
    parser.add_argument("--topic", type=str, help="The main topic of the blog series")
    parser.add_argument("--goal", type=str, help="The goal/purpose of the blog series")
    parser.add_argument(
        "--skip-planning",
        action="store_true",
        help="Skip the planning phase and use an existing roadmap file",
    )
    parser.add_argument(
        "--roadmap-file",
        type=str,
        help="Path to the roadmap markdown file (required if --skip-planning is used)",
    )
    parser.add_argument(
        "--model-name",
        type=str,
        default="gpt-4o-mini",
        help="HuggingFace model name to use for the agents",
    )

    args = parser.parse_args()

    # Create a custom model if specified
    model = OpenAIServerModel(model_id=args.model_name)

    # Create the blog manager
    manager = BlogManager(model=model)

    # Set default topic and goal if not provided
    topic = args.topic or "Python Design Patterns for Machine Learning"
    goal = (
        args.goal
        or """
        Create a comprehensive series of technical blog posts about comprehensive
        overview with examples of the most common design patterns used in machine
        learning. Each post should explain a specific pattern with real-world
        examples, code snippets, and diagrams. The content should be suitable for
        intermediate Python ML Engineers looking to improve their skills.
    """
    )

    # Run the manager
    manager.run(
        topic=topic,
        goal=goal,
        skip_planning=args.skip_planning,
        roadmap_file=args.roadmap_file,
    )


if __name__ == "__main__":
    main()
