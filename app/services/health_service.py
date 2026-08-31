from neo4j import Driver
from app.core.config import settings
from app.schemas.health import HealthResponse


def check_health(driver: Driver) -> HealthResponse:
    """Run connectivity query against Neo4j and return summary metrics."""
    with driver.session() as session:
        result = session.run("""
            MATCH (n)
            OPTIONAL MATCH (n)-[r]->()
            RETURN count(DISTINCT n) as node_count, count(DISTINCT r) as rel_count
        """).single()
        
        return HealthResponse(
            status="connected",
            uri=settings.NEO4J_URI,
            node_count=result["node_count"] if result else 0,
            rel_count=result["rel_count"] if result else 0,
        )
