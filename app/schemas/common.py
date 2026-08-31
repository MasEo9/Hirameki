from enum import Enum
from pydantic import BaseModel


class WorkflowStatus(str, Enum):
    BACKLOG = "backlog"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class MessageResponse(BaseModel):
    status: str
    message: str
