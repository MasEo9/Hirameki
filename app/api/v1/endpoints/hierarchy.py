from fastapi import APIRouter, Depends
from neo4j import Driver

from app.api.deps import get_db
from app.schemas.hierarchy import HierarchyResponse
from app.services.hierarchy_service import get_hierarchy_data

router = APIRouter()


@router.get("/hierarchy", response_model=HierarchyResponse, summary="Get Full Area Hierarchy")
def get_hierarchy(driver: Driver = Depends(get_db)) -> HierarchyResponse:
    """Retrieve full nested structure: Area -> Projects -> Ideas & Tasks."""
    return get_hierarchy_data(driver)
