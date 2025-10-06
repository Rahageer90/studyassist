"""
Pipeline module - now delegates to services for better separation of concerns.
"""

from .services.slide_service import SlideService
from .services.script_service import ScriptService
from .config import settings

# Initialize services
slide_service = SlideService(settings)
script_service = ScriptService(settings)


def generate_slides(job_id: str, query: str = "Generate lecture slides") -> dict:
    """Generate slides - delegates to SlideService."""
    return slide_service.generate_slides(job_id, query)


def generate_script(job_id: str) -> dict:
    """Generate script - delegates to ScriptService."""
    return script_service.generate_script(job_id)
