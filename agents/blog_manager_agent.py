"""Manager agent that coordinates the planning and writing agents."""

import asyncio
import logging
from pathlib import Path

from smolagents import CodeAgent, OpenAIServerModel

from agents.blog_planning_agent import BlogPlanningAgent
from agents.blog_writing_agent import BlogWritingAgent
from tools.blog_tools import parse_roadmap

logger = logging.getLogger(__name__)


class BlogManager:
    """Manager agent that coordinates the planning and writing agents."""

    def __init__(self, model: OpenAIServerModel):
        """Initialize the manager with specialized agents.

        Args:
            model: The LLM model to use (default: OpenAIServerModel)
        """
        self.model = model or OpenAIServerModel(model_id="gpt-4o-mini")

        # Create specialized agents
        self.planning_agent = BlogPlanningAgent(model=self.model)
        self.writing_agent = BlogWritingAgent(model=self.model)

        # Create manager agent that can delegate to specialized agents
        self.manager_agent = CodeAgent(
            tools=[],
            model=self.model,
            managed_agents=[self.planning_agent.agent, self.writing_agent.agent],
            name="blog_manager",
            description="This agent manages the blog generation process by coordinating the planning and writing agents.",
        )

        # Initialize state storage
        self.blog_roadmap = []
        self.blog_posts = []
        self.topic = ""
        self.goal = ""

    def generate_blog_roadmap(
        self, topic: str, goal: str, roadmap_file: str | None = None
    ) -> list[dict]:
        """Generate a roadmap for the blog series.

        Args:
            topic: The main topic for the blog series
            goal: The goal/purpose of the blog series
            roadmap_file: Optional path to an existing roadmap file

        Returns:
            list of blog post outlines
        """
        logger.info("Starting blog roadmap generation")

        self.topic = topic
        self.goal = goal

        # If a roadmap file is provided, parse it
        if roadmap_file:
            logger.info("Using existing roadmap file: %s", roadmap_file)
            roadmap_data = parse_roadmap(Path(roadmap_file).read_text(encoding="utf-8"))
            self.topic = roadmap_data["topic"] or self.topic
            self.goal = roadmap_data["goal"] or self.goal
            self.blog_roadmap = roadmap_data["post_outlines"]
            return self.blog_roadmap

        # Otherwise, use the planning agent to create a roadmap
        logger.info("Generating new roadmap for topic: %s", topic)
        roadmap_data = self.planning_agent.create_blog_roadmap(topic, goal)

        if "posts" in roadmap_data:
            self.blog_roadmap = roadmap_data["posts"]
        else:
            logger.error("Planning agent did not return a valid roadmap")
            self.blog_roadmap = []

        return self.blog_roadmap

    async def write_blog_posts(self) -> list[dict]:
        """Write all blog posts based on the roadmap.

        Returns:
            list of completed blog posts
        """
        logger.info("Starting blog posts writing")
        self.blog_posts = []

        if not self.blog_roadmap:
            logger.error("No blog roadmap available. Generate a roadmap first.")
            return []

        total_posts = len(self.blog_roadmap)

        # Run all post writing tasks concurrently
        tasks = [
            self._write_single_post(post_outline, i, total_posts)
            for i, post_outline in enumerate(self.blog_roadmap)
        ]
        self.blog_posts = await asyncio.gather(*tasks)

        logger.info("Completed writing %d blog posts", len(self.blog_posts))
        return self.blog_posts

    async def _write_single_post(
        self, post_outline: dict, index: int, total_posts: int
    ) -> dict:
        """Write a single blog post.

        Args:
            post_outline: The outline for the blog post
            index: The index of the post in the roadmap
            total_posts: The total number of posts

        Returns:
            The completed blog post
        """
        post = self.writing_agent.write_blog_post(
            topic=self.topic,
            goal=self.goal,
            post_title=post_outline["title"],
            post_description=post_outline["description"],
            blog_roadmap=self.blog_roadmap,
            post_index=index,
            total_posts=total_posts,
        )

        return post

    def run(
        self,
        topic: str,
        goal: str,
        skip_planning: bool = False,
        roadmap_file: str | None = None,
    ) -> dict:
        """Run the full blog generation process.

        Args:
            topic: The main topic for the blog series
            goal: The goal/purpose of the blog series
            skip_planning: Whether to skip the planning phase
            roadmap_file: Optional path to an existing roadmap file

        Returns:
            dictionary with the generated content
        """
        logger.info("Starting Blog Generation Process")

        # Step 1: Generate blog roadmap
        if not skip_planning or roadmap_file:
            self.generate_blog_roadmap(topic, goal, roadmap_file)

        # Step 2: Write blog posts
        asyncio.run(self.write_blog_posts())

        logger.info("Blog Generation Process completed")

        return {
            "topic": self.topic,
            "goal": self.goal,
            "roadmap": self.blog_roadmap,
            "posts": self.blog_posts,
        }
