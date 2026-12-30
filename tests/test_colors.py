from takto_anki.core.colors import contrast_fg, contrast_ratio
from takto_anki.themes.presets import ACCENTS, THEMES


def test_theme_text_contrast():
    for name, theme in THEMES.items():
        assert contrast_ratio(theme["fg"], theme["bg"]) >= 7.0, f"Low bg contrast on {name}"
        assert contrast_ratio(theme["fg"], theme["surface"]) >= 7.0, f"Low surface contrast on {name}"
        assert contrast_ratio(theme["muted"], theme["surface"]) >= 3.5, f"Low muted contrast on {name}"


def test_accent_foreground_legible():
    for theme_name, theme in THEMES.items():
        key = "dark" if theme["is_dark"] else "light"
        for acc_name, acc in ACCENTS.items():
            fg = contrast_fg(acc[key])
            assert contrast_ratio(fg, acc[key]) >= 4.5, f"Poor contrast for {acc_name} on {theme_name}"
