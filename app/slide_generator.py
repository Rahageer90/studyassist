from pathlib import Path
from typing import List
import json
from PIL import Image, ImageDraw, ImageFont
import textwrap


def _text_height(font, text: str) -> int:
    bbox = font.getbbox(text or "Ag")
    return bbox[3] - bbox[1]


def generate_slide_images(slides_json_path: Path, job_id: str) -> List[Path]:
    """
    Render slide images from slide text JSON.
    """
    if not slides_json_path.exists():
        raise FileNotFoundError(slides_json_path)

    with slides_json_path.open("r", encoding="utf-8") as f:
        slides = json.load(f)

    out_dir = Path("outputs/slides") / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    image_paths = []
    font = ImageFont.load_default()

    for idx, content in enumerate(slides, start=1):
        img = Image.new("RGB", (1280, 720), "white")
        draw = ImageDraw.Draw(img)

        title = content.get("title", "")
        bullets = content.get("bullets", [])
        body = "\n".join(bullets)  # Convert bullets to text
        # Draw title
        draw.text((50, 50), title, font=font, fill="black")

        # Wrap body text
        wrapped = textwrap.wrap(body, width=70)
        y = 150
        for line in wrapped:
            draw.text((50, y), line, font=font, fill="black")
            y += _text_height(font, line) + 10

        img_path = out_dir / f"slide_{idx:03}.png"
        img.save(img_path)
        image_paths.append(img_path)

    return image_paths
