from typing import List, Optional
from pydantic import BaseModel, Field


class ProjectMeta(BaseModel):
    name: str
    area: Optional[str] = None


class TagMeta(BaseModel):
    name: str
    count: int = 0


class MetadataResponse(BaseModel):
    areas: List[str] = Field(default_factory=list)
    projects: List[ProjectMeta] = Field(default_factory=list)
    tags: List[TagMeta] = Field(default_factory=list)
