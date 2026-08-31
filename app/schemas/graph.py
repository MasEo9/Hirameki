from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    id: str
    label: str
    name: str
    subtext: Optional[str] = None
    properties: Dict[str, Any] = Field(default_factory=dict)


class GraphLink(BaseModel):
    id: str
    source: str
    target: str
    type: str
    label: str


class GraphResponse(BaseModel):
    nodes: List[GraphNode]
    links: List[GraphLink]
