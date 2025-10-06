"""
Script service for generating lecture scripts.
"""

import json
import re
from pathlib import Path
from typing import Dict, Any

from .base_service import BaseService
from ..llm_local import LocalLLM
from ..prompts import SCRIPT_PROMPT
from ..constants import SCRIPT_MAX_TOKENS, JOB_STATUS_SCRIPT_READY
from ..exceptions import ScriptGenerationError, JobNotFoundError
from ..utils import write_json, read_json
from .job_service import JobService


class ScriptService(BaseService):
    """Service for script generation."""

    def __init__(self, settings):
        super().__init__(settings)
        self.job_service = JobService(settings)

    def generate_script(self, job_id: str) -> Dict[str, Any]:
        job = self.job_service.get_job(job_id)

        out_dir = self.settings.outputs_dir / job_id
        slides_path = out_dir / "slides.json"
        if not slides_path.exists():
            raise ScriptGenerationError("Slides not found. Run generate_slides first.")

        with slides_path.open("r", encoding="utf-8") as f:
            slides = json.load(f)

        if not isinstance(slides, list) or not all(isinstance(slide, dict) for slide in slides):
            raise ScriptGenerationError("Invalid slides format in slides.json")

        self.logger.info("Slides content: %s", json.dumps(slides, ensure_ascii=False, indent=2))

        try:
            prompt = SCRIPT_PROMPT.format(slides=json.dumps(slides, ensure_ascii=False, indent=2))
        except KeyError as e:
            self.logger.error("Error formatting SCRIPT_PROMPT: %s", e)
            raise ScriptGenerationError(f"Prompt formatting error: {e}")

        llm = LocalLLM()
        raw = llm.generate(prompt, max_tokens=SCRIPT_MAX_TOKENS)

        if not raw.strip():
            raise ScriptGenerationError("LLM returned an empty response.")

        try:
            script_json = json.loads(raw)
        except json.JSONDecodeError:
            self.logger.warning("LLM did not return valid JSON. Attempting to extract JSON from response.")
            m = re.search(r"\{.*\}", raw, re.S)
            if m:
                try:
                    script_json = json.loads(m.group(0))
                except json.JSONDecodeError as e:
                    raise ScriptGenerationError(f"Failed to parse extracted JSON: {e}")
            else:
                script_json = {"script": [{"slide": "Unknown", "narration": raw.strip()}]}

        script_path = out_dir / "lecture.json"
        with script_path.open("w", encoding="utf-8") as f:
            json.dump(script_json, f, ensure_ascii=False, indent=2)

        self.job_service.update_job_status(job_id, JOB_STATUS_SCRIPT_READY, result={
            **(job.get("result", {})),
            "script_path": str(script_path)
        })

        self.logger.info("Script generated for job %s", job_id)
        return {"script": script_json, "script_path": str(script_path)}
