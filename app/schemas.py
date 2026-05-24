from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    todo        = "todo"
    in_progress = "in_progress"
    done        = "done"


class TaskCreate(BaseModel):
    title:       str         = Field(min_length=3, max_length=80)
    description: Optional[str] = None
    status:      TaskStatus  = TaskStatus.todo
    priority:    int         = Field(ge=1, le=5)


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskOut(BaseModel):
    id:          int
    title:       str
    description: Optional[str]
    status:      TaskStatus
    priority:    int
    owner_id:    int


class UserOut(BaseModel):
    id:   int
    role: str


class AdminStats(BaseModel):
    total_tasks: int
    by_status:   dict[str, int]
