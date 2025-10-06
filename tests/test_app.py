# tests/test_app.py
import shutil
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

# Add the parent directory to sys.path to allow absolute imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS = BASE_DIR / "uploads"
OUTPUTS = BASE_DIR / "outputs"


@pytest.fixture(scope="session", autouse=True)
def clean_outputs():
    """Ensure clean uploads/outputs before tests run."""
    if OUTPUTS.exists():
        shutil.rmtree(OUTPUTS)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    if UPLOADS.exists():
        shutil.rmtree(UPLOADS)
    UPLOADS.mkdir(parents=True, exist_ok=True)


@pytest.fixture
def dummy_doc(tmp_path):
    """Create a dummy DOCX file to simulate upload."""
    f = tmp_path / "dummy.docx"
    f.write_text("This is a test document. It has multiple sentences. Useful for chunking.")
    return f


@pytest.fixture(autouse=True)
def mock_pipeline(monkeypatch, tmp_path):
    """Mock heavy functions (LLM, FAISS, TTS, video) so tests run fast."""

    # Mock generate_slides
    def fake_generate_slides(job_id: str, query: str = "Generate lecture slides"):
        slides = [
            {"title": "Intro", "bullets": ["Point 1", "Point 2"], "notes": "Intro notes"},
            {"title": "Conclusion", "bullets": ["Takeaway"], "notes": "Final notes"},
        ]
        out_dir = settings.outputs_dir / job_id
        out_dir.mkdir(parents=True, exist_ok=True)
        slides_path = out_dir / "slides.json"
        slides_path.write_text("[{}]".format(
            ",".join([str(s).replace("'", '"') for s in slides])
        ))
        return {"slides": slides, "slides_path": str(slides_path)}

    # Mock process_documents
    def fake_process_documents(paths, job_id=None):
        if job_id is None:
            from app.worker import create_job
            job_id = create_job(paths)
        from app.utils import update_json_atomic
        from app.worker import _job_path
        job = {"id": job_id, "status": "finished", "input_files": paths, "result": {"job_id": job_id, "n_chunks": 5, "index_meta": {"index_path": "fake", "chunks_path": "fake", "dim": 384, "n_chunks": 5}}, "error": None}
        update_json_atomic(_job_path(job_id), lambda j: job)
        return job["result"]

    monkeypatch.setattr("app.worker.process_documents", fake_process_documents)

    # Mock retrieve_chunks
    def fake_retrieve_chunks(job_id, query, top_k=5):
        return [("This is a test chunk.", 0.9), ("Another test chunk.", 0.8)]

    monkeypatch.setattr("app.rag.retrieve_chunks", fake_retrieve_chunks)

    monkeypatch.setattr("app.pipeline.generate_slides", fake_generate_slides)

    # Mock generate_script
    def fake_generate_script(job_id: str):
        script = {"script": [{"slide": "Intro", "narration": "Hello world narration"}]}
        out_dir = settings.outputs_dir / job_id
        out_dir.mkdir(parents=True, exist_ok=True)
        script_path = out_dir / "lecture.json"
        script_path.write_text(str(script).replace("'", '"'))
        return {"script": script, "script_path": str(script_path)}

    monkeypatch.setattr("app.pipeline.generate_script", fake_generate_script)

    # Mock LocalLLM class
    import threading
    class FakeLocalLLM:
        _lock = threading.Lock()
        _pipe = None
        _device = None

        def __init__(self, model_path=None, device=None):
            pass

        def generate(self, prompt, max_tokens=512, temperature=0.7):
            if "slides" in prompt.lower():
                # Return valid JSON for slides
                return '[{"title": "Intro", "bullets": ["Point 1", "Point 2"], "notes": "Intro notes"}, {"title": "Conclusion", "bullets": ["Takeaway"], "notes": "Final notes"}]'
            elif "script" in prompt.lower():
                # Return valid JSON for script
                return '{"script": [{"slide": "Intro", "narration": "Hello world narration"}, {"slide": "Conclusion", "narration": "Final narration"}]}'
            else:
                return '{"error": "unknown prompt"}'

    monkeypatch.setattr("app.llm_local.LocalLLM", FakeLocalLLM)

    # Mock generate_slide_images
    def fake_generate_slide_images(slides, job_id):
        out_dir = settings.outputs_dir / job_id / "slide_images"
        out_dir.mkdir(parents=True, exist_ok=True)
        paths = []
        for i in range(len(slides)):
            img = out_dir / f"slide_{i}.png"
            img.write_bytes(b"fakepng")
            paths.append(img)
        return paths

    monkeypatch.setattr("app.slide_generator.generate_slide_images", fake_generate_slide_images)

    # Mock generate_narration
    def fake_generate_narration(script_path, job_id):
        out_dir = settings.outputs_dir / job_id / "audio"
        out_dir.mkdir(parents=True, exist_ok=True)
        files = []
        for i in range(2):  # assume 2 slides
            f = out_dir / f"slide_{i}.mp3"
            f.write_bytes(b"fakeaudio")
            files.append(f)
        return files

    monkeypatch.setattr("app.tts.generate_narration", fake_generate_narration)

    # Mock build_video
    def fake_build_video(job_id):
        out_dir = settings.outputs_dir / job_id
        video = out_dir / "lecture.mp4"
        video.write_bytes(b"fakevideo")
        return video

    monkeypatch.setattr("app.video_builder.build_video", fake_build_video)


def test_full_pipeline(dummy_doc):
    from app.main import app
    client = TestClient(app)

    # 1. Upload
    with dummy_doc.open("rb") as fh:
        resp = client.post("/upload/", files={"files": ("dummy.docx", fh, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert resp.status_code == 200
    job_id = resp.json()["job_id"]

    # 2. Generate slides
    resp = client.post(f"/generate_slides/{job_id}")
    assert resp.status_code == 200
    slides_path = Path(resp.json()["slides_path"])
    assert slides_path.exists()

    # 3. Generate script
    resp = client.post(f"/generate_script/{job_id}")
    assert resp.status_code == 200
    script_path = Path(resp.json()["script_path"])
    assert script_path.exists()

    # 4. Render slides
    resp = client.post(f"/render_slides/{job_id}")
    assert resp.status_code == 200
    slide_images = resp.json()["slide_images"]
    assert all(Path(p).exists() for p in slide_images)

    # 5. Synthesize narration
    resp = client.post(f"/synthesize/{job_id}")
    assert resp.status_code == 200
    audio_files = resp.json()["audio_files"]
    assert all(Path(p).exists() for p in audio_files)

    # 6. Compose video
    resp = client.post(f"/compose_video/{job_id}")
    assert resp.status_code == 200
    video_path = Path(resp.json()["video_path"])
    assert video_path.exists() and video_path.suffix == ".mp4"
