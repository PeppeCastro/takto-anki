"""Takto for Anki bootstrap. Skips Anki hook registration when imported by unit tests."""

try:
    import aqt  # noqa: F401
except ModuleNotFoundError:
    aqt = None

if aqt is not None:
    from .core.hooks import register_hooks

    register_hooks(__package__ or __name__)
