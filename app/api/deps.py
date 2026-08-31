from typing import Generator
from neo4j import Driver, Session
from app.core.database import get_driver


def get_db() -> Driver:
    """Dependency provider for Neo4j Driver."""
    return get_driver()


def get_db_session() -> Generator[Session, None, None]:
    """Dependency provider for Neo4j Session with automatic closure."""
    driver = get_driver()
    with driver.session() as session:
        yield session
