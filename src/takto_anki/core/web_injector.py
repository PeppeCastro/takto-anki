"""Context classification, cached CSS/JS bundling, and live webview injection."""

import json

from aqt import mw
from aqt.qt import QColor

from ..themes.tokens import build_attr_map, build_css_vars, read_web_asset, resolve_palette
from .config import get_cfg, log

_CSS_FILES = {
    "Toolbar": "toolbar.css",
    "DeckBrowser": "deck_browser.css",
    "Overview": "overview.css",
    "BottomBar": "bottom_bar.css",
    "ReviewerBottomBar": "reviewer_bottom.css",
    "Reviewer": "reviewer.css",
    "Editor": "editor.css",
    "Stats": "stats.css",
}

_JS_FILES = {
    "Toolbar": "toolbar.js",
    "DeckBrowser": "deck_browser.js",
    "Overview": "overview.js",
    "Reviewer": "reviewer.js",
    "ReviewerBottomBar": "reviewer_bottom.js",
    "Editor": "editor_shadow.js",
}

_css_cache = {}


def anki_is_dark():
    try:
        from aqt.theme import theme_manager

        return bool(theme_manager.night_mode)
    except Exception:
        return True


def is_webview(obj):
    return (
        obj is not None
        and hasattr(obj, "eval")
        and hasattr(obj, "page")
        and callable(getattr(obj, "eval", None))
        and callable(getattr(obj, "page", None))
    )


def _ancestor_names(widget, depth=4):
    names = []
    cur = widget
    for _ in range(depth):
        if cur is None:
            break
        names.append(type(cur).__name__)
        try:
            cur = cur.parentWidget()
        except RuntimeError:
            break
    return names


def _url_hint(web):
    try:
        if hasattr(web, "url"):
            return (web.url().toString() or "").lower()
    except Exception:
        pass
    return ""


def classify_widget_context(web):
    names = _ancestor_names(web, depth=5)
    joined = " ".join(names)
    url = _url_hint(web)
    if "Preview" in joined or "CardLayout" in joined:
        return "Reviewer"
    if "Stats" in joined or "NewStats" in joined or "/stats" in url or "graphs" in url:
        return "Stats"
    if "Editor" in joined or "EditCurrent" in joined or "AddCards" in joined or "/editor" in url:
        return "Editor"
    return "GenericWeb"


def resolve_ctx_key(context):
    name = type(context).__name__
    if name in ("Toolbar", "TopToolbar"):
        return "Toolbar"
    if name == "DeckBrowser":
        return "DeckBrowser"
    if name == "Overview":
        return "Overview"
    if name == "Reviewer":
        return "Reviewer"
    if name in ("BottomBar", "DeckBrowserBottomBar", "OverviewBottomBar", "ToolbarBottom"):
        return "BottomBar"
    if name == "ReviewerBottomBar":
        return "ReviewerBottomBar"
    if "Preview" in name or "CardLayout" in name:
        return "Reviewer"
    if "Stats" in name or "NewStats" in name:
        return "Stats"
    if name == "Editor" or "EditCurrent" in name:
        return "Editor"
    if mw is not None:
        if context is getattr(mw, "toolbar", None):
            return "Toolbar"
        if context is getattr(mw, "bottomWeb", None):
            return "ReviewerBottomBar" if mw.state == "review" else "BottomBar"
    return "GenericWeb"


def _shadow_css(p):
    return (
        f":host {{ --canvas: {p['bg']} !important; --canvas-elevated: {p['surface']} !important; "
        f"--canvas-inset: {p['surface_alt']} !important; --fg: {p['fg']} !important; "
        f"--border: {p['border']} !important; --border-focus: {p['accent']} !important; "
        f"color: {p['fg']} !important; background: {p['surface']} !important; }} "
        f"anki-editable, [contenteditable='true'], textarea, input {{ "
        f"background: {p['surface']} !important; color: {p['fg']} !important; "
        f"caret-color: {p['accent']} !important; }} "
        f":host(:focus-within), [contenteditable='true']:focus, textarea:focus, input:focus {{ "
        f"outline: none !important; border-color: {p['accent']} !important; box-shadow: none !important; }}"
    )


def build_bundle(ctx_key, cfg, dark_host=None):
    if dark_host is None:
        dark_host = anki_is_dark()
    key = (ctx_key, dark_host, tuple(sorted(cfg.items())))
    cached = _css_cache.get(key)
    if cached is not None:
        return cached
    p = resolve_palette(cfg)
    tokens_css = build_css_vars(cfg, p)
    parts = [read_web_asset("base.css")]
    extra_file = _CSS_FILES.get(ctx_key)
    if extra_file:
        parts.append(read_web_asset(extra_file))
    ctx_css = "\n".join(parts)
    attrs = build_attr_map(cfg, p, dark_host)
    js_file = _JS_FILES.get(ctx_key)
    js_code = read_web_asset(js_file) if js_file else ""
    shadow = _shadow_css(p) if ctx_key == "Editor" else ""
    bundle = (tokens_css, ctx_css, attrs, js_code, shadow, p)
    if len(_css_cache) > 64:
        _css_cache.clear()
    _css_cache[key] = bundle
    return bundle


def _attrs_js(attrs):
    lines = [
        f"document.documentElement.setAttribute({json.dumps(k)},{json.dumps(v)});"
        for k, v in attrs.items()
    ]
    return "".join(lines)


def inject_live(web, ctx_key, cfg, state_name="", dark_host=None):
    if not is_webview(web):
        return
    try:
        tokens_css, ctx_css, attrs, js_code, shadow, p = build_bundle(ctx_key, cfg, dark_host)
        web.page().setBackgroundColor(QColor(p["bg"]))
        shadow_line = f"window.__taktoShadowCss={json.dumps(shadow)};" if shadow else ""
        script = (
            f"window.__taktoState={json.dumps(state_name or '')};"
            f"{shadow_line}"
            "(function(){"
            "var h=document.head||document.documentElement;"
            "function setSt(id,css){var s=document.getElementById(id);if(!s){s=document.createElement('style');s.id=id;}if(s.textContent!==css)s.textContent=css;h.appendChild(s);}"
            f"setSt('takto-tokens',{json.dumps(tokens_css)});"
            f"setSt('takto-ui',{json.dumps(ctx_css)});"
            f"{_attrs_js(attrs)}"
            "})();"
            f"{js_code}"
        )
        web.eval(script)
    except RuntimeError:
        log.debug("Skipped deleted webview in inject_live (%s)", ctx_key)
    except Exception:
        log.debug("inject_live failed for %s", ctx_key, exc_info=True)


def apply_to_webview_content(web_content, context):
    ctx_key = resolve_ctx_key(context)
    cfg = get_cfg()
    if ctx_key in ("Editor", "Stats", "GenericWeb") and not cfg["global_theme"]:
        return
    tokens_css, ctx_css, attrs, js_code, shadow, _p = build_bundle(ctx_key, cfg)
    web_content.head += (
        f"<style id='takto-tokens'>\n{tokens_css}\n</style>\n"
        f"<style id='takto-ui'>\n{ctx_css}\n</style>"
    )
    st = json.dumps(getattr(mw, "state", "") if mw else "")
    shadow_line = f"window.__taktoShadowCss={json.dumps(shadow)};" if shadow else ""
    bump_js = (
        "(function(){"
        "function apply(){var h=document.head||document.documentElement;"
        "['takto-tokens','takto-ui'].forEach(function(id){var s=document.getElementById(id);if(s&&h)h.appendChild(s);});"
        f"{_attrs_js(attrs)}"
        "}"
        "apply();document.addEventListener('DOMContentLoaded',apply);setTimeout(apply,140);"
        "})();"
    )
    web_content.body += f"<script>window.__taktoState={st};{shadow_line}{bump_js}{js_code}</script>"
