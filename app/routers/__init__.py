"""Optional FastAPI adapters for host-service integration."""

from .health_screening import router as health_screening_router

__all__ = ["health_screening_router"]
