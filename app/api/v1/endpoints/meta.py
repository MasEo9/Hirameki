from fastapi import APIRouter, Depends
from neo4j import Driver

from app.api.deps import get_db
from app.schemas.meta import MetadataResponse
from app.services.meta_service import get_metadata

router = APIRouter()


@router.get("/meta", response_model=MetadataResponse, summary="Get Metadata for Autocomplete & Filtering")
def get_meta(driver: Driver = Depends(get_db)) -> MetadataResponse:
    """Returns available areas, projects, and tags with frequencies."""
    return get_metadata(driver)
