"""
Render service for generating slide images.
"""

from pathlib import Path
from typing import List

from .base_service import BaseService
from ..slide_generator import generate_slide_images
from ..exceptions import RenderingError, JobNotFoundError
from ..utils import read_json
from .job_service import JobService


class RenderService(BaseService):
    """Service for rendering slide images."""

    def __init__(self, settings):
        super().__init__(settings)
        self.job_service = JobService(settings)

    def render_slides(self, job_id: str) -> List[str]:
        self.job_service.get_job(job_id)  # Check if exists

        out_dir = self.settings.outputs_dir / job_id
        slides_path = out_dir / "slides.json"
        if not slides_path.exists():
            raise RenderingError("slides.json not found. Run /generate_slides first.")

        slides = read_json(slides_path)
        if not isinstance(slides, list):
            raise RenderingError("slides.json has unexpected format")

        try:
            image_paths = generate_slide_images(slides, job_id)
            return [str(p) for p in image_paths]
        except Exception as e:
            raise RenderingError(str(e)) from e
