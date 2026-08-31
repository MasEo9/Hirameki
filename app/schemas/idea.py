from typing import List, Optional
from pydantic import BaseModel, Field


class IdeaEntryCreate(BaseModel):
    content: str = Field(..., min_length=1)
    created_at: Optional[str] = None


class IdeaEntryUpdate(BaseModel):
    content: str = Field(..., min_length=1)


class IdeaEntryConsolidate(BaseModel):
    entry_ids: List[str] = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    created_at: Optional[str] = None


class IdeaEntryResponse(BaseModel):
    id: str
    content: str
    created_at: str


class IdeaStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(backlog|todo|in_progress|done)$")


class IdeaProjectAttach(BaseModel):
    project_name: str = Field(..., min_length=1)


class IdeaCreate(BaseModel):
    id: Optional[str] = None
    area: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    project: Optional[str] = None
    projects: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    status: Optional[str] = "backlog"
    created_at: Optional[str] = None
    entries: List[IdeaEntryCreate] = Field(default_factory=list)


class IdeaUpdate(BaseModel):
    area: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    project: Optional[str] = None
    projects: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    status: Optional[str] = "backlog"


class IdeaResponse(BaseModel):
    id: str
    content: str
    created_at: str
    status: str = "backlog"
    area: Optional[str] = None
    project: Optional[str] = None
    projects: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    entries: List[IdeaEntryResponse] = Field(default_factory=list)


class IdeaDeleteResponse(BaseModel):
    status: str
    id: str


class IdeaEntryDeleteResponse(BaseModel):
    status: str
    idea_id: str
    entry_id: str
