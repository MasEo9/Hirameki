import os
from dataclasses import dataclass, field
from typing import List


@dataclass
class Settings:
    PROJECT_NAME: str = "Neo4j Knowledge Graph API"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    
    # Neo4j connection configuration
    NEO4J_URI: str = field(
        default_factory=lambda: os.getenv("NEO4J_URI", "neo4j://localhost:7687")
    )
    NEO4J_USER: str = field(
        default_factory=lambda: os.getenv("NEO4J_USER", "neo4j")
    )
    NEO4J_PASSWORD: str = field(
        default_factory=lambda: os.getenv("NEO4J_PASSWORD", "andrewmason")
    )

    # CORS configuration
    CORS_ORIGINS: List[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "*").split(",")
            if origin.strip()
        ]
    )


settings = Settings()
