# StudyAssist Backend MVP Documentation

## Overview
StudyAssist is a backend service designed to process uploaded documents (PDF, DOCX), extract text, chunk it, index it using FAISS, and generate lecture slides, scripts, narration audio, and a composed video. The backend exposes a FastAPI-based REST API for frontend integration.

---

## API Endpoints

### Health Check
- **GET** `/health`
- Returns service status.
- Response: `{ "status": "ok" }`

### Upload Documents
- **POST** `/upload/`
- Upload one or more documents (PDF, DOCX).
- Request: Multipart form with files.
- Response: `{ "job_id": "<job_id>", "status": "queued" }`
- Starts background processing: text extraction, chunking, indexing.

### List Jobs
- **GET** `/jobs`
- Returns list of jobs with status.
- Response: `{ "jobs": [ { "id": "...", "status": "...", ... }, ... ] }`

### Job Status
- **GET** `/jobs/{job_id}`
- Returns status and details of a specific job.
- Response: `{ "id": "...", "status": "...", "input_files": [...], "result": {...}, "error": "..." }`

### Generate Slides
- **POST** `/generate_slides/{job_id}`
- Generates lecture slides JSON from indexed chunks.
- Request body: Optional query string.
- Response: `{ "slides": [...], "slides_path": "..." }`

### Generate Script
- **POST** `/generate_script/{job_id}`
- Generates lecture script JSON from slides.
- Response: `{ "script": {...}, "script_path": "..." }`

### Render Slides
- **POST** `/render_slides/{job_id}`
- Renders slide images (PNG) from slides JSON.
- Response: `{ "slide_images": [ "path/to/image1.png", ... ] }`

### Synthesize Audio
- **POST** `/synthesize/{job_id}`
- Generates narration audio files (WAV) for slides.
- Response: `{ "audio_files": [ "path/to/audio1.wav", ... ] }`

### Compose Video
- **POST** `/compose_video/{job_id}`
- Composes final lecture video (MP4) from slide images and audio.
- Response: `{ "video_path": "path/to/video.mp4" }`

### Orchestrate Full Pipeline
- **POST** `/orchestrate/{job_id}`
- Runs full pipeline synchronously: slides, script, render, synthesize, compose.
- Response: `{ "status": "completed", "slides_path": "...", "script_path": "...", "slide_images": [...], "audio_files": [...], "video_path": "..." }`

---

## Data Models (Pydantic)

- **Job**: id, status, input_files, result, error
- **JobList**: list of Job
- **UploadResponse**: job_id, status
- **JobStatusResponse**: id, status, input_files, result, error
- **SlidesResponse**: slides list, slides_path
- **ScriptResponse**: script dict, script_path
- **RenderResponse**: list of slide image paths
- **SynthesizeResponse**: list of audio file paths
- **ComposeResponse**: video path
- **OrchestrateResponse**: status, slides_path, script_path, slide_images, audio_files, video_path
- **GenerateSlidesRequest**: optional query string
- **HealthResponse**: status string

---

## Key Backend Components

- **Document Processing**: Extract text from PDF/DOCX using PyMuPDF, python-docx, antiword.
- **Text Chunking**: Split extracted text into chunks with overlap.
- **Indexing**: Use FAISS with sentence-transformers embeddings.
- **RAG Service**: Retrieve relevant chunks for queries.
- **LLM Integration**: Local LLaMA model via Hugging Face transformers for slide/script generation.
- **Slide Generation**: Generate slide JSON from retrieved chunks.
- **Script Generation**: Generate lecture script JSON from slides.
- **Rendering**: Generate slide images using Pillow.
- **TTS**: Generate narration audio using pyttsx3 and moviepy.
- **Video Composition**: Combine slide images and audio into MP4 video using moviepy.
- **Job Management**: Track job status and results.

---

## Dependencies

- FastAPI, Uvicorn
- Pydantic, pydantic-settings
- torch, torchvision, torchaudio
- transformers, sentence-transformers, faiss-cpu
- numpy
- Pillow
- pyttsx3
- moviepy
- python-docx, pymupdf
- requests (for testing)
- shortuuid, python-multipart

---

## Notes for Frontend Developer

- Use the `/upload/` endpoint to upload documents and receive a job ID.
- Poll `/jobs/{job_id}` to check processing status.
- Use `/generate_slides/{job_id}`, `/generate_script/{job_id}`, `/render_slides/{job_id}`, `/synthesize/{job_id}`, and `/compose_video/{job_id}` endpoints to trigger respective pipeline steps.
- Alternatively, use `/orchestrate/{job_id}` to run the full pipeline synchronously.
- Download generated assets (slides JSON, images, audio, video) from paths returned in responses.
- Handle error responses gracefully, e.g., job not found or processing errors.

This documentation covers the backend API and data flow to assist frontend design and integration.
