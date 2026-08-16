import os
import uuid
import datetime
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from neo4j import GraphDatabase, Driver

# Configuration
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "andrewmason")

driver: Optional[Driver] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global driver
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        driver.verify_connectivity()
        print(f"Connected to Neo4j at {NEO4J_URI}")
    except Exception as e:
        print(f"Failed to connect to Neo4j: {e}")
    yield
    if driver:
        driver.close()
        print("Neo4j connection closed.")

app = FastAPI(title="Neo4j Knowledge Graph API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class IdeaCreate(BaseModel):
    id: Optional[str] = None
    area: str = Field(..., min_length=1)
    project: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None

class IdeaUpdate(BaseModel):
    area: str
    project: str
    content: str
    tags: List[str] = Field(default_factory=list)

class IdeaResponse(BaseModel):
    id: str
    content: str
    created_at: str
    area: Optional[str] = None
    project: Optional[str] = None
    tags: List[str] = []

SAMPLE_PAYLOADS = [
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
        "content": "wiring and plywood, gold for hardware.",
        "tags": ["woodworking", "electrical"],
        "created_at": "2026-08-14T15:00:00Z",
    },
    {
        "id": "idea_8f73b2a1",
        "area": "hobby",
        "project": "wallpaper engine",
        "content": "dynamic background similar to wallpaper engine",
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

def get_driver() -> Driver:
    if driver is None:
        raise HTTPException(status_code=503, detail="Database connection not available")
    return driver

@app.get("/api/health")
def health_check():
    d = get_driver()
    with d.session() as session:
        result = session.run("""
            MATCH (n)
            OPTIONAL MATCH (n)-[r]->()
            RETURN count(DISTINCT n) as node_count, count(DISTINCT r) as rel_count
        """).single()
        return {
            "status": "connected",
            "uri": NEO4J_URI,
            "node_count": result["node_count"] if result else 0,
            "rel_count": result["rel_count"] if result else 0
        }

@app.get("/api/graph")
def get_graph():
    """Return nodes and relationships structured for force-directed graph visualizers."""
    d = get_driver()
    query = """
    MATCH (n)
    OPTIONAL MATCH (n)-[r]->(m)
    RETURN n, labels(n) as labels, r, type(r) as rel_type, m, labels(m) as m_labels
    """
    
    nodes_dict = {}
    links = []
    
    with d.session() as session:
        results = session.run(query)
        for record in results:
            n = record["n"]
            labels = record["labels"] or []
            label = labels[0] if labels else "Unknown"
            
            # Identify node ID
            if label == "Idea":
                node_id = f"idea:{n.get('id', str(n.element_id))}"
                node_name = n.get("content", "Untitled Idea")
                subtext = n.get("id", "")
            elif label == "Project":
                node_id = f"project:{n.get('name')}"
                node_name = n.get("name", "Untitled Project")
                subtext = "Project"
            elif label == "Area":
                node_id = f"area:{n.get('name')}"
                node_name = n.get("name", "Untitled Area")
                subtext = "Area"
            elif label == "Tag":
                node_id = f"tag:{n.get('name')}"
                node_name = f"#{n.get('name', 'tag')}"
                subtext = "Tag"
            else:
                node_id = f"node:{str(n.element_id)}"
                node_name = n.get("name") or n.get("content") or str(n.element_id)
                subtext = label
                
            if node_id not in nodes_dict:
                nodes_dict[node_id] = {
                    "id": node_id,
                    "label": label,
                    "name": node_name,
                    "subtext": subtext,
                    "properties": dict(n),
                }
            
            # Relationships
            r = record["r"]
            m = record["m"]
            if r is not None and m is not None:
                m_labels = record["m_labels"] or []
                m_label = m_labels[0] if m_labels else "Unknown"
                
                if m_label == "Idea":
                    target_id = f"idea:{m.get('id', str(m.element_id))}"
                elif m_label == "Project":
                    target_id = f"project:{m.get('name')}"
                elif m_label == "Area":
                    target_id = f"area:{m.get('name')}"
                elif m_label == "Tag":
                    target_id = f"tag:{m.get('name')}"
                else:
                    target_id = f"node:{str(m.element_id)}"
                
                rel_type = record["rel_type"] or "RELATED_TO"
                link_id = f"{node_id}->{rel_type}->{target_id}"
                
                links.append({
                    "id": link_id,
                    "source": node_id,
                    "target": target_id,
                    "type": rel_type,
                    "label": rel_type.replace("_", " ").title()
                })
                
    # Deduplicate links
    unique_links = []
    seen_links = set()
    for l in links:
        if l["id"] not in seen_links:
            seen_links.add(l["id"])
            unique_links.append(l)
            
    return {
        "nodes": list(nodes_dict.values()),
        "links": unique_links
    }

@app.get("/api/ideas", response_model=List[IdeaResponse])
def get_ideas(
    tag: Optional[str] = None,
    area: Optional[str] = None,
    project: Optional[str] = None,
    search: Optional[str] = None,
):
    d = get_driver()
    query = """
    MATCH (idea:Idea)
    OPTIONAL MATCH (idea)-[:BELONGS_TO]->(project:Project)
    OPTIONAL MATCH (project)-[:PART_OF]->(area:Area)
    OPTIONAL MATCH (idea)-[:HAS_TAG]->(tag:Tag)
    WITH idea, project, area, collect(DISTINCT tag.name) as tags
    WHERE ($search IS NULL OR toLower(idea.content) CONTAINS toLower($search))
      AND ($tag IS NULL OR $tag IN tags)
      AND ($area IS NULL OR area.name = $area)
      AND ($project IS NULL OR project.name = $project)
    RETURN idea.id as id, idea.content as content, idea.created_at as created_at,
           area.name as area, project.name as project, tags
    ORDER BY idea.created_at DESC
    """
    
    with d.session() as session:
        results = session.run(query, search=search, tag=tag, area=area, project=project)
        ideas = []
        for r in results:
            ideas.append(IdeaResponse(
                id=r["id"] or "",
                content=r["content"] or "",
                created_at=r["created_at"] or "",
                area=r["area"],
                project=r["project"],
                tags=r["tags"] or []
            ))
        return ideas

@app.post("/api/ideas", response_model=IdeaResponse)
def create_idea(payload: IdeaCreate):
    d = get_driver()
    
    idea_id = payload.id if payload.id else f"idea_{uuid.uuid4().hex[:8]}"
    created_at = payload.created_at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    clean_area = payload.area.strip().lower()
    clean_project = payload.project.strip().lower()
    clean_tags = [t.strip().lower().lstrip("#") for t in payload.tags if t.strip()]
    
    data = {
        "id": idea_id,
        "area": clean_area,
        "project": clean_project,
        "content": payload.content.strip(),
        "tags": clean_tags,
        "created_at": created_at,
    }
    
    cypher_query = """
        // Create or find Area and Project
        MERGE (area:Area {name: $payload.area})
        MERGE (project:Project {name: $payload.project})
        MERGE (project)-[:PART_OF]->(area)

        // Create or update Idea node
        MERGE (idea:Idea {id: $payload.id})
        SET idea.content = $payload.content,
            idea.created_at = $payload.created_at

        // Connect Idea to Project
        MERGE (idea)-[:BELONGS_TO]->(project)

        // Remove old tags if updating
        WITH idea, $payload.tags AS tags
        OPTIONAL MATCH (idea)-[r:HAS_TAG]->(:Tag)
        DELETE r

        // Add current tags
        WITH idea, tags
        UNWIND tags AS tagName
            MERGE (tag:Tag {name: tagName})
            MERGE (idea)-[:HAS_TAG]->(tag)
            
        RETURN idea.id as id
    """
    
    with d.session() as session:
        session.run(cypher_query, payload=data)
        
    return IdeaResponse(
        id=data["id"],
        content=data["content"],
        created_at=data["created_at"],
        area=data["area"],
        project=data["project"],
        tags=data["tags"]
    )

@app.put("/api/ideas/{idea_id}", response_model=IdeaResponse)
def update_idea(idea_id: str, payload: IdeaUpdate):
    d = get_driver()
    clean_area = payload.area.strip().lower()
    clean_project = payload.project.strip().lower()
    clean_tags = [t.strip().lower().lstrip("#") for t in payload.tags if t.strip()]
    
    data = {
        "id": idea_id,
        "area": clean_area,
        "project": clean_project,
        "content": payload.content.strip(),
        "tags": clean_tags
    }
    
    cypher_query = """
        MATCH (idea:Idea {id: $payload.id})
        
        // Remove existing BELONGS_TO and HAS_TAG
        OPTIONAL MATCH (idea)-[r_proj:BELONGS_TO]->(:Project)
        DELETE r_proj
        
        OPTIONAL MATCH (idea)-[r_tag:HAS_TAG]->(:Tag)
        DELETE r_tag
        
        // Update content
        SET idea.content = $payload.content
        
        // Merge area and project
        MERGE (area:Area {name: $payload.area})
        MERGE (project:Project {name: $payload.project})
        MERGE (project)-[:PART_OF]->(area)
        MERGE (idea)-[:BELONGS_TO]->(project)
        
        // Connect tags
        WITH idea, $payload.tags AS tags
        UNWIND tags AS tagName
            MERGE (tag:Tag {name: tagName})
            MERGE (idea)-[:HAS_TAG]->(tag)
            
        RETURN idea.id as id, idea.created_at as created_at
    """
    
    with d.session() as session:
        result = session.run(cypher_query, payload=data).single()
        if not result:
            raise HTTPException(status_code=404, detail="Idea not found")
        created_at = result["created_at"] or ""
        
    return IdeaResponse(
        id=idea_id,
        content=data["content"],
        created_at=created_at,
        area=data["area"],
        project=data["project"],
        tags=data["tags"]
    )

@app.delete("/api/ideas/{idea_id}")
def delete_idea(idea_id: str):
    d = get_driver()
    query = """
    MATCH (idea:Idea {id: $idea_id})
    DETACH DELETE idea
    RETURN count(idea) as deleted_count
    """
    with d.session() as session:
        result = session.run(query, idea_id=idea_id).single()
        if not result or result["deleted_count"] == 0:
            raise HTTPException(status_code=404, detail="Idea not found")
            
        # Clean up dangling tags without relationships
        session.run("""
            MATCH (tag:Tag)
            WHERE NOT (tag)<-[:HAS_TAG]-(:Idea)
            DELETE tag
        """)
        
    return {"status": "deleted", "id": idea_id}

@app.get("/api/hierarchy")
def get_hierarchy():
    d = get_driver()
    query = """
    MATCH (area:Area)
    OPTIONAL MATCH (project:Project)-[:PART_OF]->(area)
    OPTIONAL MATCH (idea:Idea)-[:BELONGS_TO]->(project)
    OPTIONAL MATCH (idea)-[:HAS_TAG]->(tag:Tag)
    RETURN area.name as area, project.name as project, 
           idea.id as idea_id, idea.content as idea_content, idea.created_at as idea_created_at,
           tag.name as tag_name
    ORDER BY area ASC, project ASC, idea_created_at DESC
    """
    with d.session() as session:
        results = session.run(query)
        areas_dict = {}
        for r in results:
            area_name = r["area"]
            if not area_name:
                continue
            if area_name not in areas_dict:
                areas_dict[area_name] = {}
            
            proj_name = r["project"]
            if proj_name:
                if proj_name not in areas_dict[area_name]:
                    areas_dict[area_name][proj_name] = {}
                
                idea_id = r["idea_id"]
                if idea_id:
                    if idea_id not in areas_dict[area_name][proj_name]:
                        areas_dict[area_name][proj_name][idea_id] = {
                            "id": idea_id,
                            "content": r["idea_content"] or "",
                            "created_at": r["idea_created_at"] or "",
                            "tags": set()
                        }
                    if r["tag_name"]:
                        areas_dict[area_name][proj_name][idea_id]["tags"].add(r["tag_name"])
                        
        hierarchy = []
        for a_name in sorted(areas_dict.keys()):
            projects_list = []
            for p_name in sorted(areas_dict[a_name].keys()):
                ideas_list = []
                for i_id, i_data in areas_dict[a_name][p_name].items():
                    ideas_list.append({
                        "id": i_data["id"],
                        "content": i_data["content"],
                        "created_at": i_data["created_at"],
                        "tags": sorted(list(i_data["tags"]))
                    })
                projects_list.append({
                    "name": p_name,
                    "ideas": ideas_list
                })
            hierarchy.append({
                "name": a_name,
                "projects": projects_list
            })
        return {"areas": hierarchy}

@app.get("/api/meta")
def get_metadata():
    """Returns available areas, projects, and tags for autocomplete & filtering."""
    d = get_driver()
    with d.session() as session:
        areas_res = session.run("MATCH (a:Area) RETURN a.name as name ORDER BY name ASC")
        areas = [r["name"] for r in areas_res if r["name"]]
        
        proj_res = session.run("""
            MATCH (p:Project)
            OPTIONAL MATCH (p)-[:PART_OF]->(a:Area)
            RETURN p.name as name, a.name as area
            ORDER BY name ASC
        """)
        projects = [{"name": r["name"], "area": r["area"]} for r in proj_res if r["name"]]
        
        tags_res = session.run("""
            MATCH (t:Tag)
            OPTIONAL MATCH (idea:Idea)-[:HAS_TAG]->(t)
            RETURN t.name as name, count(idea) as count
            ORDER BY count DESC, name ASC
        """)
        tags = [{"name": r["name"], "count": r["count"]} for r in tags_res if r["name"]]
        
        return {
            "areas": areas,
            "projects": projects,
            "tags": tags
        }

@app.post("/api/seed")
def seed_data():
    d = get_driver()
    cypher_query = """
        MERGE (area:Area {name: $payload.area})
        MERGE (project:Project {name: $payload.project})
        MERGE (project)-[:PART_OF]->(area)

        MERGE (idea:Idea {id: $payload.id})
        SET idea.content = $payload.content,
            idea.created_at = $payload.created_at

        MERGE (idea)-[:BELONGS_TO]->(project)

        WITH idea, $payload.tags AS tags
        UNWIND tags AS tagName
            MERGE (tag:Tag {name: tagName})
            MERGE (idea)-[:HAS_TAG]->(tag)
    """
    with d.session() as session:
        for p in SAMPLE_PAYLOADS:
            session.run(cypher_query, payload=p)
            
    return {"status": "success", "message": f"Seeded {len(SAMPLE_PAYLOADS)} sample ideas."}

@app.post("/api/clear")
def clear_all():
    d = get_driver()
    with d.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
    return {"status": "success", "message": "Graph database cleared."}
