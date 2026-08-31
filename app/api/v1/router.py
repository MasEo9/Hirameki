from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    graph,
    health,
    hierarchy,
    ideas,
    meta,
    projects,
    tasks,
)

api_router = APIRouter()

# Register core and health routes
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(graph.router, tags=["Graph"])

# Register domain resource routes
api_router.include_router(ideas.router, prefix="/ideas", tags=["Ideas"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
api_router.include_router(projects.router, prefix="/projects", tags=["Projects"])
api_router.include_router(hierarchy.router, tags=["Hierarchy"])
api_router.include_router(meta.router, tags=["Metadata"])

# Register admin / system utilities
api_router.include_router(admin.router, tags=["Admin"])
