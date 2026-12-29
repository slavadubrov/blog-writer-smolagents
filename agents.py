"""The two agents: one plans the series, the other writes one post.

Both are smolagents CodeAgents. The model writes Python that calls the tools, this process
runs the code, and the printed text goes back to the model. This repeats until the code
calls final_answer.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from smolagents import (
    AgentMaxStepsError,
    CodeAgent,
    DuckDuckGoSearchTool,
    Model,
    OpenAIServerModel,
    Tool,
    VisitWebpageTool,
)

from models import BlogPost, BlogRoadmap
from tools import format_roadmap, read_file

MAX_STEPS = 20  # for one plan or one post; each step is one model call

PLAN_TASK = """\
You are a blog planning agent. Plan a blog series on this topic:
"{topic}"

Goal of the blog series:
"{goal}"

Follow these steps:
1. Research the topic with web_search and visit_webpage.
2. Plan 5 to 7 blog posts that cover the topic. Put them in a logical order: each post
   builds on the posts before it.
3. Give each post a title and a description of 3 to 4 sentences.
4. Return the posts as a list of dictionaries:
   final_answer([{{"title": "...", "description": "..."}}, ...])
"""

POST_TASK = """\
You are a professional blog writer. Write one technical blog post.

POST NUMBER: {number} of {total}
POST TITLE: {title}
POST DESCRIPTION: {description}

PLAN OF THE WHOLE SERIES:
{plan}

FILES WITH THE POSTS BEFORE THIS ONE: {earlier}
Read them with read_file. Do not repeat them, and link to them where it helps.

First research the topic with web_search and visit_webpage. Then write a post that:
1. Has an introduction that says why the topic matters to the reader
2. Covers everything in the post description
3. Has code examples, diagrams or other technical content where they help
4. Has clear headings and subheadings
5. Ends with a summary, next steps and references

Write in a clear style, check that the facts are correct and up to date, and use Markdown.

Return the post as a dictionary:
final_answer({{"title": "the title", "content": "the whole post in Markdown"}})
"""


class ModelWithoutStop(OpenAIServerModel):
    """An OpenAI model that never gets the parameter `stop`.

    OpenAI's API reference says to omit it for gpt-6-luna. smolagents 1.26 does so only up
    to gpt-5. With False it leaves `stop` out here too, and cuts everything after the first
    code block itself: a model may go on there and invent the result of its code.
    """

    @property
    def supports_stop_parameter(self) -> bool:
        return False


def plan_series(model: Model, topic: str, goal: str) -> BlogRoadmap:
    """Let the planning agent turn a topic and a goal into a list of posts."""
    return _run_agent(
        CodeAgent(
            name="planning_agent",
            tools=_web_tools(),
            model=model,
            max_steps=MAX_STEPS,
        ),
        PLAN_TASK.format(topic=topic, goal=goal),
        lambda posts: BlogRoadmap(topic=topic, goal=goal, posts=posts),
    )


def write_post(
    model: Model, roadmap: BlogRoadmap, number: int, earlier: list[Path]
) -> BlogPost:
    """Let the writing agent write post `number`. It may read the `earlier` posts."""
    outline = roadmap.posts[number - 1]
    return _run_agent(
        CodeAgent(
            name="writing_agent",
            tools=[*_web_tools(), read_file],
            model=model,
            max_steps=MAX_STEPS,
        ),
        POST_TASK.format(
            number=number,
            total=len(roadmap.posts),
            title=outline.title,
            description=outline.description,
            plan=format_roadmap(roadmap),
            earlier=", ".join(map(str, earlier)) or "none",
        ),
        BlogPost.model_validate,
    )


def _web_tools() -> list[Tool]:
    return [DuckDuckGoSearchTool(), VisitWebpageTool()]


def _run_agent[T](agent: CodeAgent, task: str, parse: Callable[[Any], T]) -> T:
    """Run an agent until `parse` accepts its answer."""

    def answer_has_the_right_form(answer: Any, memory: Any, agent: Any) -> bool:
        # If parse raises an error, smolagents shows it to the model, which tries again.
        parse(answer)
        return True

    agent.final_answer_checks.append(answer_has_the_right_form)
    result = agent.run(task, return_full_result=True)
    if result.state == "max_steps_error":
        raise AgentMaxStepsError(
            f"The {agent.name} gave no valid answer in {agent.max_steps} steps.",
            agent.logger,
        )
    return parse(result.output)
