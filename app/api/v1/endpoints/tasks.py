from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from neo4j import Driver

from app.api.deps import get_db
from app.schemas.task import (
    TaskCreateInput,
    TaskDeleteResponse,
    TaskResponse,
    TaskStatusUpdate,
    TaskUpdateInput,
)
from app.services.task_service import (
    create_task,
    delete_task,
    get_all_tasks,
    update_task,
    update_task_status,
)

router = APIRouter()


@router.get("", response_model=List[TaskResponse], summary="List Tasks")
def list_tasks(
    project: Optional[str] = Query(None, description="Filter by project name"),
    area: Optional[str] = Query(None, description="Filter by area name"),
    tag: Optional[str] = Query(None, description="Filter by tag name"),
    status: Optional[str] = Query(None, description="Filter by task status"),
    search: Optional[str] = Query(None, description="Search term in title, project, or idea"),
    driver: Driver = Depends(get_db),
) -> List[TaskResponse]:
    """Retrieve tasks with optional filters across project, area, tag, and status."""
    return get_all_tasks(
        driver=driver,
        project=project,
        area=area,
        tag=tag,
        status_filter=status,
        search=search,
    )


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED, summary="Create Task")
def create_new_task(
    payload: TaskCreateInput,
    driver: Driver = Depends(get_db),
) -> TaskResponse:
    """Create a new task connected to a project."""
    return create_task(driver=driver, payload=payload)


@router.put("/{task_id}", response_model=TaskResponse, summary="Update Task")
def update_existing_task(
    task_id: str,
    payload: TaskUpdateInput,
    driver: Driver = Depends(get_db),
) -> TaskResponse:
    """Update title, project or status of a task."""
    return update_task(driver=driver, task_id=task_id, payload=payload)


@router.patch("/{task_id}/status", response_model=TaskResponse, summary="Update Task Status")
def update_task_status_endpoint(
    task_id: str,
    payload: TaskStatusUpdate,
    driver: Driver = Depends(get_db),
) -> TaskResponse:
    """Update workflow status of a task."""
    return update_task_status(driver=driver, task_id=task_id, payload=payload)


@router.delete("/{task_id}", response_model=TaskDeleteResponse, summary="Delete Task")
def delete_task_endpoint(
    task_id: str,
    driver: Driver = Depends(get_db),
) -> TaskDeleteResponse:
    """Delete a task node from the graph."""
    return delete_task(driver=driver, task_id=task_id)
