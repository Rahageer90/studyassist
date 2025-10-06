"""
Job service for managing job lifecycle.
"""

import shortuuid
from pathlib import Path
from typing import List, Dict, Any, Optional

from .base_service import BaseService
from ..utils import write_json, read_json, update_json_atomic
from ..constants import JOB_STATUS_CREATED, JOB_STATUS_RUNNING, JOB_STATUS_FINISHED, JOB_STATUS_FAILED
from ..exceptions import JobNotFoundError


class JobService(BaseService):
    """Service for managing jobs."""

    def _job_path(self, job_id: str) -> Path:
        """Return the path for storing a job file."""
        return self.settings.jobs_dir / f"{job_id}.json"

    def create_job(self, input_files: List[str]) -> str:
        """Create a new job with a unique ID."""
        job_id = shortuuid.uuid()
        job = {
            "id": job_id,
            "status": JOB_STATUS_CREATED,
            "input_files": input_files,
            "result": None,
            "error": None
        }
        write_json(self._job_path(job_id), job)
        self.logger.info("Created job %s", job_id)
        return job_id

    def get_job(self, job_id: str) -> Dict[str, Any]:
        """Get job data by ID."""
        job_file = self._job_path(job_id)
        if not job_file.exists():
            raise JobNotFoundError(job_id)
        return read_json(job_file)

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get job status by ID."""
        return self.get_job(job_id)

    def list_jobs(self) -> List[Dict[str, Any]]:
        """List all jobs."""
        jobs = []
        for job_file in self.settings.jobs_dir.glob("*.json"):
            job = read_json(job_file)
            jobs.append(job)
        return jobs

    def update_job_status(self, job_id: str, status: str, result: Optional[Dict[str, Any]] = None, error: Optional[str] = None):
        """Update job status atomically."""
        job_file = self._job_path(job_id)
        job = read_json(job_file) if job_file.exists() else {"id": job_id}
        job.update({
            "status": status,
            "result": result,
            "error": error
        })
        write_json(job_file, job)
        self.logger.info("Updated job %s status to %s", job_id, status)
