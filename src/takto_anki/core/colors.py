"""Pure color math helpers (no Qt/Anki dependency)."""

import re

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def hex_valid(value):
    return isinstance(value, str) and bool(_HEX_RE.match(value.strip()))


def hex_to_rgb(hex_color):
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgba(hex_color, alpha):
    r, g, b = hex_to_rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha:.3f})"


def shift_hex(hex_color, delta):
    r, g, b = hex_to_rgb(hex_color)
    r = max(0, min(255, int(r + delta)))
    g = max(0, min(255, int(g + delta)))
    b = max(0, min(255, int(b + delta)))
    return f"#{r:02x}{g:02x}{b:02x}"


def relative_luminance(hex_color):
    r, g, b = hex_to_rgb(hex_color)

    def _lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(fg_hex, bg_hex):
    l1 = relative_luminance(fg_hex)
    l2 = relative_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def contrast_fg(hex_color):
    dark_fg = "#161513"
    light_fg = "#f8f6f2"
    return dark_fg if contrast_ratio(dark_fg, hex_color) >= contrast_ratio(light_fg, hex_color) else light_fg
