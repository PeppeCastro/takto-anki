# Takto for Anki

A tactile, calm, and cohesive UI engine for Anki, built to keep every window (Decks, Overview, Review, Browse, Add, Stats) quiet and consistent.

## Features (v0.5)
- 7 curated themes spanning dark graphite, matte hardware light (Studio Chiaro), and warm dot-grid paper (Carta Salvia)
- 6 built-in accents (including Arancione Segnale) plus custom hex picker
- 3 global corner presets (Arrotondato, Squadrato, Default Anki) applied everywhere
- Optional subtle dot-grid background
- Card presentation modes (Originale, Impilate, Flip 3D, Flat essenziale) with safe duplicate-id stripping
- Dead-center Fail / Pass buttons with neutral standby and solid-fill hover
- Shadow DOM observer for Browse and Add editors
- Live preview settings window (Tools -> Takto Settings...)

## Development

    ln -s ~/dev/takto-anki/src/takto_anki ~/.local/share/Anki2/addons21/takto_anki
    pytest -v
    python3 tools/build.py
    TAKTO_DEBUG=1 anki
