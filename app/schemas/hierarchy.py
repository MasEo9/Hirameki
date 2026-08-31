from typing import List
from pydantic import BaseModel, Field

from app.schemas.idea import IdeaEntryResponse


class HierarchyIdea(BaseModel):
    id: str
    content: str
    created_at: str
    status: str
    tags: List[str] = Field(default_factory=list)
    entries: List[IdeaEntryResponse] = Field(default_factory=list)


class HierarchyTask(BaseModel):
    id: str
    title: str
    status: str
    created_at: str


class HierarchyProject(BaseModel):
    name: str
    ideas: List[HierarchyIdea] = Field(default_factory=list)
    tasks: List[HierarchyTask] = Field(default_factory=list)


class HierarchyArea(BaseModel):
    name: str
    projects: List[HierarchyProject] = Field(default_factory=list)


class HierarchyResponse(BaseModel):
    areas: List[HierarchyArea] = Field(default_factory=list)
