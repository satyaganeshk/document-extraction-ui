"""API Routes"""

from .extraction import router as extraction_router
from .extraction_simple import router as validation_router

__all__ = ["extraction_router", "validation_router"]

