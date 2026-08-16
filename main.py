from neo4j import GraphDatabase

URI = "neo4j://localhost:7687"
AUTH = ("neo4j", "andrewmason")

payloads = [
    {
    "id": "idea_8f73b2a5",
    "area": "home",
    "project": "security system",
    "content": "get totally off of reolink cloud",
    "tags": ["homelab"],
    "created_at": "2026-08-14T14:00:00Z",
},
    {
    "id": "idea_8f73b2a4",
    "area": "home",
    "project": "home library",
    "content": "wirering and plywood, gold for hardware.",
    "tags": ["woodworking", "electrical"],
    "created_at": "2026-08-14T15:00:00Z",
},
    {
    "id": "idea_8f73b2a1",
    "area": "hobby",
    "project": "wallpaper engine",
    "content": "dyanmic background similar to wallpaper engine",
    "tags": ["coding", "lua", "archlinux"],
    "created_at": "2026-08-14T14:00:00Z",
},
    {
    "id": "idea_8f73b2a6",
    "area": "hobby",
    "project": "arch lua config",
    "content": "update hyprland config to lua",
    "tags": ["coding", "lua", "archlinux"],
    "created_at": "2026-08-14T14:00:00Z",
},
    {
    "id": "idea_8f73b2a7",
    "area": "hobby",
    "project": "arch custom topbar",
    "content": "add a top bar to hyprland config, written in lua",
    "tags": ["coding", "lua", "archlinux"],
    "created_at": "2026-08-14T14:00:00Z",
},
    {
    "id": "idea_8f73b2a2",
    "area": "hobby",
    "project": "pomodoro timer",
    "content": "create a physical pomodoro timer",
    "tags": ["coding", "3d printing", "hardware"],
    "created_at": "2026-08-14T14:00:00Z",
},
    {
    "id": "idea_8f73b2a3",
    "area": "work",
    "project": "software factory",
    "content": "use agents with specific jobs to create a factory",
    "tags": ["coding", "agents", "ai"],
    "created_at": "2026-08-14T14:00:00Z",
},
]

driver = GraphDatabase.driver(URI, auth=AUTH)


def insert_idea(json_payload):
    # The exact same Cypher query, using $payload for the parameter
    cypher_query = """
        // Create or find the Area and Project
        MERGE (area:Area {name: $payload.area})
        MERGE (project:Project {name: $payload.project})
        MERGE (project)-[:PART_OF]->(area)

        // Create the Idea node using the ID and Content
        MERGE (idea:Idea {id: $payload.id})
        ON CREATE SET 
            idea.content = $payload.content,
            idea.created_at = $payload.created_at

        // Anchor the Idea to the Project
        MERGE (idea)-[:BELONGS_TO]->(project)

        // Unpack the tags array
        WITH idea, $payload.tags AS tags
        UNWIND tags AS tagName
            MERGE (tag:Tag {name: tagName})
            MERGE (idea)-[:HAS_TAG]->(tag)
    """

    with driver.session() as session:
        try:
            session.execute_write(lambda tx: tx.run(cypher_query, payload=json_payload))
            print("Successfully inserted idea into the graph!")
        except Exception as e:
            print(f"Error inserting into Neo4j: {e}")


if __name__ == "__main__":
    for p in payloads:
        insert_idea(p)
    driver.close()
