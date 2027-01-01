from pathlib import Path
import json
import os


def sanitize_filename(filename: str) -> str:
    """
    Make a filename safe for saving in the active case data directory.
    """
    filename = os.path.basename(str(filename))
    invalid = '<>:"/\\|?*'
    for ch in invalid:
        filename = filename.replace(ch, "_")
    return filename.strip()


def _get_data_dir(case_manager) -> Path:
    """
    Resolve the active case data directory and ensure it exists.
    """
    case_dir = case_manager.get_active_case_dir()
    data_dir = case_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def save_json(case_manager, filename: str, data: dict) -> Path:
    """
    Save structured JSON data into the active case data directory.
    """
    data_dir = _get_data_dir(case_manager)
    filename = sanitize_filename(filename)
    path = data_dir / filename

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    return path


def save_text(case_manager, filename: str, text: str) -> Path:
    """
    Save raw text into the active case data directory.
    """
    data_dir = _get_data_dir(case_manager)
    filename = sanitize_filename(filename)
    path = data_dir / filename

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

    return path


def save_raw_response(case_manager, filename: str, response_text: str) -> Path:
    """
    Save raw provider output into the active case data directory.
    """
    return save_text(case_manager, filename, response_text)