from typing import List, Optional
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1)
    area: Optional[str] = None
    status: Optional[str] = "backlog"
    tags: List[str] = Field(default_factory=list)
    idea_id: Optional[str] = None


class ProjectUpdate(BaseModel):
    area: Optional[str] = None
    status: Optional[str] = "backlog"
    tags: List[str] = Field(default_factory=list)


class ProjectResponse(BaseModel):
    name: str
    status: str = "backlog"
    area: Optional[str] = None
    ideas_count: int = 0
    tasks_count: int = 0
    tasks_completed_count: int = 0
    tags: List[str] = []
    ideas: List[str] = []


class ProjectStatusResponse(BaseModel):
    name: str
    status: str


class ProjectDeleteResponse(BaseModel):
    status: str
    name: str
