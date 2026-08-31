import datetime
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from neo4j import Driver

from app.schemas.idea import (
    IdeaCreate,
    IdeaDeleteResponse,
    IdeaEntryConsolidate,
    IdeaEntryCreate,
    IdeaEntryDeleteResponse,
    IdeaEntryResponse,
    IdeaEntryUpdate,
    IdeaProjectAttach,
    IdeaResponse,
    IdeaStatusUpdate,
    IdeaUpdate,
)


def get_ideas(
    driver: Driver,
    tag: Optional[str] = None,
    area: Optional[str] = None,
    project: Optional[str] = None,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
) -> List[IdeaResponse]:
    """Retrieve ideas matching filter criteria."""
    query = """
    MATCH (idea:Idea)
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (idea)-[:BELONGS_TO]->(project:Project)
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag_p:Tag)
    OPTIONAL MATCH (idea)-[:HAS_TAG]->(tag_i:Tag)
    OPTIONAL MATCH (idea)-[:HAS_ENTRY]->(entry:Entry)
    WITH idea, area,
         [p IN collect(DISTINCT project.name) WHERE p IS NOT NULL] AS projects,
         [t IN collect(DISTINCT coalesce(tag_p.name, tag_i.name)) WHERE t IS NOT NULL] AS tags,
         [e IN collect(DISTINCT CASE WHEN entry IS NOT NULL THEN {id: entry.id, content: entry.content, created_at: entry.created_at} END) WHERE e IS NOT NULL] AS entries
    WHERE ($search IS NULL OR toLower(idea.content) CONTAINS toLower($search) OR any(e IN entries WHERE toLower(e.content) CONTAINS toLower($search)))
      AND ($tag IS NULL OR $tag IN tags)
      AND ($area IS NULL OR area.name = $area)
      AND ($project IS NULL OR $project IN projects)
      AND ($status IS NULL OR coalesce(idea.status, 'backlog') = $status)
    RETURN idea.id as id, idea.content as content, idea.created_at as created_at,
           coalesce(idea.status, 'backlog') as status,
           area.name as area, projects, tags, entries
    ORDER BY idea.created_at DESC
    """

    with driver.session() as session:
        results = session.run(
            query,
            search=search,
            tag=tag,
            area=area,
            project=project,
            status=status_filter,
        )
        ideas: List[IdeaResponse] = []
        for r in results:
            raw_entries = r["entries"] or []
            sorted_entries = sorted(
                [
                    IdeaEntryResponse(
                        id=e.get("id") or "",
                        content=e.get("content") or "",
                        created_at=e.get("created_at") or "",
                    )
                    for e in raw_entries
                    if e and e.get("id")
                ],
                key=lambda x: x.created_at,
            )
            projs = [p for p in (r["projects"] or []) if p]
            primary_proj = projs[0] if projs else None
            ideas.append(
                IdeaResponse(
                    id=r["id"] or "",
                    content=r["content"] or "",
                    created_at=r["created_at"] or "",
                    status=r["status"] or "backlog",
                    area=r["area"],
                    project=primary_proj,
                    projects=projs,
                    tags=r["tags"] or [],
                    entries=sorted_entries,
                )
            )
        return ideas


def create_idea(driver: Driver, payload: IdeaCreate) -> IdeaResponse:
    """Create a new idea connected primarily to an Area, with optional project(s), tags and research notes."""
    idea_id = payload.id if payload.id else f"idea_{uuid.uuid4().hex[:8]}"
    created_at = (
        payload.created_at
        or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    status_val = (
        payload.status
        if payload.status in ["backlog", "todo", "in_progress", "done"]
        else "backlog"
    )

    clean_area = payload.area.strip().lower()
    
    # Gather all clean project names (supporting 1-to-many)
    projs_set = set()
    if payload.project and payload.project.strip():
        projs_set.add(payload.project.strip().lower())
    for p in payload.projects:
        if p and p.strip():
            projs_set.add(p.strip().lower())
    clean_projects = sorted(list(projs_set))

    clean_tags = [t.strip().lower().lstrip("#") for t in payload.tags if t.strip()]

    entries_data = []
    for entry in payload.entries:
        if entry.content.strip():
            entries_data.append(
                {
                    "id": f"entry_{uuid.uuid4().hex[:8]}",
                    "content": entry.content.strip(),
                    "created_at": (
                        entry.created_at
                        or datetime.datetime.now(datetime.timezone.utc).strftime(
                            "%Y-%m-%dT%H:%M:%SZ"
                        )
                    ),
                }
            )

    data = {
        "id": idea_id,
        "area": clean_area,
        "projects": clean_projects,
        "content": payload.content.strip(),
        "tags": clean_tags,
        "status": status_val,
        "created_at": created_at,
        "entries": entries_data,
    }

    cypher_query = """
        // 1. Create or find Area
        MERGE (area:Area {name: $payload.area})

        // 2. Create or update Idea node
        MERGE (idea:Idea {id: $payload.id})
        SET idea.content = $payload.content,
            idea.created_at = $payload.created_at,
            idea.status = $payload.status

        // 3. Core relationship: Area -> Idea
        MERGE (area)-[:HAS_IDEA]->(idea)

        // 4. One-to-Many: connect Idea -> Projects if provided
        WITH idea, $payload.projects AS projs, $payload.tags AS tags, $payload.entries AS entries
        FOREACH (projName IN projs |
            MERGE (project:Project {name: projName})
            MERGE (idea)-[:BELONGS_TO]->(project)
        )

        // 5. Connect tags to Idea
        WITH idea, projs, tags, entries
        FOREACH (tagName IN tags |
            MERGE (tag:Tag {name: tagName})
            MERGE (idea)-[:HAS_TAG]->(tag)
        )

        // 6. Add initial research / evolution entries to Idea
        WITH idea, entries
        FOREACH (entryItem IN entries |
            CREATE (entry:Entry {id: entryItem.id, content: entryItem.content, created_at: entryItem.created_at})
            CREATE (idea)-[:HAS_ENTRY]->(entry)
        )

        RETURN idea.id as id
    """

    with driver.session() as session:
        session.run(cypher_query, payload=data)

    primary_proj = clean_projects[0] if clean_projects else None
    return IdeaResponse(
        id=data["id"],
        content=data["content"],
        created_at=data["created_at"],
        status=data["status"],
        area=data["area"],
        project=primary_proj,
        projects=clean_projects,
        tags=data["tags"],
        entries=[IdeaEntryResponse(**e) for e in entries_data],
    )


def update_idea(driver: Driver, idea_id: str, payload: IdeaUpdate) -> IdeaResponse:
    """Update existing idea content, status, projects, area and tags."""
    clean_area = payload.area.strip().lower()
    
    projs_set = set()
    if payload.project and payload.project.strip():
        projs_set.add(payload.project.strip().lower())
    for p in payload.projects:
        if p and p.strip():
            projs_set.add(p.strip().lower())
    clean_projects = sorted(list(projs_set))

    clean_tags = [t.strip().lower().lstrip("#") for t in payload.tags if t.strip()]
    status_val = (
        payload.status
        if payload.status in ["backlog", "todo", "in_progress", "done"]
        else "backlog"
    )

    data = {
        "id": idea_id,
        "area": clean_area,
        "projects": clean_projects,
        "content": payload.content.strip(),
        "tags": clean_tags,
        "status": status_val,
    }

    cypher_query = """
        MATCH (idea:Idea {id: $payload.id})

        // Detach old Area, Project, and direct Idea Tag relations
        OPTIONAL MATCH (:Area)-[r_area:HAS_IDEA]->(idea)
        OPTIONAL MATCH (idea)-[r_proj:BELONGS_TO]->(:Project)
        OPTIONAL MATCH (idea)-[r_tag:HAS_TAG]->(:Tag)
        DELETE r_area, r_proj, r_tag

        WITH idea
        // Update content & status
        SET idea.content = $payload.content,
            idea.status = $payload.status

        // Reconnect Area -> Idea
        MERGE (area:Area {name: $payload.area})
        MERGE (area)-[:HAS_IDEA]->(idea)

        // Connect Idea -> Projects
        WITH idea, $payload.projects AS projs, $payload.tags AS tags
        FOREACH (projName IN projs |
            MERGE (project:Project {name: projName})
            MERGE (idea)-[:BELONGS_TO]->(project)
        )

        // Connect tags to Idea
        WITH idea, tags
        FOREACH (tagName IN tags |
            MERGE (tag:Tag {name: tagName})
            MERGE (idea)-[:HAS_TAG]->(tag)
        )

        WITH idea
        OPTIONAL MATCH (idea)-[:HAS_ENTRY]->(entry:Entry)
        WITH idea, [e IN collect(DISTINCT CASE WHEN entry IS NOT NULL THEN {id: entry.id, content: entry.content, created_at: entry.created_at} END) WHERE e IS NOT NULL] AS entries
        RETURN idea.id as id, idea.created_at as created_at, coalesce(idea.status, 'backlog') as status, entries
    """

    with driver.session() as session:
        result = session.run(cypher_query, payload=data).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Idea not found"
            )
        created_at = result["created_at"] or ""
        status_result = result["status"] or "backlog"
        raw_entries = result["entries"] or []
        entries = sorted(
            [
                IdeaEntryResponse(
                    id=e["id"], content=e["content"], created_at=e["created_at"]
                )
                for e in raw_entries
                if e and e.get("id")
            ],
            key=lambda x: x.created_at,
        )

    primary_proj = clean_projects[0] if clean_projects else None
    return IdeaResponse(
        id=idea_id,
        content=data["content"],
        created_at=created_at,
        status=status_result,
        area=data["area"],
        project=primary_proj,
        projects=clean_projects,
        tags=data["tags"],
        entries=entries,
    )


def attach_idea_project(
    driver: Driver, idea_id: str, payload: IdeaProjectAttach
) -> IdeaResponse:
    """Attach/create a project connected to an idea (One-to-Many)."""
    clean_proj = payload.project_name.strip().lower()
    if not clean_proj:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project name cannot be empty",
        )

    query = """
    MATCH (idea:Idea {id: $idea_id})
    MERGE (project:Project {name: $proj_name})
    MERGE (idea)-[:BELONGS_TO]->(project)
    
    WITH idea
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (idea)-[:BELONGS_TO]->(p:Project)
    OPTIONAL MATCH (p)-[:HAS_TAG]->(tag_p:Tag)
    OPTIONAL MATCH (idea)-[:HAS_TAG]->(tag_i:Tag)
    OPTIONAL MATCH (idea)-[:HAS_ENTRY]->(entry:Entry)
    WITH idea, area,
         [proj IN collect(DISTINCT p.name) WHERE proj IS NOT NULL] AS projects,
         [t IN collect(DISTINCT coalesce(tag_p.name, tag_i.name)) WHERE t IS NOT NULL] AS tags,
         [e IN collect(DISTINCT CASE WHEN entry IS NOT NULL THEN {id: entry.id, content: entry.content, created_at: entry.created_at} END) WHERE e IS NOT NULL] AS entries
    RETURN idea.id as id, idea.content as content, idea.created_at as created_at,
           coalesce(idea.status, 'backlog') as status,
           area.name as area, projects, tags, entries
    """
    with driver.session() as session:
        result = session.run(query, idea_id=idea_id, proj_name=clean_proj).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Idea not found"
            )
        raw_entries = result["entries"] or []
        entries = sorted(
            [
                IdeaEntryResponse(
                    id=e["id"], content=e["content"], created_at=e["created_at"]
                )
                for e in raw_entries
                if e and e.get("id")
            ],
            key=lambda x: x.created_at,
        )
        projs = [p for p in (result["projects"] or []) if p]
        return IdeaResponse(
            id=result["id"],
            content=result["content"] or "",
            created_at=result["created_at"] or "",
            status=result["status"] or "backlog",
            area=result["area"],
            project=projs[0] if projs else None,
            projects=projs,
            tags=result["tags"] or [],
            entries=entries,
        )


def detach_idea_project(
    driver: Driver, idea_id: str, project_name: str
) -> IdeaResponse:
    """Detach a project from an idea."""
    clean_proj = project_name.strip().lower()
    query = """
    MATCH (idea:Idea {id: $idea_id})-[r:BELONGS_TO]->(project:Project {name: $proj_name})
    DELETE r
    WITH idea
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (idea)-[:BELONGS_TO]->(p:Project)
    OPTIONAL MATCH (p)-[:HAS_TAG]->(tag_p:Tag)
    OPTIONAL MATCH (idea)-[:HAS_TAG]->(tag_i:Tag)
    OPTIONAL MATCH (idea)-[:HAS_ENTRY]->(entry:Entry)
    WITH idea, area,
         [proj IN collect(DISTINCT p.name) WHERE proj IS NOT NULL] AS projects,
         [t IN collect(DISTINCT coalesce(tag_p.name, tag_i.name)) WHERE t IS NOT NULL] AS tags,
         [e IN collect(DISTINCT CASE WHEN entry IS NOT NULL THEN {id: entry.id, content: entry.content, created_at: entry.created_at} END) WHERE e IS NOT NULL] AS entries
    RETURN idea.id as id, idea.content as content, idea.created_at as created_at,
           coalesce(idea.status, 'backlog') as status,
           area.name as area, projects, tags, entries
    """
    with driver.session() as session:
        result = session.run(query, idea_id=idea_id, proj_name=clean_proj).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Idea not found"
            )
        raw_entries = result["entries"] or []
        entries = sorted(
            [
                IdeaEntryResponse(
                    id=e["id"], content=e["content"], created_at=e["created_at"]
                )
                for e in raw_entries
                if e and e.get("id")
            ],
            key=lambda x: x.created_at,
        )
        projs = [p for p in (result["projects"] or []) if p]
        return IdeaResponse(
            id=result["id"],
            content=result["content"] or "",
            created_at=result["created_at"] or "",
            status=result["status"] or "backlog",
            area=result["area"],
            project=projs[0] if projs else None,
            projects=projs,
            tags=result["tags"] or [],
            entries=entries,
        )


def update_idea_status(
    driver: Driver, idea_id: str, payload: IdeaStatusUpdate
) -> IdeaResponse:
    """Update workflow status of an idea."""
    query = """
    MATCH (idea:Idea {id: $idea_id})
    SET idea.status = $status
    WITH idea
    OPTIONAL MATCH (area:Area)-[:HAS_IDEA]->(idea)
    OPTIONAL MATCH (idea)-[:BELONGS_TO]->(project:Project)
    OPTIONAL MATCH (project)-[:HAS_TAG]->(tag_p:Tag)
    OPTIONAL MATCH (idea)-[:HAS_TAG]->(tag_i:Tag)
    OPTIONAL MATCH (idea)-[:HAS_ENTRY]->(entry:Entry)
    WITH idea, area,
         [p IN collect(DISTINCT project.name) WHERE p IS NOT NULL] AS projects,
         [t IN collect(DISTINCT coalesce(tag_p.name, tag_i.name)) WHERE t IS NOT NULL] AS tags,
         [e IN collect(DISTINCT CASE WHEN entry IS NOT NULL THEN {id: entry.id, content: entry.content, created_at: entry.created_at} END) WHERE e IS NOT NULL] AS entries
    RETURN idea.id as id, idea.content as content, idea.created_at as created_at,
           coalesce(idea.status, 'backlog') as status,
           area.name as area, projects, tags, entries
    """
    with driver.session() as session:
        result = session.run(query, idea_id=idea_id, status=payload.status).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Idea not found"
            )
        raw_entries = result["entries"] or []
        entries = sorted(
            [
                IdeaEntryResponse(
                    id=e["id"], content=e["content"], created_at=e["created_at"]
                )
                for e in raw_entries
                if e and e.get("id")
            ],
            key=lambda x: x.created_at,
        )
        projs = [p for p in (result["projects"] or []) if p]
        return IdeaResponse(
            id=result["id"],
            content=result["content"] or "",
            created_at=result["created_at"] or "",
            status=result["status"] or "backlog",
            area=result["area"],
            project=projs[0] if projs else None,
            projects=projs,
            tags=result["tags"] or [],
            entries=entries,
        )


def add_idea_entry(
    driver: Driver, idea_id: str, payload: IdeaEntryCreate
) -> IdeaEntryResponse:
    """Append a timestamped research note or evolution log entry to an idea."""
    entry_id = f"entry_{uuid.uuid4().hex[:8]}"
    created_at = (
        payload.created_at
        or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )

    query = """
    MATCH (idea:Idea {id: $idea_id})
    CREATE (entry:Entry {id: $entry_id, content: $content, created_at: $created_at})
    CREATE (idea)-[:HAS_ENTRY]->(entry)
    RETURN entry.id as id, entry.content as content, entry.created_at as created_at
    """
    with driver.session() as session:
        result = session.run(
            query,
            idea_id=idea_id,
            entry_id=entry_id,
            content=payload.content.strip(),
            created_at=created_at,
        ).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Idea not found"
            )
        return IdeaEntryResponse(
            id=result["id"],
            content=result["content"],
            created_at=result["created_at"],
        )


def update_idea_entry(
    driver: Driver, idea_id: str, entry_id: str, payload: IdeaEntryUpdate
) -> IdeaEntryResponse:
    """Update content of an existing research note / entry."""
    query = """
    MATCH (idea:Idea {id: $idea_id})-[r:HAS_ENTRY]->(entry:Entry {id: $entry_id})
    SET entry.content = $content
    RETURN entry.id as id, entry.content as content, entry.created_at as created_at
    """
    with driver.session() as session:
        result = session.run(
            query,
            idea_id=idea_id,
            entry_id=entry_id,
            content=payload.content.strip(),
        ).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Entry not found on idea",
            )
        return IdeaEntryResponse(
            id=result["id"],
            content=result["content"],
            created_at=result["created_at"] or "",
        )


def consolidate_idea_entries(
    driver: Driver, idea_id: str, payload: IdeaEntryConsolidate
) -> IdeaEntryResponse:
    """Consolidate/merge a group of entries into a single updated entry."""
    new_id = f"entry_{uuid.uuid4().hex[:8]}"
    created_at = (
        payload.created_at
        or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    query = """
    MATCH (idea:Idea {id: $idea_id})
    OPTIONAL MATCH (idea)-[r:HAS_ENTRY]->(entry:Entry)
    WHERE entry.id IN $entry_ids
    DETACH DELETE entry
    WITH idea
    CREATE (new_entry:Entry {id: $new_id, content: $content, created_at: $created_at})
    CREATE (idea)-[:HAS_ENTRY]->(new_entry)
    RETURN new_entry.id as id, new_entry.content as content, new_entry.created_at as created_at
    """
    with driver.session() as session:
        result = session.run(
            query,
            idea_id=idea_id,
            entry_ids=payload.entry_ids,
            new_id=new_id,
            content=payload.content.strip(),
            created_at=created_at,
        ).single()
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Failed to consolidate entries",
            )
        return IdeaEntryResponse(
            id=result["id"],
            content=result["content"],
            created_at=result["created_at"] or "",
        )


def delete_idea_entry(
    driver: Driver, idea_id: str, entry_id: str
) -> IdeaEntryDeleteResponse:
    """Delete a research note / log entry associated with an idea."""
    query = """
    MATCH (idea:Idea {id: $idea_id})-[r:HAS_ENTRY]->(entry:Entry {id: $entry_id})
    DETACH DELETE entry
    RETURN count(entry) as deleted_count
    """
    with driver.session() as session:
        result = session.run(query, idea_id=idea_id, entry_id=entry_id).single()
        if not result or result["deleted_count"] == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Entry not found on idea",
            )
    return IdeaEntryDeleteResponse(
        status="deleted", idea_id=idea_id, entry_id=entry_id
    )


def delete_idea(driver: Driver, idea_id: str) -> IdeaDeleteResponse:
    """Delete an idea, all associated entries, and prune orphaned tags."""
    query = """
    MATCH (idea:Idea {id: $idea_id})
    OPTIONAL MATCH (idea)-[:HAS_ENTRY]->(entry:Entry)
    DETACH DELETE entry, idea
    RETURN count(idea) as deleted_count
    """
    with driver.session() as session:
        result = session.run(query, idea_id=idea_id).single()
        if not result or result["deleted_count"] == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Idea not found"
            )

        # Prune dangling tags without relationships to Project or Idea
        session.run("""
            MATCH (tag:Tag)
            WHERE NOT (tag)<-[:HAS_TAG]-(:Project) AND NOT (tag)<-[:HAS_TAG]-(:Idea)
            DELETE tag
        """)

    return IdeaDeleteResponse(status="deleted", id=idea_id)
