from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from neo4j import Driver

from app.api.deps import get_db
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
from app.services.idea_service import (
    add_idea_entry,
    attach_idea_project,
    consolidate_idea_entries,
    create_idea,
    delete_idea,
    delete_idea_entry,
    detach_idea_project,
    get_ideas,
    update_idea,
    update_idea_entry,
    update_idea_status,
)

router = APIRouter()


@router.get("", response_model=List[IdeaResponse], summary="List Ideas")
def list_ideas(
    tag: Optional[str] = Query(None, description="Filter by tag name"),
    area: Optional[str] = Query(None, description="Filter by area name"),
    project: Optional[str] = Query(None, description="Filter by project name"),
    status: Optional[str] = Query(None, description="Filter by workflow status"),
    search: Optional[str] = Query(None, description="Search term in content"),
    driver: Driver = Depends(get_db),
) -> List[IdeaResponse]:
    """Retrieve ideas matching filter criteria, sorted by creation date."""
    return get_ideas(
        driver=driver,
        tag=tag,
        area=area,
        project=project,
        status_filter=status,
        search=search,
    )


@router.post("", response_model=IdeaResponse, status_code=status.HTTP_201_CREATED, summary="Create Idea")
def create_new_idea(
    payload: IdeaCreate,
    driver: Driver = Depends(get_db),
) -> IdeaResponse:
    """Create a new idea connected to an Area, Project, and Tags."""
    return create_idea(driver=driver, payload=payload)


@router.put("/{idea_id}", response_model=IdeaResponse, summary="Update Idea")
def update_existing_idea(
    idea_id: str,
    payload: IdeaUpdate,
    driver: Driver = Depends(get_db),
) -> IdeaResponse:
    """Update content, status, project, area or tags for an idea."""
    return update_idea(driver=driver, idea_id=idea_id, payload=payload)


@router.patch("/{idea_id}/status", response_model=IdeaResponse, summary="Update Idea Status")
def update_idea_status_endpoint(
    idea_id: str,
    payload: IdeaStatusUpdate,
    driver: Driver = Depends(get_db),
) -> IdeaResponse:
    """Update workflow status of an idea."""
    return update_idea_status(driver=driver, idea_id=idea_id, payload=payload)


@router.post("/{idea_id}/projects", response_model=IdeaResponse, summary="Attach Project to Idea")
def attach_project_to_idea_endpoint(
    idea_id: str,
    payload: IdeaProjectAttach,
    driver: Driver = Depends(get_db),
) -> IdeaResponse:
    """Attach or create a project off this idea (One-to-Many)."""
    return attach_idea_project(driver=driver, idea_id=idea_id, payload=payload)


@router.delete("/{idea_id}/projects/{project_name}", response_model=IdeaResponse, summary="Detach Project from Idea")
def detach_project_from_idea_endpoint(
    idea_id: str,
    project_name: str,
    driver: Driver = Depends(get_db),
) -> IdeaResponse:
    """Detach a project relationship from this idea."""
    return detach_idea_project(driver=driver, idea_id=idea_id, project_name=project_name)


@router.post("/{idea_id}/entries", response_model=IdeaEntryResponse, status_code=status.HTTP_201_CREATED, summary="Add Idea Log Entry")
def add_idea_entry_endpoint(
    idea_id: str,
    payload: IdeaEntryCreate,
    driver: Driver = Depends(get_db),
) -> IdeaEntryResponse:
    """Append a timestamped evolution log entry to an idea."""
    return add_idea_entry(driver=driver, idea_id=idea_id, payload=payload)


@router.put("/{idea_id}/entries/{entry_id}", response_model=IdeaEntryResponse, summary="Update Idea Log Entry")
def update_idea_entry_endpoint(
    idea_id: str,
    entry_id: str,
    payload: IdeaEntryUpdate,
    driver: Driver = Depends(get_db),
) -> IdeaEntryResponse:
    """Update content of an existing log entry."""
    return update_idea_entry(
        driver=driver, idea_id=idea_id, entry_id=entry_id, payload=payload
    )


@router.post("/{idea_id}/entries/consolidate", response_model=IdeaEntryResponse, summary="Consolidate Idea Log Entries")
def consolidate_idea_entries_endpoint(
    idea_id: str,
    payload: IdeaEntryConsolidate,
    driver: Driver = Depends(get_db),
) -> IdeaEntryResponse:
    """Consolidate multiple entries into one updated log entry."""
    return consolidate_idea_entries(
        driver=driver, idea_id=idea_id, payload=payload
    )


@router.delete("/{idea_id}/entries/{entry_id}", response_model=IdeaEntryDeleteResponse, summary="Delete Idea Log Entry")
def delete_idea_entry_endpoint(
    idea_id: str,
    entry_id: str,
    driver: Driver = Depends(get_db),
) -> IdeaEntryDeleteResponse:
    """Delete a specific log entry from an idea."""
    return delete_idea_entry(driver=driver, idea_id=idea_id, entry_id=entry_id)


@router.delete("/{idea_id}", response_model=IdeaDeleteResponse, summary="Delete Idea")
def delete_idea_endpoint(
    idea_id: str,
    driver: Driver = Depends(get_db),
) -> IdeaDeleteResponse:
    """Delete an idea and its log entries, and clean up orphaned tags."""
    return delete_idea(driver=driver, idea_id=idea_id)
