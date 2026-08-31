from typing import List
from fastapi import APIRouter, Depends, status
from neo4j import Driver

from app.api.deps import get_db
from app.schemas.project import (
    ProjectCreate,
    ProjectDeleteResponse,
    ProjectResponse,
    ProjectStatusResponse,
)
from app.schemas.task import TaskCreate, TaskResponse, TaskStatusUpdate
from app.services.project_service import (
    create_project,
    create_project_task,
    delete_project,
    get_all_projects,
    get_project_tasks,
    update_project_status,
)

router = APIRouter()


@router.get("", response_model=List[ProjectResponse], summary="List Projects")
def list_projects(driver: Driver = Depends(get_db)) -> List[ProjectResponse]:
    """Retrieve all projects with aggregated task and idea counts."""
    return get_all_projects(driver=driver)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED, summary="Create Project")
def create_new_project(
    payload: ProjectCreate,
    driver: Driver = Depends(get_db),
) -> ProjectResponse:
    """Create a new project node in the graph."""
    return create_project(driver=driver, payload=payload)


@router.delete("/{project_name}", response_model=ProjectDeleteResponse, summary="Delete Project")
def delete_project_endpoint(
    project_name: str,
    driver: Driver = Depends(get_db),
) -> ProjectDeleteResponse:
    """Delete a project and remove its graph connections."""
    return delete_project(driver=driver, project_name=project_name)


@router.patch("/{project_name}/status", response_model=ProjectStatusResponse, summary="Update Project Status")
def update_status(
    project_name: str,
    payload: TaskStatusUpdate,
    driver: Driver = Depends(get_db),
) -> ProjectStatusResponse:
    """Update workflow status of a project."""
    return update_project_status(
        driver=driver,
        project_name=project_name,
        payload=payload,
    )


@router.get("/{project_name}/tasks", response_model=List[TaskResponse], summary="Get Project Tasks")
def get_tasks(
    project_name: str,
    driver: Driver = Depends(get_db),
) -> List[TaskResponse]:
    """Retrieve all tasks under a specific project."""
    return get_project_tasks(driver=driver, project_name=project_name)


@router.post("/{project_name}/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED, summary="Create Task Under Project")
def create_task_under_project(
    project_name: str,
    payload: TaskCreate,
    driver: Driver = Depends(get_db),
) -> TaskResponse:
    """Create a task directly attached to a specified project."""
    return create_project_task(
        driver=driver,
        project_name=project_name,
        payload=payload,
    )
