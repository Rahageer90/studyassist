"""
Worker module - now delegates to services for better separation of concerns.
"""

import logging
from typing import List

from .services.document_service import DocumentService
from .services.job_service import JobService
from .config import settings

logger = logging.getLogger("studyassist.worker")

# Initialize services
document_service = DocumentService(settings)
job_service = JobService(settings)


def create_job(paths: List[str]) -> str:
    """Create a new job with a unique ID."""
    return job_service.create_job(paths)


def process_documents(paths: List[str], job_id: str = None) -> dict:
    """Process documents for a job - delegates to DocumentService."""
    return document_service.process_documents(paths, job_id)


def _job_path(job_id: str):
    """Return the path for storing a job file - kept for backward compatibility."""
    return job_service._job_path(job_id)


def update_job_status(job_id: str, status: str, result: dict = None, error: str = None):
    """Update job status file atomically - delegates to JobService."""
    job_service.update_job_status(job_id, status, result, error)
