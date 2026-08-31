from fastapi import APIRouter, Depends
from neo4j import Driver

from app.api.deps import get_db
from app.schemas.common import MessageResponse
from app.services.admin_service import clear_graph_database, seed_sample_data

router = APIRouter()


@router.post("/seed", response_model=MessageResponse, summary="Seed Sample Data")
def seed_data(driver: Driver = Depends(get_db)) -> MessageResponse:
    """Populate database with sample ideas, tasks, areas, projects, and tags."""
    return seed_sample_data(driver)


@router.post("/clear", response_model=MessageResponse, summary="Clear All Graph Data")
def clear_data(driver: Driver = Depends(get_db)) -> MessageResponse:
    """Clear all nodes and relationships from the database."""
    return clear_graph_database(driver)
