"""Generate CSS custom properties, data-tkt-* attributes, and read static web assets."""

import os

from ..core.colors import contrast_fg, rgba, shift_hex
from ..core.config import WEB_DIR, get_radii
from .presets import ACCENTS, CARD_FONT_CHOICES, DENSITY_MAP, MONO_CHOICES, SANS_CHOICES, THEMES

_asset_cache = {}


def resolve_palette(cfg):
    t = dict(THEMES[cfg["theme"]])
    is_dark = t["is_dark"]
    if cfg["accent"] == "custom":
        accent = cfg["custom_accent"].strip()
    else:
        entry = ACCENTS.get(cfg["accent"], ACCENTS["sage"])
        accent = entry["dark"] if is_dark else entry["light"]
    t["accent"] = accent
    t["accent_hover"] = shift_hex(accent, 15 if is_dark else -14)
    t["accent_fg"] = contrast_fg(accent)
    t["accent_soft"] = rgba(accent, 0.16 if is_dark else 0.13)
    t["accent_sel"] = rgba(accent, 0.24 if is_dark else 0.18)
    t["accent_border"] = rgba(accent, 0.42 if is_dark else 0.36)
    for role in ("fail", "hard", "pass", "easy"):
        hx = t[role]
        t[f"{role}_fg"] = contrast_fg(hx)
        t[f"{role}_soft"] = rgba(hx, 0.15 if is_dark else 0.13)
        t[f"{role}_bd"] = rgba(hx, 0.36 if is_dark else 0.38)
    return t


def build_css_vars(cfg, p):
    d = DENSITY_MAP[cfg["density"]]
    rad = get_radii(cfg)
    is_dark = p["is_dark"]
    count_new = p["new"] if cfg["count_colors"] == "anki" else p["fg"]
    count_learn = p["learn"] if cfg["count_colors"] == "anki" else p["fg"]
    count_due = p["due"] if cfg["count_colors"] == "anki" else p["fg"]
    scroll = "rgba(255,255,255,0.16)" if is_dark else "rgba(0,0,0,0.18)"
    scroll_hov = "rgba(255,255,255,0.28)" if is_dark else "rgba(0,0,0,0.28)"

    pairs = [
        ("color-scheme", "dark" if is_dark else "light"),
        ("--tkt-bg", p["bg"]),
        ("--tkt-surface", p["surface"]),
        ("--tkt-surface-alt", p["surface_alt"]),
        ("--tkt-surface-hover", p["surface_hover"]),
        ("--tkt-pill", p["pill"]),
        ("--tkt-pill-hover", p["pill_hover"]),
        ("--tkt-border", p["border"]),
        ("--tkt-border-soft", p["border_soft"]),
        ("--tkt-border-strong", p["border_strong"]),
        ("--tkt-fg", p["fg"]),
        ("--tkt-fg-soft", p["fg_soft"]),
        ("--tkt-muted", p["muted"]),
        ("--tkt-zero", p["zero"]),
        ("--tkt-accent", p["accent"]),
        ("--tkt-accent-hover", p["accent_hover"]),
        ("--tkt-accent-fg", p["accent_fg"]),
        ("--tkt-accent-soft", p["accent_soft"]),
        ("--tkt-accent-border", p["accent_border"]),
        ("--tkt-new", count_new),
        ("--tkt-learn", count_learn),
        ("--tkt-due", count_due),
        ("--tkt-fail", p["fail"]),
        ("--tkt-fail-fg", p["fail_fg"]),
        ("--tkt-fail-soft", p["fail_soft"]),
        ("--tkt-fail-bd", p["fail_bd"]),
        ("--tkt-hard", p["hard"]),
        ("--tkt-hard-fg", p["hard_fg"]),
        ("--tkt-hard-soft", p["hard_soft"]),
        ("--tkt-hard-bd", p["hard_bd"]),
        ("--tkt-pass", p["pass"]),
        ("--tkt-pass-fg", p["pass_fg"]),
        ("--tkt-pass-soft", p["pass_soft"]),
        ("--tkt-pass-bd", p["pass_bd"]),
        ("--tkt-easy", p["easy"]),
        ("--tkt-easy-fg", p["easy_fg"]),
        ("--tkt-easy-soft", p["easy_soft"]),
        ("--tkt-easy-bd", p["easy_bd"]),
        ("--tkt-shadow", p["shadow"]),
        ("--tkt-dot", p["dot"]),
        ("--tkt-sans", SANS_CHOICES[cfg["sans_font"]][1]),
        ("--tkt-mono", MONO_CHOICES[cfg["mono_font"]][1]),
        ("--tkt-card-font", CARD_FONT_CHOICES[cfg["card_font"]][1]),
        ("--tkt-card-fs", f"{cfg['card_font_size']}px"),
        ("--tkt-card-width", f"{cfg['card_width']}px"),
        ("--tkt-fs", f"{cfg['ui_font_size']}px"),
        ("--tkt-r-panel", f"{rad['panel']}px"),
        ("--tkt-r-card", f"{rad['card']}px"),
        ("--tkt-r-ctrl", f"{rad['ctrl']}px"),
        ("--tkt-r-btn", f"{rad['btn']}px"),
        ("--tkt-r-seg-outer", f"{rad['seg_outer']}px"),
        ("--tkt-r-seg-inner", f"{rad['seg_inner']}px"),
        ("--tkt-r-row", f"{rad['row']}px"),
        ("--tkt-r-scroll", f"{rad['scroll']}px"),
        ("--tkt-row-pad", f"{d['row_pad']}px"),
        ("--tkt-table-py", f"{d['table_py']}px"),
        ("--tkt-table-px", f"{d['table_px']}px"),
        ("--tkt-pill-py", f"{d['pill_py']}px"),
        ("--tkt-pill-px", f"{d['pill_px']}px"),
        ("--tkt-scroll", scroll),
        ("--tkt-scroll-hov", scroll_hov),
        ("--canvas", p["bg"]),
        ("--canvas-elevated", p["surface"]),
        ("--canvas-inset", p["surface_alt"]),
        ("--canvas-overlay", p["surface"]),
        ("--canvas-code", p["surface_alt"]),
        ("--canvas-glass", p["surface"]),
        ("--canvas-toolbar", p["bg"]),
        ("--fg", p["fg"]),
        ("--fg-subtle", p["muted"]),
        ("--fg-disabled", p["zero"]),
        ("--fg-faint", p["zero"]),
        ("--fg-link", p["accent"]),
        ("--link", p["accent"]),
        ("--accent-card", p["accent"]),
        ("--border", p["border"]),
        ("--border-subtle", p["border_soft"]),
        ("--border-strong", p["border_strong"]),
        ("--border-focus", p["accent"]),
        ("--highlight-bg", p["accent_soft"]),
        ("--highlight-fg", p["fg"]),
        ("--selected-bg", p["accent_soft"]),
        ("--selected-fg", p["fg"]),
        ("--button-bg", p["pill"]),
        ("--button-hover-bg", p["pill_hover"]),
        ("--button-hover-border", p["border_strong"]),
        ("--button-primary-bg", p["accent"]),
        ("--button-primary-gradient-start", p["accent"]),
        ("--button-primary-gradient-end", p["accent"]),
        ("--button-primary-disabled", p["surface_alt"]),
        ("--scrollbar-bg", "transparent"),
        ("--scrollbar-fg", scroll),
        ("--scrollbar-fg-hover", scroll_hov),
        ("--scrollbar-fg-active", p["accent"]),
        ("--bs-body-bg", p["bg"]),
        ("--bs-body-color", p["fg"]),
        ("--bs-secondary-bg", p["surface"]),
        ("--bs-tertiary-bg", p["surface_alt"]),
        ("--bs-border-color", p["border"]),
        ("--bs-primary", p["accent"]),
        ("--bs-link-color", p["accent"]),
    ]
    body = "\n  ".join(
        f"{k}: {v};" if k == "color-scheme" else f"{k}: {v} !important;"
        for k, v in pairs
    )
    selectors = (
        ":root, html, body, html.night-mode, body.night-mode, .night-mode, "
        "html.night_mode, body.night_mode, .night_mode, html.nightMode, body.nightMode, "
        '.nightMode, [data-bs-theme="dark"], [data-bs-theme="light"]'
    )
    return f"{selectors} {{\n  {body}\n}}"


def build_attr_map(cfg, p, anki_dark):
    return {
        "data-tkt-align": cfg["layout_align"],
        "data-tkt-toolbar": cfg["toolbar_style"],
        "data-tkt-sync": cfg["sync_style"],
        "data-tkt-studied": cfg["studied_today"],
        "data-tkt-btnmode": cfg["button_colors"],
        "data-tkt-card-align": cfg["card_align"],
        "data-tkt-grid": "dots" if cfg.get("dot_grid") else "none",
        "data-tkt-invert-icons": "true" if (p["is_dark"] != bool(anki_dark)) else "false",
    }


def read_web_asset(filename):
    if filename not in _asset_cache:
        path = os.path.join(WEB_DIR, filename)
        with open(path, "r", encoding="utf-8") as f:
            _asset_cache[filename] = f.read()
    return _asset_cache[filename]
