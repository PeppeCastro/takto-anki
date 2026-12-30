"""Centralized Anki gui_hooks registration."""

from aqt import gui_hooks, mw
from aqt.qt import QAction, QTimer, qconnect

from ..ui.settings_dialog import open_settings_dialog
from .card_wrapper import CardWrapper
from .config import get_cfg, log
from .qt_themer import apply_all_live, style_addcards_buttons, style_progress_bars, theme_secondary_windows
from .web_injector import apply_to_webview_content

_wrapper = CardWrapper(max_entries=64)
_menu_action = None
_registered = False


def _on_card_will_show(text, card, kind):
    cfg = get_cfg()
    return _wrapper.wrap(
        text,
        getattr(card, "id", 0),
        kind,
        cfg.get("card_layout", "template"),
        prompt_back=cfg.get("card_prompt_back", True),
    )


def _on_state_did_change(new_state, _old_state):
    if new_state != "review":
        _wrapper.clear()
    apply_all_live()
    QTimer.singleShot(120, style_progress_bars)


def _on_after_render(*_args):
    apply_all_live()
    QTimer.singleShot(120, style_progress_bars)


def _on_add_cards_init(addcards):
    QTimer.singleShot(50, lambda w=addcards: style_addcards_buttons(w, enable=get_cfg()["global_theme"]))
    QTimer.singleShot(160, lambda: theme_secondary_windows(get_cfg()))


def _on_secondary_ready(*_args):
    if not get_cfg()["global_theme"]:
        return
    QTimer.singleShot(110, lambda: theme_secondary_windows(get_cfg()))


def _safe_hook(name, fn):
    hook = getattr(gui_hooks, name, None)
    if hook is not None and hasattr(hook, "append"):
        hook.append(fn)
    else:
        log.debug("Hook not available on this Anki version: %s", name)


def register_hooks(addon_pkg):
    global _registered
    if _registered:
        return
    _registered = True

    def _on_main_window_init(*_args):
        global _menu_action
        if mw is None:
            return
        try:
            _menu_action = QAction("Takto Settings…", mw)
            qconnect(_menu_action.triggered, open_settings_dialog)
            mw.form.menuTools.addAction(_menu_action)
        except Exception:
            log.debug("Failed adding Tools menu item", exc_info=True)
        try:
            mw.addonManager.setConfigAction(addon_pkg, open_settings_dialog)
        except Exception:
            log.debug("Failed registering config action", exc_info=True)
        QTimer.singleShot(140, lambda: apply_all_live(force_qt=True))

    _safe_hook("webview_will_set_content", apply_to_webview_content)
    _safe_hook("card_will_show", _on_card_will_show)
    _safe_hook("main_window_did_init", _on_main_window_init)
    _safe_hook("state_did_change", _on_state_did_change)
    _safe_hook("deck_browser_did_render", _on_after_render)
    _safe_hook("overview_did_refresh", _on_after_render)
    _safe_hook("reviewer_did_show_question", _on_after_render)
    _safe_hook("reviewer_did_show_answer", _on_after_render)
    _safe_hook("add_cards_did_init", _on_add_cards_init)
    _safe_hook("editor_did_init", _on_secondary_ready)
    _safe_hook("editor_did_load_note", _on_secondary_ready)
    _safe_hook("dialog_manager_did_open_dialog", _on_secondary_ready)
