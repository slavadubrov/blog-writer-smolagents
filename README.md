# blog-writer-smolagents

![Draft a series of related posts. Topic, writing agents, output.](docs/workflow.svg)

The lockfile pins the [Pillow security fix](https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08) until a patched wheel is available. Install Git, a C compiler and the JPEG and zlib development headers before running uv. On Ubuntu, run `sudo apt install git build-essential libjpeg-dev zlib1g-dev`. On macOS, install the Xcode command line tools and run `brew install jpeg-turbo`.

With [uv](https://docs.astral.sh/uv/) and Make, run these commands from the repository root. Python 3.14 is the default.

```sh
make setup
make test
```

This is an example project demonstrating how to use [smolagents](https://github.com/huggingface/smolagents) to orchestrate autonomous AI agents for planning and writing technical blog posts. The project uses [uv](https://github.com/astral-sh/uv) for fast Python dependency management and virtual environments.

## Overview

**blog-writer-smolagents** coordinates specialized AI agents to research, outline, and write a series of blog posts on a given topic. It leverages smolagents for agent orchestration and includes custom tools for file management and web search (using DuckDuckGo).

- **smolagents**: A framework for building and running collaborative, tool-using AI agents in Python.
- **uv**: A fast Python package and project manager, replacing pip and poetry for dependency management and virtual environments.

## Features

- Plan a multi-post blog series on any technical topic
- Research topics using DuckDuckGo search
- Write high-quality, structured blog posts with code and diagrams
- Save and load blog roadmaps and posts as Markdown files
- Simple, functional Python codebase

## Quick Start

1. **Install dependencies** (requires Python >=3.12):

   ```sh
   uv sync
   ```

2. **Configure environment variables**:

   Copy `.env-example` to `.env` and add your OpenAI API key:

   ```sh
   cp .env-example .env
   # Edit .env and provide your OpenAI API key
   ```

   The `.env` file should look like:

   ```env
   OPENAI_API_KEY=YOUR_OPENAI_API_KEY
   ```

3. **Run the main script**:

   ```sh
   uv run main.py --topic "Your Blog Topic" --goal "Goal of the blog series"
   ```

   You can also use `--skip-planning` and `--roadmap-file` to write posts from an existing roadmap.

## Project Structure

- `main.py` – Entry point; uses the BlogManager agent to manage the blog planning and writing workflow
- `agents/` – Contains specialized agents:
  - `blog_manager_agent.py` – Orchestrates the planning and writing agents, manages the overall workflow
  - `blog_planning_agent.py` – Plans the blog series and creates outlines
  - `blog_writing_agent.py` – Writes blog posts based on outlines
- `tools/` – Custom tools for file I/O, roadmap parsing, and DuckDuckGo search (all in `blog_tools.py`)
- `models/` – Pydantic models for blog post and roadmap data (`blog_models.py`)
- `.env-example` – Example environment file (requires your OpenAI API key)
- `pyproject.toml` – Project dependencies and metadata

## Agents & Tools

- **BlogManager**: Coordinates the planning and writing process by managing the BlogPlanningAgent and BlogWritingAgent.
- **BlogPlanningAgent**: Researches the topic, plans the blog series, and creates a roadmap using DuckDuckGo and custom tools.
- **BlogWritingAgent**: Writes detailed blog posts using the roadmap, with research and file-saving tools.
- **Custom Tools** (all in `tools/blog_tools.py`):
  - `research_topic`: Uses DuckDuckGo to gather information
  - `save_to_file`, `read_file`: For file management
  - `parse_roadmap_file`, `create_roadmap_file`: For handling blog series roadmaps

## Models

- **BlogPostOutline**: Model for a single blog post outline
- **BlogRoadmap**: Model for the entire blog series roadmap
- **BlogPost**: Model for a single blog post

## Pre-commit Hooks

This project uses [pre-commit](https://pre-commit.com/) for code quality. To set up hooks, run:

```sh
uv run pre-commit install
```

## References

- [smolagents Documentation](https://github.com/huggingface/smolagents)
- [uv Documentation](https://github.com/astral-sh/uv)
