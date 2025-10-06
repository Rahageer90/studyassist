"""
Pydantic models for the StudyAssist application.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class Job(BaseModel):
    id: str
    status: str
    input_files: List[str]
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class JobList(BaseModel):
    jobs: List[Job]


class UploadResponse(BaseModel):
    job_id: str
    status: str


class JobStatusResponse(BaseModel):
    id: str
    status: str
    input_files: List[str]
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class Slide(BaseModel):
    title: str
    content: str


class SlidesResponse(BaseModel):
    slides: List[Dict[str, Any]]
    slides_path: str


class ScriptResponse(BaseModel):
    script: Dict[str, Any]
    script_path: str


class RenderResponse(BaseModel):
    slide_images: List[str]


class SynthesizeResponse(BaseModel):
    audio_files: List[str]


class ComposeResponse(BaseModel):
    video_path: str


class OrchestrateResponse(BaseModel):
    status: str
    slides_path: str
    script_path: str
    slide_images: List[str]
    audio_files: List[str]
    video_path: str


class GenerateSlidesRequest(BaseModel):
    query: Optional[str] = "Generate lecture slides"


class HealthResponse(BaseModel):
    status: str
