"""Persist the floating window's visibility and opacity preferences.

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
# Hidden state must survive restarts, otherwise a user who turned the window off
# gets it back on the next launch.
DEFAULT_VISIBLE = True


@dataclass(frozen=True)
class FloatingSettings:
    opacity_percent: int = DEFAULT_OPACITY_PERCENT
    visible: bool = DEFAULT_VISIBLE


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
    """Read both preferences; missing or invalid fields fall back to defaults."""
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

    opacity = DEFAULT_OPACITY_PERCENT
    raw_opacity = document.get("opacity_percent")
    if raw_opacity is None:
        pass  # Older files only had opacity; absence is a valid default.
    elif isinstance(raw_opacity, bool) or not isinstance(raw_opacity, int):
        logger.warning("floating window opacity_percent is not an int: %r", raw_opacity)
    else:
        opacity = clamp_opacity_percent(raw_opacity)

    visible = DEFAULT_VISIBLE
    raw_visible = document.get("visible")
    if raw_visible is None:
        pass  # Backward compatible: files written before visibility existed.
    elif isinstance(raw_visible, bool):
        visible = raw_visible
    else:
        logger.warning("floating window visible is not a bool: %r", raw_visible)

    return FloatingSettings(opacity_percent=opacity, visible=visible)


def save_settings(settings: FloatingSettings, path: Path | None = None) -> bool:
    """Atomically write both preferences; failures are logged, never raised."""
    path = Path(path) if path is not None else settings_file_path()
    tmp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump({
                "version": SCHEMA_VERSION,
                "opacity_percent": clamp_opacity_percent(settings.opacity_percent),
                "visible": bool(settings.visible),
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
