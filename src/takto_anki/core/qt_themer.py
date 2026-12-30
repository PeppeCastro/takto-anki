"""Global Qt palette & QSS manager with signature caching and clean AddCards handling."""

import os
import re

from aqt import mw
from aqt.qt import (
    QApplication,
    QColor,
    QDialog,
    QDialogButtonBox,
    QPalette,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from ..themes.presets import ACCENTS, SANS_CHOICES
from ..themes.tokens import resolve_palette
from .config import ASSETS_DIR, get_cfg, get_radii, log, qt_signature
from .web_injector import anki_is_dark, classify_widget_context, inject_live, is_webview

_MARKER_RE = re.compile(r"/\* TAKTO_START \*/.*?/\* TAKTO_END \*/", re.S)
_orig_palette = None
_last_qt_sig = None


def chevron_path(is_dark):
    fname = "chevron-light.svg" if is_dark else "chevron-dark.svg"
    return os.path.join(ASSETS_DIR, fname).replace("\\", "/")


def build_qpalette(p):
    pal = QPalette()
    bg = QColor(p["bg"])
    surf = QColor(p["surface"])
    surf_alt = QColor(p["surface_alt"])
    fg = QColor(p["fg"])
    muted = QColor(p["muted"])
    pill = QColor(p["pill"])
    acc = QColor(p["accent"])
    acc_fg = QColor(p["accent_fg"])

    pal.setColor(QPalette.ColorRole.Window, bg)
    pal.setColor(QPalette.ColorRole.WindowText, fg)
    pal.setColor(QPalette.ColorRole.Base, surf)
    pal.setColor(QPalette.ColorRole.AlternateBase, surf_alt)
    pal.setColor(QPalette.ColorRole.ToolTipBase, surf)
    pal.setColor(QPalette.ColorRole.ToolTipText, fg)
    pal.setColor(QPalette.ColorRole.Text, fg)
    pal.setColor(QPalette.ColorRole.Button, pill)
    pal.setColor(QPalette.ColorRole.ButtonText, fg)
    pal.setColor(QPalette.ColorRole.BrightText, acc_fg)
    pal.setColor(QPalette.ColorRole.Link, acc)
    pal.setColor(QPalette.ColorRole.LinkVisited, acc)
    pal.setColor(QPalette.ColorRole.Highlight, acc)
    pal.setColor(QPalette.ColorRole.HighlightedText, acc_fg)
    pal.setColor(QPalette.ColorRole.PlaceholderText, muted)
    if hasattr(QPalette.ColorRole, "Accent"):
        pal.setColor(QPalette.ColorRole.Accent, acc)
    return pal


def build_qss(cfg, p, global_mode):
    rad = get_radii(cfg)
    qt_font = SANS_CHOICES[cfg["sans_font"]][2]
    font_line = f'font-family: "{qt_font}";' if qt_font else ""
    menu_fg = p["muted"] if cfg["menubar_style"] == "subtle" else p["fg"]
    border_col = "transparent" if cfg["menubar_style"] == "subtle" else p["border_soft"]
    scroll_thumb = "rgba(255,255,255,0.16)" if p["is_dark"] else "rgba(0,0,0,0.18)"
    scroll_hover = "rgba(255,255,255,0.28)" if p["is_dark"] else "rgba(0,0,0,0.28)"
    chev = chevron_path(p["is_dark"])

    shell = f"""/* TAKTO_START */
QMainWindow, QWidget#centralwidget, QDockWidget {{
  background-color: {p['bg']};
  color: {p['fg']};
  border: none;
}}
QMenuBar {{
  background-color: {p['bg']};
  color: {menu_fg};
  border: none;
  border-bottom: 1px solid {border_col};
  padding: 2px 6px;
  font-size: 12px;
  {font_line}
}}
QMenuBar::item {{ background: transparent; padding: 4px 9px; border-radius: {rad['qt_ctrl']}px; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ background-color: {p['pill_hover']}; color: {p['fg']}; }}
QMenu {{
  background-color: {p['surface']};
  color: {p['fg']};
  border: 1px solid {p['border_strong']};
  border-radius: {rad['qt_menu']}px;
  padding: 4px;
  font-size: 12.5px;
  {font_line}
}}
QMenu::item {{ padding: 6px 24px 6px 12px; border-radius: {rad['qt_ctrl']}px; }}
QMenu::item:selected {{ background-color: {p['pill_hover']}; color: {p['fg']}; }}
QMenu::separator {{ height: 1px; background: {p['border']}; margin: 4px 8px; }}
QStatusBar {{ background-color: {p['bg']}; color: {p['muted']}; border: none; }}
"""
    if not global_mode:
        return shell + "/* TAKTO_END */"

    extra = f"""
QDialog, QMessageBox, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget {{
  background-color: {p['bg']};
  color: {p['fg']};
}}
QLabel {{ color: {p['fg']}; background: transparent; }}
QToolTip {{
  background-color: {p['surface_alt']};
  color: {p['fg']};
  border: 1px solid {p['border_strong']};
  border-radius: {rad['qt_ctrl']}px;
  padding: 4px 8px;
}}
QGroupBox {{
  border: 1px solid {p['border']};
  border-radius: {rad['qt_panel']}px;
  margin-top: 10px;
  padding: 12px 10px 10px 10px;
  color: {p['muted']};
  font-weight: 600;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 5px; background-color: {p['bg']}; }}
QTabWidget::pane {{ border: 1px solid {p['border']}; border-radius: {rad['qt_panel']}px; background-color: {p['bg']}; top: -1px; }}
QTabBar::tab {{
  background: transparent;
  color: {p['muted']};
  padding: 7px 14px;
  margin-right: 4px;
  border-top-left-radius: {rad['qt_tab']}px;
  border-top-right-radius: {rad['qt_tab']}px;
  border: 1px solid transparent;
  font-size: 12.5px;
  font-weight: 500;
}}
QTabBar::tab:hover {{ color: {p['fg']}; background-color: {p['pill_hover']}; border-color: {p['border']}; }}
QTabBar::tab:selected {{ color: {p['fg']}; background-color: {p['accent_soft']}; border-color: {p['accent_border']}; }}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
  background-color: {p['surface']};
  color: {p['fg']};
  border: 1px solid {p['border']};
  border-radius: {rad['qt_ctrl']}px;
  padding: 4px 8px;
  selection-background-color: {p['accent_sel']};
  selection-color: {p['fg']};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
  border: 1px solid {p['accent']};
}}
QComboBox::drop-down {{ border: none; width: 22px; padding-right: 4px; }}
QComboBox::down-arrow {{ image: url("{chev}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{
  background-color: {p['surface']};
  color: {p['fg']};
  border: 1px solid {p['border_strong']};
  border-radius: {rad['qt_menu']}px;
  selection-background-color: {p['accent_sel']};
  selection-color: {p['fg']};
  outline: none;
  padding: 3px;
}}
QPushButton, QDialogButtonBox QPushButton, QPushButton:default, QPushButton[default="true"] {{
  background-color: {p['pill']};
  color: {p['fg']};
  border: 1px solid {p['border']};
  border-radius: {rad['qt_btn']}px;
  padding: 5px 14px;
  font-size: 12.5px;
  outline: none;
}}
QPushButton:hover, QDialogButtonBox QPushButton:hover {{ background-color: {p['pill_hover']}; border-color: {p['border_strong']}; }}
QPushButton:pressed, QDialogButtonBox QPushButton:pressed {{ background-color: {p['surface_hover']}; }}
QPushButton:disabled, QDialogButtonBox QPushButton:disabled {{ color: {p['muted']}; border-color: {p['border_soft']}; }}
QPushButton#taktoAddPrimary, QPushButton#tktPrimaryBtn {{
  background-color: {p['accent']};
  color: {p['accent_fg']};
  border: 1px solid transparent;
  border-radius: {rad['qt_btn']}px;
  font-weight: 600;
}}
QPushButton#taktoAddPrimary:hover, QPushButton#tktPrimaryBtn:hover {{ background-color: {p['accent_hover']}; }}
QToolButton {{ background: transparent; color: {p['fg_soft']}; border: 1px solid transparent; border-radius: {rad['qt_ctrl']}px; padding: 3px; }}
QToolButton:hover {{ background-color: {p['pill_hover']}; color: {p['fg']}; }}
QToolButton:checked {{ background-color: {p['accent_soft']}; border-color: {p['accent_border']}; color: {p['accent']}; }}
QTreeView, QListView, QTableView, QListWidget, QTreeWidget, QTableWidget {{
  background-color: {p['surface']};
  alternate-background-color: {p['surface_alt']};
  color: {p['fg']};
  border: 1px solid {p['border_soft']};
  border-radius: {rad['qt_panel']}px;
  gridline-color: {p['border_soft']};
  selection-background-color: {p['accent_sel']};
  selection-color: {p['fg']};
  outline: none;
}}
QTreeView::item, QListView::item, QTableView::item {{ padding: 3px 6px; }}
QTreeView::item:hover, QListView::item:hover {{ background-color: {p['surface_hover']}; }}
QTreeView::item:selected, QListView::item:selected, QTableView::item:selected {{ background-color: {p['accent_sel']}; color: {p['fg']}; }}
QHeaderView::section {{
  background-color: {p['surface_alt']};
  color: {p['muted']};
  border: none;
  border-right: 1px solid {p['border_soft']};
  border-bottom: 1px solid {p['border']};
  padding: 5px 8px;
  font-size: 11.5px;
  font-weight: 600;
}}
QSplitter::handle {{ background-color: {p['border_soft']}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {scroll_thumb}; border-radius: {rad['scroll']}px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {scroll_hover}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; height: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {scroll_thumb}; border-radius: {rad['scroll']}px; min-width: 24px; }}
QScrollBar::handle:horizontal:hover {{ background: {scroll_hover}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal, QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; width: 0; }}
QCheckBox, QRadioButton {{ color: {p['fg']}; spacing: 8px; background: transparent; }}
QCheckBox::indicator {{
  width: 15px;
  height: 15px;
  border-radius: {rad['qt_check']}px;
  border: 1px solid {p['border_strong']};
  background-color: {p['surface']};
}}
QCheckBox::indicator:hover {{ border-color: {p['accent']}; }}
QCheckBox::indicator:checked {{ background-color: {p['accent']}; border-color: {p['accent']}; }}
/* TAKTO_END */"""
    return shell + extra


def _repolish(widget):
    st = widget.style()
    if st is not None:
        st.unpolish(widget)
        st.polish(widget)
        widget.update()


def style_addcards_buttons(win, enable=True):
    try:
        form = getattr(win, "form", None)
        bb = getattr(form, "buttonBox", None) if form is not None else None
        primary = getattr(win, "addButton", None)
        if primary is None and bb is not None:
            for b in bb.findChildren(QPushButton):
                role = bb.buttonRole(b)
                if role in (QDialogButtonBox.ButtonRole.AcceptRole, QDialogButtonBox.ButtonRole.YesRole):
                    primary = b
                    break
        if primary is None and bb is not None:
            for b in bb.findChildren(QPushButton):
                txt = (b.text() or "").replace("&", "").strip().lower()
                if txt in ("add", "aggiungi"):
                    primary = b
                    break

        if primary is not None:
            target_name = "taktoAddPrimary" if enable else ""
            if primary.objectName() != target_name and (enable or primary.objectName() == "taktoAddPrimary"):
                primary.setObjectName(target_name)
                _repolish(primary)
    except RuntimeError:
        log.debug("AddCards window already destroyed")
    except Exception:
        log.debug("Failed to tag AddCards primary button", exc_info=True)


def style_progress_bars(cfg=None, p=None):
    if mw is None:
        return
    if cfg is None:
        cfg = get_cfg()
    if p is None:
        p = resolve_palette(cfg)

    mode = cfg["progress_style"]
    pcol_key = cfg["progress_color"]
    if pcol_key == "sage":
        chunk_color = ACCENTS["sage"]["dark" if p["is_dark"] else "light"]
    elif pcol_key == "amber":
        chunk_color = ACCENTS["amber"]["dark" if p["is_dark"] else "light"]
    elif pcol_key == "mono":
        chunk_color = p["fg"]
    else:
        chunk_color = p["accent"]

    track_color = p["surface"] if p["is_dark"] else p["pill"]

    for bar in mw.findChildren(QProgressBar):
        try:
            ancestor = bar.parentWidget()
            in_dialog = False
            while ancestor is not None and ancestor is not mw:
                if isinstance(ancestor, QDialog):
                    in_dialog = True
                    break
                ancestor = ancestor.parentWidget()
            if in_dialog:
                continue
            bar.setTextVisible(False)
            if mode == "hidden":
                bar.setFixedHeight(0)
                bar.setStyleSheet(
                    "QProgressBar { background: transparent; border: none; max-height: 0px; min-height: 0px; margin: 0; padding: 0; }"
                    "QProgressBar::chunk { background: transparent; }"
                )
            else:
                h = 4 if mode == "thin" else 7
                if cfg["radius"] == "square":
                    r_px = 0
                elif cfg["radius"] == "rounded":
                    r_px = max(1, h // 2)
                else:
                    r_px = min(2, h // 2)
                bar.setFixedHeight(h)
                bar.setStyleSheet(
                    f"QProgressBar {{ background-color: {track_color}; border: none; border-radius: {r_px}px; "
                    f"min-height: {h}px; max-height: {h}px; margin: 0px 14px 2px 14px; padding: 0px; }}"
                    f"QProgressBar::chunk {{ background-color: {chunk_color}; border-radius: {r_px}px; }}"
                )
        except RuntimeError:
            continue
        except Exception:
            log.debug("Failed styling progress bar", exc_info=True)


def apply_qt_theme(cfg, p, force=False):
    global _orig_palette, _last_qt_sig
    app = QApplication.instance()
    if app is None or mw is None:
        return False
    sig = qt_signature(cfg)
    if not force and sig == _last_qt_sig:
        return False
    _last_qt_sig = sig

    try:
        if _orig_palette is None:
            _orig_palette = QPalette(app.palette())
        app_qss = _MARKER_RE.sub("", app.styleSheet() or "").strip()
        mw_qss = _MARKER_RE.sub("", mw.styleSheet() or "").strip()
        if cfg["global_theme"]:
            block = build_qss(cfg, p, global_mode=True)
            app.setPalette(build_qpalette(p))
            app.setStyleSheet((app_qss + "\n\n" + block).strip() if app_qss else block)
            mw.setStyleSheet(mw_qss)
        else:
            block = build_qss(cfg, p, global_mode=False)
            app.setStyleSheet(app_qss)
            if _orig_palette is not None:
                app.setPalette(_orig_palette)
            mw.setStyleSheet((mw_qss + "\n\n" + block).strip() if mw_qss else block)
        return True
    except Exception:
        log.debug("apply_qt_theme failed", exc_info=True)
        return False


def theme_secondary_windows(cfg):
    app = QApplication.instance()
    if app is None:
        return
    dark_host = anki_is_dark()
    skip_webs = set()
    if mw is not None:
        for w in (getattr(mw, "web", None), getattr(mw, "bottomWeb", None)):
            if w is not None:
                skip_webs.add(id(w))
        tb = getattr(mw, "toolbar", None)
        if tb is not None and getattr(tb, "web", None) is not None:
            skip_webs.add(id(tb.web))

    for top in app.topLevelWidgets():
        try:
            if top is mw or not top.isVisible():
                continue
            if type(top).__name__ == "AddCards":
                style_addcards_buttons(top, enable=cfg["global_theme"])
            if not cfg["global_theme"]:
                continue
            for w in top.findChildren(QWidget):
                if id(w) in skip_webs or not is_webview(w):
                    continue
                ctx_key = classify_widget_context(w)
                inject_live(w, ctx_key, cfg, state_name="review" if ctx_key == "Reviewer" else "", dark_host=dark_host)
        except RuntimeError:
            continue
        except Exception:
            log.debug("theme_secondary_windows error", exc_info=True)


def apply_all_live(cfg=None, force_qt=False):
    if mw is None:
        return
    if cfg is None:
        cfg = get_cfg()
    p = resolve_palette(cfg)
    dark_host = anki_is_dark()

    apply_qt_theme(cfg, p, force=force_qt)
    style_progress_bars(cfg, p)

    try:
        if getattr(mw, "toolbar", None) and getattr(mw.toolbar, "web", None):
            tb_h = max(50, int(cfg["ui_font_size"]) + 38)
            mw.toolbar.web.setFixedHeight(tb_h)
            mw.toolbar.web.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            log.debug(
                "Heights -> toolbar=%s (min=%s max=%s) web=%s bottom=%s",
                mw.toolbar.web.height(),
                mw.toolbar.web.minimumHeight(),
                mw.toolbar.web.maximumHeight(),
                mw.web.height() if getattr(mw, "web", None) else None,
                mw.bottomWeb.height() if getattr(mw, "bottomWeb", None) else None,
            )
        if getattr(mw, "bottomWeb", None):
            mw.bottomWeb.setMinimumHeight(64 if mw.state == "review" else 50)
    except RuntimeError:
        pass
    except Exception:
        log.debug("Toolbar height update failed", exc_info=True)

    st = getattr(mw, "state", "") or ""
    if getattr(mw, "toolbar", None) and getattr(mw.toolbar, "web", None):
        inject_live(mw.toolbar.web, "Toolbar", cfg, state_name=st, dark_host=dark_host)

    if getattr(mw, "bottomWeb", None):
        bkey = "ReviewerBottomBar" if st == "review" else "BottomBar"
        inject_live(mw.bottomWeb, bkey, cfg, state_name=st, dark_host=dark_host)

    if getattr(mw, "web", None) and st in ("deckBrowser", "overview", "review"):
        mkey = {"deckBrowser": "DeckBrowser", "overview": "Overview", "review": "Reviewer"}[st]
        inject_live(mw.web, mkey, cfg, state_name=st, dark_host=dark_host)

    theme_secondary_windows(cfg)
