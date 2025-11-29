"""
Service layer - Business logic only.

Services contain business logic and orchestration.
They depend on repositories for data access.
Clean separation of concerns.
"""

from ccc.services.idea_service import IdeaService

__all__ = [
    "IdeaService",
]
