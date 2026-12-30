# Takto for Anki

A tactile, calm, and cohesive UI engine for Anki, built to keep every window (Decks, Overview, Review, Browse, Add, Stats) quiet and consistent.

## Features (v0.5.0)

- **7 curated themes** spanning dark graphite, matte hardware light (*Studio Chiaro*), and warm dot-grid paper (*Carta Salvia*)
- **6 built-in accents** (including *Arancione Segnale*, tuned for WCAG AA contrast on light themes) plus custom hex picker
- **3 global corner presets** (*Arrotondato*, *Squadrato*, *Default Anki*) applied everywhere
- Optional subtle dot-grid background
- **Card presentation modes** (*Originale*, *Impilate*, *Flip 3D*, *Flat essenziale*) with safe duplicate-id stripping
- Dead-center Fail / Pass buttons with neutral standby and solid-fill hover
- Shadow DOM observer for Browse and Add editors
- Live preview settings window (`Tools -> Takto Settings...`)

## Installation

1. Download `takto_anki.ankiaddon` (from Releases or CI artifacts).
2. In Anki, open **Tools → Add-ons → Install from file...** and select the downloaded file.
3. Restart Anki.
4. Customize appearance from **Tools → Takto Settings...**.

## Compatibility

- Minimum Anki version declared in `manifest.json`: `231000` (Anki 23.10+)
- Verified on **Anki 26.11** (`Qt 6.11.2` / `PyQt 6.11.0`) on **Linux (Debian 13)**
- Windows and macOS have not been tested directly yet

## Troubleshooting

For verbose diagnostics (toolbar/webview heights and theming events), launch Anki from a terminal with:

```bash
TAKTO_DEBUG=1 anki
```

Logs are written to `stdout` (with `NullHandler` fallback when no console stream is available) so they do not trigger Anki's error popup.

## Development

```bash
ln -s ~/dev/takto-anki/src/takto_anki ~/.local/share/Anki2/addons21/takto_anki
pytest -v
python3 tools/build.py
TAKTO_DEBUG=1 anki
```

## License

See [LICENSE](LICENSE).
