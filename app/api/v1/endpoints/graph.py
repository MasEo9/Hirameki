from fastapi import APIRouter, Depends
from neo4j import Driver

from app.api.deps import get_db
from app.schemas.graph import GraphResponse
from app.services.graph_service import get_graph_data

router = APIRouter()


@router.get("/graph", response_model=GraphResponse, summary="Get Force-Directed Graph Data")
def get_graph(driver: Driver = Depends(get_db)) -> GraphResponse:
    """Return nodes and relationships formatted for D3/force-directed graph visualization."""
    return get_graph_data(driver)
