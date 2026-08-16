# Neo4j Knowledge Graph Matrix (Beta)

An interactive graph database exploration and idea management interface built with **Neo4j**, **FastAPI (Python)**, and **SvelteKit**.

---

## 🏗️ Architecture

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│     Neo4j       │ <---> │ FastAPI Backend │ <---> │ SvelteKit App   │
│ (Bolt Port 7687)│       │  (Port 8000)    │       │  (Port 5173)    │
└─────────────────┘       └─────────────────┘       └─────────────────┘
```

### Graph Data Model
- **`(:Area)`**: High-level domain or category (e.g. `home`, `hobby`, `work`).
- **`(:Project)`**: Specific projects anchored to an Area: `(:Project)-[:PART_OF]->(:Area)`.
- **`(:Idea)`**: Core knowledge nodes containing id, content, and timestamp: `(:Idea)-[:BELONGS_TO]->(:Project)`.
- **`(:Tag)`**: Semantic tags linked to ideas: `(:Idea)-[:HAS_TAG]->(:Tag)`.

---

## 🚀 Getting Started

### 1. Start Neo4j
Ensure your Neo4j instance is running on `neo4j://localhost:7687` with credentials configured (defaults to user `neo4j` / password `andrewmason` or configured via `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`).

### 2. Start the FastAPI Backend
```bash
uv run uvicorn app:app --reload --port 8000
```
- API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health check: [http://localhost:8000/api/health](http://localhost:8000/api/health)

### 3. Start the SvelteKit Frontend
```bash
cd frontend
npm run dev
```
- Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 🌟 Features Included

1. **Interactive Force-Directed Graph Visualizer (D3.js)**:
   - Node layers for **Area** (Emerald), **Project** (Amber), **Idea** (Sky Blue), and **Tag** (Rose).
   - Real-time physics simulation with pan, zoom, drag, and collision avoidance.
   - Hover highlighting of connected subgraphs and relationship paths.
   - Node layer toggle controls (filter Area/Project/Idea/Tag).

2. **Area & Project Hierarchy Explorer**:
   - Collapsible tree view showing Area &rarr; Projects &rarr; Ideas.
   - Inline idea editing, deletion, and "Locate in Graph" buttons.

3. **Ideas Board & Filter Matrix**:
   - Filter by Area and Tag pills with live search across contents and metadata.
   - Grid cards with timestamps, related projects, and tags.

4. **Idea Creator & Editor Modal**:
   - Autocomplete for existing areas and projects.
   - Dynamic tag manager with popularity badges.
   - Live Cypher relationship blueprint preview before saving.

5. **Direct Node Inspector**:
   - Click any node on the graph to inspect properties, inbound/outbound graph relationships, and perform quick actions.
