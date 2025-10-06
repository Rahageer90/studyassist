"""
Video service for composing final lecture videos.
"""

from pathlib import Path

from .base_service import BaseService
from ..video_builder import build_video
from ..exceptions import VideoCompositionError, JobNotFoundError
from .job_service import JobService


class VideoService(BaseService):
    """Service for video composition."""

    def __init__(self, settings):
        super().__init__(settings)
        self.job_service = JobService(settings)

    def compose_video(self, job_id: str) -> Path:
        self.job_service.get_job(job_id)  # Check if exists

        try:
            video_path = build_video(job_id)
            return video_path
        except FileNotFoundError as e:
            raise VideoCompositionError(str(e)) from e
        except Exception as e:
            raise VideoCompositionError(str(e)) from e
