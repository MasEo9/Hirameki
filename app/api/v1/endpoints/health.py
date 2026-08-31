from fastapi import APIRouter, Depends
from neo4j import Driver

from app.api.deps import get_db
from app.schemas.health import HealthResponse
from app.services.health_service import check_health

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Check Neo4j Database Health")
def health_check(driver: Driver = Depends(get_db)) -> HealthResponse:
    """Verify Neo4j connectivity and return active node/relationship metrics."""
    return check_health(driver)
