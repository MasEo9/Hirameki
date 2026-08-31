from neo4j import Driver

from app.data.sample_data import SAMPLE_PAYLOADS
from app.schemas.common import MessageResponse


def seed_sample_data(driver: Driver) -> MessageResponse:
    """Populate database with demo data."""
    cypher_query = """
        MERGE (area:Area {name: $payload.area})
        MERGE (idea:Idea {id: $payload.id})
        SET idea.content = $payload.content,
            idea.created_at = $payload.created_at,
            idea.status = $payload.status

        MERGE (area)-[:HAS_IDEA]->(idea)

        MERGE (project:Project {name: $payload.project})
        MERGE (idea)-[:BELONGS_TO]->(project)

        // Clear existing entries, tags, and tasks on re-seed
        WITH project, idea, $payload.tags AS tags, $payload.entries AS entries, coalesce($payload.tasks, []) AS tasks
        OPTIONAL MATCH (idea)-[r_entry:HAS_ENTRY]->(e:Entry)
        OPTIONAL MATCH (project)-[r_tag:HAS_TAG]->(:Tag)
        OPTIONAL MATCH (project)-[r_task:HAS_TASK]->(t:Task)
        DETACH DELETE e, t
        DELETE r_tag

        // Add tags to project
        WITH project, idea, tags, entries, tasks
        FOREACH (tagName IN tags |
            MERGE (tag:Tag {name: tagName})
            MERGE (project)-[:HAS_TAG]->(tag)
        )

        // Add tasks to project
        WITH project, idea, entries, tasks
        FOREACH (taskItem IN tasks |
            CREATE (t:Task {id: taskItem.id, title: taskItem.title, name: taskItem.title, status: taskItem.status, created_at: taskItem.created_at})
            CREATE (project)-[:HAS_TASK]->(t)
        )

        // Add entries to idea
        WITH idea, entries
        FOREACH (entryItem IN entries |
            CREATE (entry:Entry {id: entryItem.id, content: entryItem.content, created_at: entryItem.created_at})
            CREATE (idea)-[:HAS_ENTRY]->(entry)
        )
    """
    with driver.session() as session:
        for p in SAMPLE_PAYLOADS:
            session.run(cypher_query, payload=p)

    return MessageResponse(
        status="success",
        message=f"Seeded {len(SAMPLE_PAYLOADS)} sample ideas with evolution entries and tasks.",
    )


def clear_graph_database(driver: Driver) -> MessageResponse:
    """Clear all nodes and relationships from Neo4j."""
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
    return MessageResponse(
        status="success",
        message="Graph database cleared.",
    )
