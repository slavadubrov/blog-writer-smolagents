"""The data of a series: the plan with its posts, and a finished post."""

from pydantic import BaseModel, Field


class BlogPostOutline(BaseModel):
    """One planned post."""

    title: str = Field(min_length=1)
    description: str


class BlogRoadmap(BaseModel):
    """The plan of the whole series."""

    topic: str = Field(min_length=1)
    goal: str = Field(min_length=1)
    posts: list[BlogPostOutline] = Field(min_length=1)


class BlogPost(BaseModel):
    """One finished post."""

    title: str
    content: str = Field(min_length=1)

    def markdown(self) -> str:
        """The content; it gets the title as a heading if it starts without one."""
        text = self.content.strip()
        return f"{text}\n" if text.startswith("# ") else f"# {self.title}\n\n{text}\n"
