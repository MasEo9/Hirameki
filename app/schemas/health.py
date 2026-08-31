from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    uri: str
    node_count: int = 0
    rel_count: int = 0
