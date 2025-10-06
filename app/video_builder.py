from pathlib import Path
from typing import List
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from .config import settings


# In video_builder.py, modify:
def build_video(job_id: str) -> Path:
    """Combine slide images + audio files into a video."""
    out_dir = settings.outputs_dir / job_id
    slides_dir = out_dir / "slide_images"
    audio_dir = out_dir / "audio"
    
    slide_images = sorted(slides_dir.glob("slide_*.png"))
    if not slide_images:
        raise FileNotFoundError("No slide images found")