from typing import Any, Dict
from neo4j import Driver

from app.schemas.hierarchy import (
    HierarchyArea,
    HierarchyIdea,
    HierarchyProject,
    HierarchyResponse,
    HierarchyTask,
)
from app.schemas.idea import IdeaEntryResponse


def get_hierarchy_data(driver: Driver) -> HierarchyResponse:
    """Retrieve full nested structure: Area -> Projects -> Ideas & Tasks."""
    query = """
    MATCH (area:Area)
    OPTIONAL MATCH (area)-[:HAS_IDEA]->(idea:Idea)
    OPTIONAL MATCH (idea)-[:BELONGS_TO]->(project:Project)
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag_p:Tag)
    OPTIONAL MATCH (idea)-[:HAS_TAG]->(tag_i:Tag)
    OPTIONAL MATCH (project)-[:HAS_TASK]->(task:Task)
    OPTIONAL MATCH (idea)-[:HAS_ENTRY]->(entry:Entry)
    RETURN area.name as area, project.name as project, 
           idea.id as idea_id, idea.content as idea_content, idea.created_at as idea_created_at,
           coalesce(idea.status, 'backlog') as idea_status,
           coalesce(tag_p.name, tag_i.name) as tag_name,
           task.id as task_id, coalesce(task.title, task.name, '') as task_title, coalesce(task.status, 'todo') as task_status, coalesce(task.created_at, '') as task_created_at,
           entry.id as entry_id, entry.content as entry_content, entry.created_at as entry_created_at
    ORDER BY area ASC, project ASC, idea_created_at DESC
    """
    with driver.session() as session:
        results = session.run(query)
        areas_dict: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for r in results:
            area_name = r["area"]
            if not area_name:
                continue
            if area_name not in areas_dict:
                areas_dict[area_name] = {}

            proj_name = r["project"] or "(Ideas)"
            if proj_name not in areas_dict[area_name]:
                areas_dict[area_name][proj_name] = {
                    "ideas": {},
                    "tasks": {},
                }

            idea_id = r["idea_id"]
            if idea_id:
                if idea_id not in areas_dict[area_name][proj_name]["ideas"]:
                    areas_dict[area_name][proj_name]["ideas"][idea_id] = {
                        "id": idea_id,
                        "content": r["idea_content"] or "",
                        "created_at": r["idea_created_at"] or "",
                        "status": r["idea_status"] or "backlog",
                        "tags": set(),
                        "entries": {},
                    }
                if r["tag_name"]:
                    areas_dict[area_name][proj_name]["ideas"][idea_id]["tags"].add(
                        r["tag_name"]
                    )
                if r["entry_id"]:
                    areas_dict[area_name][proj_name]["ideas"][idea_id]["entries"][
                        r["entry_id"]
                    ] = {
                        "id": r["entry_id"],
                        "content": r["entry_content"] or "",
                        "created_at": r["entry_created_at"] or "",
                    }

            if r["task_id"]:
                areas_dict[area_name][proj_name]["tasks"][r["task_id"]] = {
                    "id": r["task_id"],
                    "title": r["task_title"],
                    "status": r["task_status"],
                    "created_at": r["task_created_at"],
                }

        hierarchy_areas = []
        for a_name in sorted(areas_dict.keys()):
            projects_list = []
            for p_name in sorted(areas_dict[a_name].keys()):
                ideas_list = []
                for i_id, i_data in areas_dict[a_name][p_name]["ideas"].items():
                    sorted_entries = sorted(
                        [
                            IdeaEntryResponse(
                                id=e["id"],
                                content=e["content"],
                                created_at=e["created_at"],
                            )
                            for e in i_data["entries"].values()
                        ],
                        key=lambda x: x.created_at,
                    )
                    ideas_list.append(
                        HierarchyIdea(
                            id=i_data["id"],
                            content=i_data["content"],
                            created_at=i_data["created_at"],
                            status=i_data["status"],
                            tags=sorted(list(i_data["tags"])),
                            entries=sorted_entries,
                        )
                    )
                tasks_list = sorted(
                    [
                        HierarchyTask(
                            id=t["id"],
                            title=t["title"],
                            status=t["status"],
                            created_at=t["created_at"],
                        )
                        for t in areas_dict[a_name][p_name]["tasks"].values()
                    ],
                    key=lambda x: x.created_at,
                )
                if ideas_list or tasks_list:
                    projects_list.append(
                        HierarchyProject(
                            name=p_name,
                            ideas=ideas_list,
                            tasks=tasks_list,
                        )
                    )
            hierarchy_areas.append(
                HierarchyArea(
                    name=a_name,
                    projects=projects_list,
                )
            )
        return HierarchyResponse(areas=hierarchy_areas)
