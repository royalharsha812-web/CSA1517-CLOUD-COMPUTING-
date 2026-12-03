"""Security and data validation helpers."""

import re
from pathlib import Path

from app.core.exceptions import ValidationAppError

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_filename(filename: str) -> str:
    """Strip directory components and unsafe characters from user-supplied filenames."""
    base = Path(filename or "dataset.csv").name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    if not cleaned:
        cleaned = "dataset.csv"
    if not cleaned.lower().endswith(".csv"):
        cleaned = f"{cleaned}.csv"
    return cleaned[:120]


def ensure_within_directory(base_dir: Path, target_path: Path) -> Path:
    """Prevent path traversal outside a designated root directory."""
    resolved_base = base_dir.resolve()
    resolved_target = target_path.resolve()
    try:
        resolved_target.relative_to(resolved_base)
    except ValueError as exc:
        raise ValidationAppError("Invalid file path outside permitted storage directory.") from exc
    return resolved_target


def normalize_column_name(name: str) -> str:
    """Normalize a column header for internal processing while preserving display names."""
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", str(name).strip().lower()).strip("_")
    return normalized or "column"


def sanitize_csv_cell_for_export(value) -> str:
    """Neutralize spreadsheet formula injection when exporting CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in FORMULA_PREFIXES:
        return f"'{text}"
    return text

