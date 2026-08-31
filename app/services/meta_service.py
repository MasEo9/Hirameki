from neo4j import Driver

from app.schemas.meta import MetadataResponse, ProjectMeta, TagMeta


def get_metadata(driver: Driver) -> MetadataResponse:
    """Retrieve available areas, projects with areas, and tag frequencies."""
    with driver.session() as session:
        areas_res = session.run(
            "MATCH (a:Area) RETURN a.name as name ORDER BY name ASC"
        )
        areas = [r["name"] for r in areas_res if r["name"]]

        proj_res = session.run("""
            MATCH (p:Project)
            OPTIONAL MATCH (a:Area)-[:HAS_IDEA]->(:Idea)-[:BELONGS_TO]->(p)
            RETURN p.name as name, a.name as area
            ORDER BY name ASC
        """)
        projects = [
            ProjectMeta(name=r["name"], area=r["area"])
            for r in proj_res
            if r["name"]
        ]

        tags_res = session.run("""
            MATCH (t:Tag)
            OPTIONAL MATCH (p:Project)-[:HAS_TAG]->(t)
            RETURN t.name as name, count(p) as count
            ORDER BY count DESC, name ASC
        """)
        tags = [
            TagMeta(name=r["name"], count=r["count"])
            for r in tags_res
            if r["name"]
        ]

        return MetadataResponse(
            areas=areas,
            projects=projects,
            tags=tags,
        )
