"""
Utility functions for StudyAssist.
"""

import json
import logging
import os
import tempfile
import shutil
from pathlib import Path
from typing import Any, Callable, Dict

logger = logging.getLogger("studyassist.utils")


def ensure_dir(path: Path) -> Path:
    """
    Ensure directory exists.
    """
    path.mkdir(parents=True, exist_ok=True)
    return path


def safe_filename(name: str) -> str:
    """
    Make filename safe for saving.
    """
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in name)


def read_json(path: Path) -> Any:
    """
    Read JSON file safely.
    """
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logger.error("Failed to read JSON from %s: %s", path, e)
        raise


def write_json(path: Path, data: Any) -> None:
    """
    Write JSON file safely with indentation.
    """
    try:
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error("Failed to write JSON to %s: %s", path, e)
        raise


def update_json_atomic(path: Path, update_func: Callable[[Dict[str, Any]], Dict[str, Any]]) -> Dict[str, Any]:
    """
    Atomically update a JSON file.
    update_func takes the current data (or {} if file doesn't exist) and returns the new data.
    Uses temporary file and rename for atomicity.
    """
    tmp_fd, tmp_path = tempfile.mkstemp(suffix='.json.tmp', dir=path.parent)
    try:
        os.close(tmp_fd)  # Close the fd so we can write to tmp_path
        if path.exists():
            current_data = read_json(path)
        else:
            current_data = {}
        new_data = update_func(current_data)
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(new_data, f, indent=2, ensure_ascii=False)
        shutil.move(tmp_path, path)
        return new_data
    except Exception as e:
        logger.error("Failed to update JSON atomically for %s: %s", path, e)
        raise
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
