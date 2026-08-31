"""FastAPI application entrypoint.

Re-exports `app` from `app.main` for compatibility with `uvicorn app:app`.
Preferred execution: `uvicorn app.main:app --reload`
"""

from app.main import app

__all__ = ["app"]
