import logging
from typing import Optional
from fastapi import HTTPException, status
from neo4j import Driver, GraphDatabase

from app.core.config import settings

logger = logging.getLogger("neo4j_app")

_driver: Optional[Driver] = None


def init_db_driver() -> Optional[Driver]:
    """Initialize the singleton Neo4j driver instance."""
    global _driver
    try:
        _driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
        _driver.verify_connectivity()
        logger.info(f"Connected to Neo4j at {settings.NEO4J_URI}")
        return _driver
    except Exception as e:
        logger.warning(f"Failed to connect to Neo4j at {settings.NEO4J_URI}: {e}")
        return None


def close_db_driver() -> None:
    """Close the Neo4j driver connection."""
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None
        logger.info("Neo4j connection closed.")


def get_driver() -> Driver:
    """Dependency helper to get the active Neo4j driver."""
    global _driver
    if _driver is None:
        # Attempt to reconnect if not initialized
        _driver = init_db_driver()
        
    if _driver is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection not available",
        )
    return _driver
