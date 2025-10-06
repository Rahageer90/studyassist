"""
FastAPI application for StudyAssist.
"""

import shutil
import logging
from pathlib import Path
from typing import List

from fastapi import FastAPI, UploadFile, File, BackgroundTasks, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool

from .config import settings
from .utils import ensure_dir, safe_filename, read_json, update_json_atomic
from .worker import create_job, process_documents, _job_path as job_path
from .pipeline import generate_slides, generate_script
from .slide_generator import generate_slide_images
from .tts import generate_narration
from .video_builder import build_video
from .models import (
    HealthResponse,
    JobList,
    UploadResponse,
    JobStatusResponse,
    SlidesResponse,
    ScriptResponse,
    RenderResponse,
    SynthesizeResponse,
    ComposeResponse,
    OrchestrateResponse,
    GenerateSlidesRequest,
)
from .exceptions import (
    JobNotFoundError,
    DocumentProcessingError,
    InvalidFileTypeError,
    SlideGenerationError,
    ScriptGenerationError,
    RenderingError,
    TTSError,
    VideoCompositionError,
)
from .services.job_service import JobService
from .services.document_service import DocumentService
from .services.slide_service import SlideService
from .services.script_service import ScriptService
from .services.render_service import RenderService
from .services.tts_service import TTSService
from .services.video_service import VideoService

logger = logging.getLogger("studyassist.api")

app = FastAPI(title="StudyAssist")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure directories exist
ensure_dir(settings.upload_dir)
ensure_dir(settings.outputs_dir)
ensure_dir(settings.models_dir)
ensure_dir(settings.jobs_dir)


# Dependency functions
def get_job_service() -> JobService:
    return JobService(settings)


def get_document_service() -> DocumentService:
    return DocumentService(settings)


def get_slide_service() -> SlideService:
    return SlideService(settings)


def get_script_service() -> ScriptService:
    return ScriptService(settings)


def get_render_service() -> RenderService:
    return RenderService(settings)


def get_tts_service() -> TTSService:
    return TTSService(settings)


def get_video_service() -> VideoService:
    return VideoService(settings)


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(status="ok")


@app.get("/jobs", response_model=JobList)
async def list_jobs(job_service: JobService = Depends(get_job_service)):
    jobs = job_service.list_jobs()
    return JobList(jobs=jobs)


@app.post("/upload/")
async def upload(
    files: List[UploadFile] = File(...), background_tasks: BackgroundTasks = BackgroundTasks()
):
    """
    Upload documents (pdf/docx). Creates a job and starts processing (text extraction, chunking, indexing).
    Returns job_id which is used for subsequent endpoints.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    saved_paths: List[str] = []
    for f in files:
        name = safe_filename(f.filename)
        suffix = Path(name).suffix.lower()
        if suffix not in settings.allowed_extensions:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")
        out = settings.upload_dir / name
        # ensure upload dir exists
        ensure_dir(settings.upload_dir)
        with out.open("wb") as buffer:
            shutil.copyfileobj(f.file, buffer)
        saved_paths.append(str(out))
        logger.info("Saved upload %s", out)

    # Create job ID and schedule processing
    job_id = create_job(saved_paths)

    # process_documents will create the FAISS index and chunks under models/{job_id}
    if background_tasks is not None:
        background_tasks.add_task(process_documents, saved_paths, job_id)
    else:
        # synchronous fallback (useful for testing)
        process_documents(saved_paths, job_id)

    return {"job_id": job_id, "status": "queued"}


@app.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def job_status(job_id: str, job_service: JobService = Depends(get_job_service)):
    try:
        job = job_service.get_job_status(job_id)
        return JobStatusResponse(**job)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")


@app.post("/generate_slides/{job_id}", response_model=SlidesResponse)
async def generate_slides_api(
    job_id: str,
    request: GenerateSlidesRequest = None,
    slide_service: SlideService = Depends(get_slide_service)
):
    """
    Retrieve relevant chunks and ask the LLM to produce slides.json (list of slides).
    """
    query = request.query if request else "Generate lecture slides"
    try:
        result = await run_in_threadpool(slide_service.generate_slides, job_id, query)
        return SlidesResponse(**result)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except SlideGenerationError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.exception("generate_slides_api failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/generate_script/{job_id}", response_model=ScriptResponse)
async def generate_script_api(
    job_id: str,
    script_service: ScriptService = Depends(get_script_service)
):
    """
    Expand slides.json into lecture.json (script per slide).
    """
    try:
        result = await run_in_threadpool(script_service.generate_script, job_id)
        return ScriptResponse(**result)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except ScriptGenerationError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.exception("generate_script_api failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/render_slides/{job_id}", response_model=RenderResponse)
async def render_slides_api(
    job_id: str,
    render_service: RenderService = Depends(get_render_service)
):
    """
    Render PNG slide images from slides.json.
    Returns list of generated image paths.
    """
    try:
        result = await run_in_threadpool(render_service.render_slides, job_id)
        return RenderResponse(slide_images=result)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except RenderingError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.exception("render_slides_api failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/synthesize/{job_id}", response_model=SynthesizeResponse)
async def synthesize_api(
    job_id: str,
    tts_service: TTSService = Depends(get_tts_service)
):
    """
    Generate per-slide narration audio from lecture.json (script).
    Returns list of generated audio file paths.
    """
    try:
        result = await run_in_threadpool(tts_service.synthesize, job_id)
        return SynthesizeResponse(audio_files=result)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except TTSError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.exception("synthesize_api failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/compose_video/{job_id}", response_model=ComposeResponse)
async def compose_video_api(
    job_id: str,
    video_service: VideoService = Depends(get_video_service)
):
    """
    Compose slide images + per-slide audio into a single lecture.mp4.
    Returns the produced video path.
    """
    try:
        result = await run_in_threadpool(video_service.compose_video, job_id)
        return ComposeResponse(video_path=str(result))
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except VideoCompositionError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.exception("compose_video_api failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/orchestrate/{job_id}", response_model=OrchestrateResponse)
async def orchestrate_api(
    job_id: str,
    slide_service: SlideService = Depends(get_slide_service),
    script_service: ScriptService = Depends(get_script_service),
    render_service: RenderService = Depends(get_render_service),
    tts_service: TTSService = Depends(get_tts_service),
    video_service: VideoService = Depends(get_video_service),
    job_service: JobService = Depends(get_job_service)
):
    """
    (Convenience) Run the full pipeline synchronously for a job that's already processed (i.e. process_documents done).
    Steps:
      - generate_slides
      - generate_script
      - render_slides
      - synthesize
      - compose_video
    Returns final video path and intermediate artifact paths.
    """
    try:
        # Check if job exists
        job_service.get_job_status(job_id)

        # SLIDES
        slides_res = await run_in_threadpool(slide_service.generate_slides, job_id, "Generate lecture slides")

        # SCRIPT
        script_res = await run_in_threadpool(script_service.generate_script, job_id)

        # RENDER SLIDES
        render_res = await run_in_threadpool(render_service.render_slides, job_id)

        # SYNTHESIZE
        synthesize_res = await run_in_threadpool(tts_service.synthesize, job_id)

        # COMPOSE VIDEO
        compose_res = await run_in_threadpool(video_service.compose_video, job_id)

        return OrchestrateResponse(
            status="completed",
            slides_path=slides_res["slides_path"],
            script_path=script_res["script_path"],
            slide_images=render_res["slide_images"],
            audio_files=synthesize_res["audio_files"],
            video_path=str(compose_res)
        )

    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except (SlideGenerationError, ScriptGenerationError, RenderingError, TTSError, VideoCompositionError) as e:
        logger.exception("orchestrate_api failed: %s", e)
        # Update job state file with error if possible
        try:
            job = job_service.get_job_status(job_id)
            job["status"] = "failed"
            job["error"] = str(e)
            job_service.update_job_status(job_id, job)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.exception("orchestrate_api failed: %s", e)
        # Update job state file with error if possible
        try:
            job = job_service.get_job_status(job_id)
            job["status"] = "failed"
            job["error"] = str(e)
            job_service.update_job_status(job_id, job)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=str(e))
