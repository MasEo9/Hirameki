# Neo4j Knowledge Graph Matrix

An interactive graph database exploration and knowledge management platform built with **FastAPI (Python)**, **Neo4j**, and **SvelteKit**.

---

## 🏗️ System Architecture

```
┌──────────────────┐       ┌────────────────────────┐       ┌─────────────────┐
│      Neo4j       │ <---> │ FastAPI Backend (v1)   │ <---> │ SvelteKit App   │
│ (Bolt Port 7687) │       │      (Port 8000)       │       │  (Port 5173)    │
└──────────────────┘       └────────────────────────┘       └─────────────────┘
```

### Backend Structure (`/app`)

The FastAPI application follows modern clean architecture best practices with modular separation of concerns:

```
app/
├── core/                   # Application configuration and Neo4j connection lifecycle
│   ├── config.py           # Environment settings (URI, credentials, CORS, API prefix)
│   └── database.py         # Singleton Neo4j driver, health verification, connection pool
├── schemas/                # Pydantic data models and request/response validation
│   ├── common.py           # Shared enums (WorkflowStatus) and generic response models
│   ├── health.py           # Neo4j connection health response
│   ├── graph.py            # Force-directed graph nodes & links schema
│   ├── idea.py             # Idea CRUD and evolution log entries schemas
│   ├── task.py             # Task CRUD and status update schemas
│   ├── project.py          # Project summaries and status update schemas
│   ├── hierarchy.py        # Nested Area -> Project -> Ideas/Tasks tree schemas
│   └── meta.py             # Autocomplete metadata schemas
├── services/               # Data access and Cypher graph query execution
│   ├── health_service.py   # Neo4j connectivity check
│   ├── graph_service.py    # Visualizer graph extraction
│   ├── idea_service.py     # Idea and entry management
│   ├── task_service.py     # Task management
│   ├── project_service.py  # Project aggregations and project tasks
│   ├── hierarchy_service.py# Recursive hierarchy queries
│   ├── meta_service.py     # Distinct areas, projects, and tag counts
│   └── admin_service.py    # Database seeding and cleanup
├── api/
│   ├── deps.py             # FastAPI dependency injection (get_db driver/session)
│   └── v1/                 # API Version 1
│       ├── router.py       # Aggregate APIRouter mounting all endpoints
│       └── endpoints/      # Domain-specific route controllers
│           ├── health.py   # GET /api/v1/health
│           ├── graph.py    # GET /api/v1/graph
│           ├── ideas.py    # GET, POST, PUT, PATCH, DELETE /api/v1/ideas
│           ├── tasks.py    # GET, POST, PUT, PATCH, DELETE /api/v1/tasks
│           ├── projects.py # GET, PATCH /api/v1/projects & project tasks
│           ├── hierarchy.py# GET /api/v1/hierarchy
│           ├── meta.py     # GET /api/v1/meta
│           └── admin.py    # POST /api/v1/seed, POST /api/v1/clear
├── data/
│   └── sample_data.py      # Seed payloads and fixtures
└── main.py                 # FastAPI application factory, CORS, lifespan, and route mounting
```

### API Versioning & Endpoints

All endpoints are versioned under `/api/v1` (with backward-compatible `/api` aliases):

| Resource | Method | Path | Description |
|---|---|---|---|
| **Health** | `GET` | `/api/v1/health` | Neo4j connectivity and graph element count |
| **Graph** | `GET` | `/api/v1/graph` | Formatted nodes and links for D3 force visualization |
| **Ideas** | `GET` | `/api/v1/ideas` | List ideas with filters (`tag`, `area`, `project`, `status`, `search`) |
| | `POST` | `/api/v1/ideas` | Create new idea with area, project, tags, and entries |
| | `PUT` | `/api/v1/ideas/{id}` | Update existing idea and relationships |
| | `PATCH` | `/api/v1/ideas/{id}/status` | Update workflow status |
| | `POST` | `/api/v1/ideas/{id}/entries` | Append evolution log entry |
| | `DELETE` | `/api/v1/ideas/{id}/entries/{entry_id}` | Delete log entry |
| | `DELETE` | `/api/v1/ideas/{id}` | Delete idea and prune orphaned tags |
| **Tasks** | `GET` | `/api/v1/tasks` | List tasks across projects and areas |
| | `POST` | `/api/v1/tasks` | Create task connected to project |
| | `PUT` | `/api/v1/tasks/{id}` | Update task title, project, or status |
| | `PATCH` | `/api/v1/tasks/{id}/status` | Update task status |
| | `DELETE` | `/api/v1/tasks/{id}` | Delete task |
| **Projects** | `GET` | `/api/v1/projects` | List projects with aggregated idea and task counts |
| | `PATCH` | `/api/v1/projects/{name}/status` | Update project status |
| | `GET` | `/api/v1/projects/{name}/tasks` | Get tasks for a specific project |
| | `POST` | `/api/v1/projects/{name}/tasks` | Create task attached to project |
| **Hierarchy** | `GET` | `/api/v1/hierarchy` | Full nested Area &rarr; Projects &rarr; Ideas & Tasks tree |
| **Metadata** | `GET` | `/api/v1/meta` | Autocomplete areas, projects, and tag frequencies |
| **Admin** | `POST` | `/api/v1/seed` | Seed demo dataset |
| | `POST` | `/api/v1/clear` | Clear graph database |

---

## 🚀 Getting Started

### 1. Start Neo4j
Ensure your Neo4j instance is running on `neo4j://localhost:7687` (configured via `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`).

### 2. Start the FastAPI Backend
```bash
# Using uvicorn directly
uv run uvicorn app.main:app --reload --port 8000

# Or using the launcher
uv run python main.py
```
- Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- OpenAPI JSON: [http://localhost:8000/api/v1/openapi.json](http://localhost:8000/api/v1/openapi.json)
- Health check: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)

### 3. Seed Sample Data (Optional CLI)
```bash
uv run python scripts/seed.py
```

### 4. Start the SvelteKit Frontend
```bash
cd frontend
npm run dev
```
- Open [http://localhost:5173](http://localhost:5173) in your browser.
