import datetime
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from neo4j import Driver

from app.schemas.task import (
    TaskCreateInput,
    TaskDeleteResponse,
    TaskResponse,
    TaskStatusUpdate,
    TaskUpdateInput,
)


def get_all_tasks(
    driver: Driver,
    project: Optional[str] = None,
    area: Optional[str] = None,
    tag: Optional[str] = None,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
) -> List[TaskResponse]:
    """Retrieve all tasks with optional filters."""
    query = """
    MATCH (task:Task)
    OPTIONAL MATCH (project:Project)-[:HAS_TASK]->(task)
    OPTIONAL MATCH (idea:Idea)-[:BELONGS_TO]->(project)
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag:Tag)
    WITH task, project, idea, area,
         [t IN collect(DISTINCT tag.name) WHERE t IS NOT NULL] AS tags
    WHERE ($search IS NULL OR toLower(coalesce(task.title, task.name, '')) CONTAINS toLower($search) OR toLower(coalesce(project.name, '')) CONTAINS toLower($search) OR toLower(coalesce(idea.content, '')) CONTAINS toLower($search))
      AND ($project IS NULL OR project.name = $project)
      AND ($area IS NULL OR area.name = $area)
      AND ($tag IS NULL OR $tag IN tags)
      AND ($status IS NULL OR coalesce(task.status, 'backlog') = $status)
    RETURN DISTINCT task.id as id, coalesce(task.title, task.name, 'Untitled Task') as title,
           task.description as description,
           coalesce(task.status, 'backlog') as status,
           coalesce(task.created_at, '') as created_at,
           project.name as project,
           area.name as area,
           idea.content as idea,
           idea.id as idea_id,
           tags
    ORDER BY created_at DESC
    """
    with driver.session() as session:
        results = session.run(
            query,
            search=search,
            project=project,
            area=area,
            tag=tag,
            status=status_filter,
        )
        return [
            TaskResponse(
                id=r["id"] or "",
                title=r["title"] or "",
                description=r["description"],
                status=r["status"] or "backlog",
                created_at=r["created_at"] or "",
                project=r["project"],
                area=r["area"],
                idea=r["idea"],
                idea_id=r["idea_id"],
                tags=r["tags"] or [],
            )
            for r in results
        ]


def create_task(driver: Driver, payload: TaskCreateInput) -> TaskResponse:
    """Create a new task connected to a project."""
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    created_at = (
        payload.created_at
        or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    status_val = (
        payload.status
        if payload.status in ["backlog", "todo", "in_progress", "done"]
        else "backlog"
    )
    clean_project = payload.project.strip().lower()
    clean_title = payload.title.strip()
    description_val = payload.description.strip() if payload.description else None

    query = """
    MERGE (project:Project {name: $project_name})
    CREATE (task:Task {id: $task_id, title: $title, name: $title, description: $description, status: $status, created_at: $created_at})
    CREATE (project)-[:HAS_TASK]->(task)
    WITH project, task
    OPTIONAL MATCH (idea:Idea)-[:BELONGS_TO]->(project)
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag:Tag)
    WITH task, project, idea, area,
         [t IN collect(DISTINCT tag.name) WHERE t IS NOT NULL] AS tags
    RETURN task.id as id, task.title as title, task.description as description, task.status as status, task.created_at as created_at,
           project.name as project, area.name as area, idea.content as idea, idea.id as idea_id, tags
    """
    with driver.session() as session:
        result = session.run(
            query,
            project_name=clean_project,
            task_id=task_id,
            title=clean_title,
            description=description_val,
            status=status_val,
            created_at=created_at,
        ).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create task",
            )
        return TaskResponse(
            id=result["id"],
            title=result["title"],
            description=result["description"],
            status=result["status"],
            created_at=result["created_at"],
            project=result["project"],
            area=result["area"],
            idea=result["idea"],
            idea_id=result["idea_id"],
            tags=result["tags"] or [],
        )


def update_task(
    driver: Driver, task_id: str, payload: TaskUpdateInput
) -> TaskResponse:
    """Update title, description, project or status of a task."""
    status_val = (
        payload.status
        if payload.status in ["backlog", "todo", "in_progress", "done"]
        else "backlog"
    )
    clean_title = payload.title.strip()
    description_val = payload.description.strip() if payload.description else None
    clean_project = payload.project.strip().lower() if payload.project else None

    query = """
    MATCH (task:Task {id: $task_id})
    SET task.title = $title, task.name = $title, task.description = $description, task.status = $status

    WITH task, $project_name AS proj_name
    OPTIONAL MATCH (old_proj:Project)-[r:HAS_TASK]->(task)
    WHERE proj_name IS NOT NULL AND proj_name <> '' AND old_proj.name <> proj_name
    DELETE r

    WITH task, proj_name
    FOREACH (_ IN CASE WHEN proj_name IS NOT NULL AND proj_name <> '' THEN [1] ELSE [] END |
        MERGE (p:Project {name: proj_name})
        MERGE (p)-[:HAS_TASK]->(task)
    )

    WITH task
    OPTIONAL MATCH (project:Project)-[:HAS_TASK]->(task)
    OPTIONAL MATCH (idea:Idea)-[:BELONGS_TO]->(project)
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag:Tag)
    WITH task, project, idea, area,
         [t IN collect(DISTINCT tag.name) WHERE t IS NOT NULL] AS tags
    RETURN task.id as id, coalesce(task.title, task.name, '') as title, task.description as description, task.status as status,
           coalesce(task.created_at, '') as created_at,
           project.name as project, area.name as area, idea.content as idea, idea.id as idea_id, tags
    """
    with driver.session() as session:
        result = session.run(
            query,
            task_id=task_id,
            title=clean_title,
            description=description_val,
            status=status_val,
            project_name=clean_project,
        ).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )
        return TaskResponse(
            id=result["id"],
            title=result["title"],
            description=result["description"],
            status=result["status"],
            created_at=result["created_at"],
            project=result["project"],
            area=result["area"],
            idea=result["idea"],
            idea_id=result["idea_id"],
            tags=result["tags"] or [],
        )


def update_task_status(
    driver: Driver, task_id: str, payload: TaskStatusUpdate
) -> TaskResponse:
    """Update status of a task."""
    query = """
    MATCH (task:Task {id: $task_id})
    SET task.status = $status
    WITH task
    OPTIONAL MATCH (project:Project)-[:HAS_TASK]->(task)
    OPTIONAL MATCH (idea:Idea)-[:BELONGS_TO]->(project)
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag:Tag)
    WITH task, project, idea, area,
         [t IN collect(DISTINCT tag.name) WHERE t IS NOT NULL] AS tags
    RETURN task.id as id, coalesce(task.title, task.name, '') as title, task.description as description, task.status as status,
           coalesce(task.created_at, '') as created_at, project.name as project,
           area.name as area, idea.content as idea, idea.id as idea_id, tags
    """
    with driver.session() as session:
        result = session.run(query, task_id=task_id, status=payload.status).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )
        return TaskResponse(
            id=result["id"],
            title=result["title"] or "",
            description=result["description"],
            status=result["status"] or "backlog",
            created_at=result["created_at"] or "",
            project=result["project"],
            area=result["area"],
            idea=result["idea"],
            idea_id=result["idea_id"],
            tags=result["tags"] or [],
        )


def delete_task(driver: Driver, task_id: str) -> TaskDeleteResponse:
    """Delete a task."""
    query = """
    MATCH (task:Task {id: $task_id})
    DETACH DELETE task
    RETURN count(task) as deleted_count
    """
    with driver.session() as session:
        result = session.run(query, task_id=task_id).single()
        if not result or result["deleted_count"] == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
            )
    return TaskDeleteResponse(status="deleted", id=task_id)
