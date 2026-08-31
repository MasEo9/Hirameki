from typing import List, Optional
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    status: Optional[str] = "todo"
    created_at: Optional[str] = None


class TaskStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(backlog|todo|in_progress|done)$")


class TaskCreateInput(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    project: str = Field(..., min_length=1)
    area: Optional[str] = None
    status: Optional[str] = "backlog"
    created_at: Optional[str] = None


class TaskUpdateInput(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    project: Optional[str] = None
    status: Optional[str] = "backlog"


class TaskResponse(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    status: str = "backlog"
    created_at: str
    project: Optional[str] = None
    area: Optional[str] = None
    idea: Optional[str] = None
    idea_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class TaskDeleteResponse(BaseModel):
    status: str
    id: str
