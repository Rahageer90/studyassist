from pathlib import Path
from typing import List
import pyttsx3
import json
from moviepy.editor import AudioClip


def generate_narration(script_json_path: Path, job_id: str) -> List[Path]:
    """
    Generate narration audio files for each slide script.
    Falls back to a silent clip if narration is empty.
    """
    if not script_json_path.exists():
        raise FileNotFoundError(script_json_path)

    with script_json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    out_dir = Path("outputs/audio") / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    audio_paths = []
    engine = pyttsx3.init()
    # Use a consistent voice & speed
    engine.setProperty("rate", 150)

    for idx, item in enumerate(data.get("script", []), start=1):
        narration = item.get("narration", "").strip()
        out_path = out_dir / f"slide_{idx:03}.wav"

        if not narration:
            # Create a 0.5s silent clip if no narration
            silent_clip = AudioClip(lambda t: 0.0, duration=0.5)
            silent_clip.write_audiofile(str(out_path), fps=22050, logger=None)
            audio_paths.append(out_path)
            continue

        try:
            engine.save_to_file(narration, str(out_path))
            engine.runAndWait()
            audio_paths.append(out_path)
        except Exception:
            # fallback: still generate a silent clip
            silent_clip = AudioClip(lambda t: 0.0, duration=0.5)
            silent_clip.write_audiofile(str(out_path), fps=22050, logger=None)
            audio_paths.append(out_path)

    return audio_paths
