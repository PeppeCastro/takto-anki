"""Settings persistence in user_files/, schema migrations, validation, and logging."""

import copy
import json
import logging
import os
import sys

from ..themes.presets import (
    ACCENTS,
    CARD_FONT_CHOICES,
    DEFAULT_SETTINGS,
    DENSITY_MAP,
    MONO_CHOICES,
    RADIUS_PRESETS,
    SANS_CHOICES,
    SCHEMA_VERSION,
    THEMES,
)
from .colors import hex_valid

ADDON_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_FILES_DIR = os.path.join(ADDON_DIR, "user_files")
SETTINGS_PATH = os.path.join(USER_FILES_DIR, "settings.json")
LEGACY_SETTINGS_PATH = os.path.join(ADDON_DIR, "settings.json")
WEB_DIR = os.path.join(ADDON_DIR, "web")
ASSETS_DIR = os.path.join(ADDON_DIR, "assets")

log = logging.getLogger("takto_anki")
if not log.handlers:
    _stream = sys.stdout if sys.stdout is not None else sys.__stdout__
    if _stream is not None:
        _handler = logging.StreamHandler(stream=_stream)
        _handler.setFormatter(logging.Formatter("[takto] %(levelname)s: %(message)s"))
        log.addHandler(_handler)
    else:
        log.addHandler(logging.NullHandler())
log.setLevel(logging.DEBUG if os.environ.get("TAKTO_DEBUG") == "1" else logging.WARNING)

_current_cfg = None


def migrate_settings(raw):
    """Apply incremental schema migrations on loaded raw dict."""
    if not isinstance(raw, dict):
        return copy.deepcopy(DEFAULT_SETTINGS), True

    data = copy.deepcopy(raw)
    try:
        ver = int(data.get("schema_version", 0) or 0)
    except (TypeError, ValueError):
        ver = 0

    changed = False
    if ver < 4:
        old_r_map = {"sharp": "square", "soft": "default", "round": "rounded"}
        if data.get("radius") in old_r_map:
            data["radius"] = old_r_map[data["radius"]]
        data["button_colors"] = "text_hover_fill"
        ver = 4
        changed = True

    if ver < 5:
        data.setdefault("dot_grid", False)
        ver = 5
        changed = True

    data["schema_version"] = SCHEMA_VERSION
    return data, changed


def validate_settings(raw):
    cfg = copy.deepcopy(DEFAULT_SETTINGS)
    if isinstance(raw, dict):
        for k, v in raw.items():
            if k in cfg:
                cfg[k] = v

    if cfg["theme"] not in THEMES:
        cfg["theme"] = DEFAULT_SETTINGS["theme"]
    if cfg["accent"] not in ACCENTS:
        cfg["accent"] = DEFAULT_SETTINGS["accent"]
    if not hex_valid(cfg["custom_accent"]):
        cfg["custom_accent"] = DEFAULT_SETTINGS["custom_accent"]
    if cfg["sans_font"] not in SANS_CHOICES:
        cfg["sans_font"] = DEFAULT_SETTINGS["sans_font"]
    if cfg["mono_font"] not in MONO_CHOICES:
        cfg["mono_font"] = DEFAULT_SETTINGS["mono_font"]
    if cfg["card_font"] not in CARD_FONT_CHOICES:
        cfg["card_font"] = DEFAULT_SETTINGS["card_font"]
    if cfg["density"] not in DENSITY_MAP:
        cfg["density"] = DEFAULT_SETTINGS["density"]
    if cfg["radius"] not in RADIUS_PRESETS:
        cfg["radius"] = DEFAULT_SETTINGS["radius"]
    if cfg["layout_align"] not in ("top", "center"):
        cfg["layout_align"] = "top"
    if cfg["toolbar_style"] not in ("pills", "segmented"):
        cfg["toolbar_style"] = "pills"
    if cfg["sync_style"] not in ("subtle", "accent"):
        cfg["sync_style"] = "subtle"
    if cfg["menubar_style"] not in ("blended", "subtle"):
        cfg["menubar_style"] = "blended"
    if cfg["progress_style"] not in ("thin", "medium", "hidden"):
        cfg["progress_style"] = "thin"
    if cfg["progress_color"] not in ("accent", "sage", "amber", "mono"):
        cfg["progress_color"] = "accent"
    if cfg["studied_today"] not in ("subtle", "normal", "hidden"):
        cfg["studied_today"] = "subtle"
    if cfg["count_colors"] not in ("anki", "mono"):
        cfg["count_colors"] = "anki"
    if cfg["button_colors"] not in ("text_hover_fill", "tinted", "neutral"):
        cfg["button_colors"] = "text_hover_fill"
    if cfg["card_layout"] not in ("template", "stacked", "flip3d", "flat"):
        cfg["card_layout"] = "template"
    if cfg["card_align"] not in ("center", "top"):
        cfg["card_align"] = "center"

    for key, lo, hi in (("ui_font_size", 11, 16), ("card_font_size", 15, 28), ("card_width", 520, 880)):
        try:
            cfg[key] = max(lo, min(hi, int(cfg[key])))
        except (TypeError, ValueError):
            cfg[key] = DEFAULT_SETTINGS[key]

    cfg["dot_grid"] = bool(cfg["dot_grid"])
    cfg["card_prompt_back"] = bool(cfg["card_prompt_back"])
    cfg["global_theme"] = bool(cfg["global_theme"])
    cfg["schema_version"] = SCHEMA_VERSION
    return cfg


def load_settings(settings_path=None, legacy_path=None):
    target = settings_path or SETTINGS_PATH
    legacy = legacy_path if legacy_path is not None else (LEGACY_SETTINGS_PATH if settings_path is None else None)
    source = target if os.path.exists(target) else (legacy if legacy and os.path.exists(legacy) else None)
    if source is None:
        return validate_settings(DEFAULT_SETTINGS)

    try:
        with open(source, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        log.warning("Could not read settings from %s (%s); using defaults.", source, exc)
        return validate_settings(DEFAULT_SETTINGS)

    migrated, changed = migrate_settings(raw)
    cfg = validate_settings(migrated)
    if changed or source != target:
        save_settings(cfg, settings_path=target)
    return cfg


def save_settings(cfg, settings_path=None):
    target = settings_path or SETTINGS_PATH
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except OSError as exc:
        log.warning("Failed to write settings to %s: %s", target, exc)


def get_cfg():
    global _current_cfg
    if _current_cfg is None:
        _current_cfg = load_settings()
    return _current_cfg


def set_cfg(cfg):
    global _current_cfg
    _current_cfg = validate_settings(cfg)
    return _current_cfg


def get_radii(cfg):
    return RADIUS_PRESETS.get(cfg.get("radius", "rounded"), RADIUS_PRESETS["rounded"])


def qt_signature(cfg):
    """Tuple capturing every setting that affects Qt QApplication QSS/palette."""
    return (
        cfg["theme"],
        cfg["accent"],
        cfg["custom_accent"],
        cfg["sans_font"],
        cfg["radius"],
        cfg["menubar_style"],
        cfg["global_theme"],
    )
