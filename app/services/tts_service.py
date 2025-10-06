"""
TTS service for generating audio narrations.
"""

from pathlib import Path
from typing import List

from .base_service import BaseService
from ..tts import generate_narration
from ..exceptions import TTSError, JobNotFoundError
from .job_service import JobService


class TTSService(BaseService):
    """Service for text-to-speech generation."""

    def __init__(self, settings):
        super().__init__(settings)
        self.job_service = JobService(settings)

    def generate_audio(self, job_id: str) -> List[str]:
        self.job_service.get_job(job_id)  # Check if exists

        out_dir = self.settings.outputs_dir / job_id
        script_path = out_dir / "lecture.json"
        if not script_path.exists():
            raise TTSError("lecture.json not found. Run /generate_script first.")

        try:
            audio_paths = generate_narration(script_path, job_id)
            return [str(p) for p in audio_paths]
        except Exception as e:
            raise TTSError(str(e)) from e

    def synthesize(self, job_id: str) -> List[str]:
        return self.generate_audio(job_id)
