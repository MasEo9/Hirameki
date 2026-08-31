import datetime
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from neo4j import Driver

from app.schemas.project import (
    ProjectCreate,
    ProjectDeleteResponse,
    ProjectResponse,
    ProjectStatusResponse,
)
from app.schemas.task import TaskCreate, TaskResponse, TaskStatusUpdate


def get_all_projects(driver: Driver) -> List[ProjectResponse]:
    """Retrieve all projects with aggregated task and idea metrics."""
    query = """
    MATCH (project:Project)
    OPTIONAL MATCH (idea:Idea)-[:BELONGS_TO]->(project)
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    WITH project, area, [i IN collect(DISTINCT idea.content) WHERE i IS NOT NULL] AS ideas
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag:Tag)
    WITH project, area, ideas, [t IN collect(DISTINCT tag.name) WHERE t IS NOT NULL] AS tags
    OPTIONAL MATCH (project)-[:HAS_TASK]->(task:Task)
    WITH project, area, ideas, tags, [t IN collect(DISTINCT task) WHERE t IS NOT NULL] AS tasks
    RETURN project.name as name, coalesce(project.status, 'backlog') as status,
           area.name as area, size(ideas) as ideas_count,
           size(tasks) as tasks_count,
           size([t IN tasks WHERE coalesce(t.status, 'backlog') = 'done']) as tasks_completed_count,
           tags, ideas
    ORDER BY project.name ASC
    """
    with driver.session() as session:
        results = session.run(query)
        return [
            ProjectResponse(
                name=r["name"],
                status=r["status"] or "backlog",
                area=r["area"],
                ideas_count=r["ideas_count"] or 0,
                tasks_count=r["tasks_count"] or 0,
                tasks_completed_count=r["tasks_completed_count"] or 0,
                tags=r["tags"] or [],
                ideas=r["ideas"] or [],
            )
            for r in results
        ]


def create_project(driver: Driver, payload: ProjectCreate) -> ProjectResponse:
    """Create a new formal project with area, tags, and optional linked idea."""
    clean_name = payload.name.strip().lower()
    clean_area = payload.area.strip().lower() if payload.area else None
    clean_tags = [t.strip().lower().lstrip("#") for t in payload.tags if t.strip()]
    status_val = (
        payload.status
        if payload.status in ["backlog", "todo", "in_progress", "done"]
        else "backlog"
    )

    query = """
    MERGE (project:Project {name: $proj_name})
    SET project.status = $status

    WITH project, $area AS area_name
    FOREACH (_ IN CASE WHEN area_name IS NOT NULL AND area_name <> '' THEN [1] ELSE [] END |
        MERGE (area:Area {name: area_name})
        MERGE (area)-[:HAS_PROJECT]->(project)
    )

    WITH project, $tags AS tags
    FOREACH (tagName IN tags |
        MERGE (tag:Tag {name: tagName})
        MERGE (project)-[:HAS_TAG]->(tag)
    )

    WITH project, $idea_id AS idea_id
    FOREACH (_ IN CASE WHEN idea_id IS NOT NULL AND idea_id <> '' THEN [1] ELSE [] END |
        MERGE (idea:Idea {id: idea_id})
        MERGE (idea)-[:BELONGS_TO]->(project)
    )

    WITH project
    OPTIONAL MATCH (idea:Idea)-[:BELONGS_TO]->(project)
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    WITH project, area, [i IN collect(DISTINCT idea.content) WHERE i IS NOT NULL] AS ideas
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag:Tag)
    WITH project, area, ideas, [t IN collect(DISTINCT tag.name) WHERE t IS NOT NULL] AS tags
    OPTIONAL MATCH (project)-[:HAS_TASK]->(task:Task)
    WITH project, area, ideas, tags, [t IN collect(DISTINCT task) WHERE t IS NOT NULL] AS tasks
    RETURN project.name as name, coalesce(project.status, 'backlog') as status,
           area.name as area, size(ideas) as ideas_count,
           size(tasks) as tasks_count,
           size([t IN tasks WHERE coalesce(t.status, 'backlog') = 'done']) as tasks_completed_count,
           tags, ideas
    """

    with driver.session() as session:
        result = session.run(
            query,
            proj_name=clean_name,
            area=clean_area,
            tags=clean_tags,
            idea_id=payload.idea_id,
            status=status_val,
        ).single()

        if not result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create project",
            )

        return ProjectResponse(
            name=result["name"],
            status=result["status"] or "backlog",
            area=result["area"] or clean_area,
            ideas_count=result["ideas_count"] or 0,
            tasks_count=result["tasks_count"] or 0,
            tasks_completed_count=result["tasks_completed_count"] or 0,
            tags=result["tags"] or clean_tags,
            ideas=result["ideas"] or [],
        )


def delete_project(driver: Driver, project_name: str) -> ProjectDeleteResponse:
    """Delete a project node and detach all links."""
    clean_name = project_name.strip().lower()
    query = """
    MATCH (project:Project {name: $proj_name})
    DETACH DELETE project
    RETURN count(project) as deleted_count
    """
    with driver.session() as session:
        result = session.run(query, proj_name=clean_name).single()
        if not result or result["deleted_count"] == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )

    return ProjectDeleteResponse(status="deleted", name=clean_name)


def update_project_status(
    driver: Driver, project_name: str, payload: TaskStatusUpdate
) -> ProjectStatusResponse:
    """Update workflow status of a project."""
    query = """
    MATCH (project:Project {name: $project_name})
    SET project.status = $status
    RETURN project.name as name, project.status as status
    """
    with driver.session() as session:
        result = session.run(
            query,
            project_name=project_name.strip().lower(),
            status=payload.status,
        ).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
            )
        return ProjectStatusResponse(
            name=result["name"],
            status=result["status"],
        )


def get_project_tasks(driver: Driver, project_name: str) -> List[TaskResponse]:
    """Retrieve all tasks under a specific project."""
    query = """
    MATCH (project:Project {name: $project_name})-[:HAS_TASK]->(task:Task)
    RETURN task.id as id, coalesce(task.title, task.name, '') as title,
           task.description as description,
           coalesce(task.status, 'todo') as status,
           coalesce(task.created_at, '') as created_at, project.name as project
    ORDER BY task.created_at ASC
    """
    with driver.session() as session:
        results = session.run(query, project_name=project_name.strip().lower())
        return [
            TaskResponse(
                id=r["id"] or "",
                title=r["title"] or "",
                description=r["description"],
                status=r["status"] or "todo",
                created_at=r["created_at"] or "",
                project=r["project"],
            )
            for r in results
        ]


def create_project_task(
    driver: Driver, project_name: str, payload: TaskCreate
) -> TaskResponse:
    """Create a task directly attached to a project."""
    task_id = f"task_{uuid.uuid4().hex[:8]}"
    created_at = (
        payload.created_at
        or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    status_val = (
        payload.status
        if payload.status in ["todo", "in_progress", "done"]
        else "todo"
    )
    clean_project = project_name.strip().lower()
    clean_title = payload.title.strip()
    description_val = payload.description.strip() if payload.description else None

    query = """
    MERGE (project:Project {name: $project_name})
    CREATE (task:Task {id: $task_id, title: $title, name: $title, description: $description, status: $status, created_at: $created_at})
    CREATE (project)-[:HAS_TASK]->(task)
    RETURN task.id as id, task.title as title, task.description as description, task.status as status, task.created_at as created_at, project.name as project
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
        )
