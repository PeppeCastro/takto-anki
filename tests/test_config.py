import json

from takto_anki.core.config import load_settings, migrate_settings, validate_settings


def test_legacy_migration_v3_to_v5(tmp_path):
    legacy = tmp_path / "legacy.json"
    target = tmp_path / "user_files" / "settings.json"
    legacy.write_text(json.dumps({
        "schema_version": 3,
        "radius": "sharp",
        "button_colors": "tinted",
        "theme": "editorial_warm",
    }), encoding="utf-8")

    cfg = load_settings(settings_path=str(target), legacy_path=str(legacy))
    assert target.exists()
    assert cfg["radius"] == "square"
    assert cfg["button_colors"] == "text_hover_fill"
    assert cfg["theme"] == "editorial_warm"
    assert cfg["schema_version"] == 5
    assert cfg["dot_grid"] is False


def test_corrupt_json_falls_back(tmp_path):
    target = tmp_path / "settings.json"
    target.write_text("{not valid json", encoding="utf-8")
    cfg = load_settings(settings_path=str(target), legacy_path=None)
    assert cfg["theme"] == "graphite_warm"
    assert cfg["schema_version"] == 5


def test_validate_clamps_numbers():
    raw = {"ui_font_size": 999, "card_font_size": 2, "card_width": 5000, "custom_accent": "bad"}
    cfg = validate_settings(raw)
    assert cfg["ui_font_size"] == 16
    assert cfg["card_font_size"] == 15
    assert cfg["card_width"] == 880
    assert cfg["custom_accent"] == "#84ad8a"


def test_migrate_round_and_soft():
    d1, changed1 = migrate_settings({"schema_version": 2, "radius": "round"})
    d2, changed2 = migrate_settings({"schema_version": 2, "radius": "soft"})
    assert changed1 and d1["radius"] == "rounded"
    assert changed2 and d2["radius"] == "default"
