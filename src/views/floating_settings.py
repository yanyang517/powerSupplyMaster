"""Persist the floating window's opacity preference.

Follows the same on-disk pattern as ``window_geometry.py`` and
``serial_port_settings.py``: a versioned JSON file, atomic replace, and a safe
fallback to defaults whenever the file is missing or unusable.  When frozen the
file sits next to the executable so it survives upgrades and stays writable.
"""

import json
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
CONFIG_DIR_NAME = "config"
SETTINGS_FILE_NAME = "floating_window.json"

# Keep the window clearly clickable: a nearly invisible always-on-top window is
# hard to recover once it covers the screen.
DEFAULT_OPACITY_PERCENT = 92
MIN_OPACITY_PERCENT = 10
MAX_OPACITY_PERCENT = 100


@dataclass(frozen=True)
class FloatingSettings:
    opacity_percent: int = DEFAULT_OPACITY_PERCENT


def settings_file_path(module_file: str = __file__) -> Path:
    """Absolute path of the settings file, independent of the process cwd."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / CONFIG_DIR_NAME / SETTINGS_FILE_NAME
    # This module lives in <repo>/src/views, so two levels up is the repo root.
    return Path(module_file).resolve().parents[2] / CONFIG_DIR_NAME / SETTINGS_FILE_NAME


def clamp_opacity_percent(value) -> int:
    """Clamp to the allowed range; unusable values fall back to the default."""
    if isinstance(value, bool) or not isinstance(value, int):
        return DEFAULT_OPACITY_PERCENT
    return min(MAX_OPACITY_PERCENT, max(MIN_OPACITY_PERCENT, value))


def load_settings(path: Path | None = None) -> FloatingSettings:
    """Read the opacity preference; missing or invalid content yields defaults."""
    path = Path(path) if path is not None else settings_file_path()
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return FloatingSettings()
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        logger.warning("floating window settings unreadable, using defaults: %s (%s)", path, exc)
        return FloatingSettings()

    if not isinstance(document, dict):
        logger.warning("floating window settings is not an object, using defaults: %s", path)
        return FloatingSettings()
    if document.get("version") != SCHEMA_VERSION:
        logger.warning("floating window settings version %r unsupported, using defaults: %s",
                       document.get("version"), path)
        return FloatingSettings()

    raw = document.get("opacity_percent")
    if raw is None:
        return FloatingSettings()
    if isinstance(raw, bool) or not isinstance(raw, int):
        logger.warning("floating window opacity_percent is not an int: %r", raw)
        return FloatingSettings()
    return FloatingSettings(opacity_percent=clamp_opacity_percent(raw))


def save_settings(settings: FloatingSettings, path: Path | None = None) -> bool:
    """Atomically write the opacity preference; failures are logged, never raised."""
    path = Path(path) if path is not None else settings_file_path()
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump({
                "version": SCHEMA_VERSION,
                "opacity_percent": clamp_opacity_percent(settings.opacity_percent),
            }, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp, path)
    except OSError as exc:
        logger.warning("failed to write floating window settings to %s (%s)", path, exc)
        try:
            if tmp.exists():
                os.remove(tmp)
        except OSError as cleanup_exc:
            logger.warning("failed to remove temporary floating window settings %s (%s)", tmp, cleanup_exc)
        return False
    return True
