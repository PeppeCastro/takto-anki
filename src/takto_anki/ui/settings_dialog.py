"""Takto Settings dialog with custom tabs, scroll areas, and live preview."""

import copy

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QColor,
    QColorDialog,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    Qt,
    QVBoxLayout,
    QWidget,
    qconnect,
)

from ..core.colors import contrast_fg, rgba
from ..core.config import DEFAULT_SETTINGS, SETTINGS_PATH, get_cfg, get_radii, save_settings, set_cfg
from ..core.qt_themer import apply_all_live, chevron_path
from ..themes.presets import ACCENTS, CARD_FONT_CHOICES, MONO_CHOICES, SANS_CHOICES, THEMES
from ..themes.tokens import resolve_palette
from .widgets import SectionCard, SegmentedControl

_settings_dlg = None


class TaktoSettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tktSettingsDlg")
        self.setWindowTitle("Takto Settings")
        self.resize(720, 580)
        self.setMinimumSize(580, 420)

        self._original = copy.deepcopy(get_cfg())
        self._working = copy.deepcopy(self._original)
        self._syncing = False
        self._saved = False
        self._tab_btns = []
        self._theme_btns = {}
        self._accent_btns = {}
        self._segs = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(12)

        title = QLabel("Takto Settings")
        title.setObjectName("tktDlgTitle")
        sub = QLabel("Anteprima in tempo reale su Anki — premi Salva per confermare le modifiche.")
        sub.setObjectName("tktDlgSub")
        sub.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(sub)

        tab_strip = QFrame()
        tab_strip.setObjectName("tktTabStrip")
        tab_lay = QHBoxLayout(tab_strip)
        tab_lay.setContentsMargins(4, 4, 4, 4)
        tab_lay.setSpacing(4)
        for idx, name in enumerate(["Aspetto", "Layout e Barre", "Carte e Ripasso", "Sistema"]):
            btn = QPushButton(name)
            btn.setObjectName("tktTabBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(32)
            btn.clicked.connect(lambda _c, i=idx: self._switch_tab(i))
            self._tab_btns.append(btn)
            tab_lay.addWidget(btn, 1)
        root.addWidget(tab_strip)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._wrap_scroll(self._build_appearance_tab()))
        self.stack.addWidget(self._wrap_scroll(self._build_layout_tab()))
        self.stack.addWidget(self._wrap_scroll(self._build_cards_tab()))
        self.stack.addWidget(self._wrap_scroll(self._build_system_tab()))
        root.addWidget(self.stack, 1)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setObjectName("tktSep")
        root.addWidget(sep)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.btn_reset = QPushButton("Ripristina default")
        self.btn_reset.setObjectName("tktGhostBtn")
        self.btn_reset.setMinimumHeight(32)
        self.btn_cancel = QPushButton("Annulla")
        self.btn_cancel.setObjectName("tktSecBtn")
        self.btn_cancel.setMinimumHeight(32)
        self.btn_save = QPushButton("Salva")
        self.btn_save.setObjectName("tktPrimaryBtn")
        self.btn_save.setMinimumHeight(32)
        footer.addWidget(self.btn_reset)
        footer.addStretch(1)
        footer.addWidget(self.btn_cancel)
        footer.addWidget(self.btn_save)
        root.addLayout(footer)

        self._load_into_widgets(self._working)
        self._switch_tab(0)
        self._apply_dialog_qss()
        self._wire_signals()

    def _wrap_scroll(self, inner):
        sa = QScrollArea()
        sa.setObjectName("tktScroll")
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.Shape.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        sa.setWidget(inner)
        return sa

    def _make_seg(self, key, options, tooltip=None):
        seg = SegmentedControl(
            options,
            on_change=lambda val, k=key: self._on_seg(k, val),
            tooltip=tooltip,
        )
        self._segs[key] = seg
        return seg

    def _on_seg(self, key, val):
        if self._syncing:
            return
        self._working[key] = val
        self._on_change()

    def _build_appearance_tab(self):
        page = QWidget()
        page.setObjectName("tktPage")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 6, 8, 8)
        lay.setSpacing(14)

        lbl_t = QLabel("TEMA BASE")
        lbl_t.setObjectName("tktSectionLabel")
        lay.addWidget(lbl_t)
        t_grid = QGridLayout()
        t_grid.setSpacing(8)
        for i, (key, data) in enumerate(THEMES.items()):
            btn = QPushButton(data["label"])
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(42)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda _c, k=key: self._select_theme(k))
            self._theme_btns[key] = btn
            t_grid.addWidget(btn, i // 3, i % 3)
        lay.addLayout(t_grid)

        lbl_a = QLabel("COLORE D'ACCENTO")
        lbl_a.setObjectName("tktSectionLabel")
        lay.addWidget(lbl_a)
        a_grid = QGridLayout()
        a_grid.setSpacing(8)
        idx = 0
        for key, data in ACCENTS.items():
            if key == "custom":
                continue
            btn = QPushButton(data["label"])
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(34)
            btn.clicked.connect(lambda _c, k=key: self._select_accent(k))
            self._accent_btns[key] = btn
            a_grid.addWidget(btn, idx // 3, idx % 3)
            idx += 1
        self.btn_custom = QPushButton("Personalizzato…")
        self.btn_custom.setCheckable(True)
        self.btn_custom.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_custom.setMinimumHeight(34)
        self.btn_custom.clicked.connect(self._pick_custom_color)
        self._accent_btns["custom"] = self.btn_custom
        a_grid.addWidget(self.btn_custom, idx // 3, idx % 3)
        lay.addLayout(a_grid)

        r_sec = SectionCard("Forma globale e atmosfera")
        r_sec.add_row(
            0,
            "Raggio angoli",
            self._make_seg("radius", [("rounded", "Arrotondato"), ("square", "Squadrato"), ("default", "Default (Anki)")]),
        )
        self.chk_dot_grid = QCheckBox("Sfondo puntinato leggero (stile taccuino)")
        r_sec.grid.addWidget(self.chk_dot_grid, 1, 1)
        lay.addLayout(r_sec)

        f_sec = SectionCard("Tipografia interfaccia")
        self.cmb_sans = QComboBox()
        for k, v in SANS_CHOICES.items():
            self.cmb_sans.addItem(v[0], k)
        self.cmb_mono = QComboBox()
        for k, v in MONO_CHOICES.items():
            self.cmb_mono.addItem(v[0], k)
        self.spn_size = QSpinBox()
        self.spn_size.setRange(11, 16)
        self.spn_size.setSuffix(" px")
        f_sec.add_row(0, "Font UI (Sans)", self.cmb_sans)
        f_sec.add_row(1, "Font numeri (Mono)", self.cmb_mono)
        f_sec.add_row(2, "Dimensione UI", self.spn_size)
        lay.addLayout(f_sec)

        lay.addStretch(1)
        return page

    def _build_layout_tab(self):
        page = QWidget()
        page.setObjectName("tktPage")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 6, 8, 8)
        lay.setSpacing(14)

        d_sec = SectionCard("Mazzi e Panoramica")
        d_sec.add_row(0, "Posizione Deck", self._make_seg("layout_align", [("top", "In alto"), ("center", "Centrato")]))
        d_sec.add_row(1, "Densità", self._make_seg("density", [("compact", "Compatta"), ("normal", "Normale"), ("spacious", "Ariosa")]))
        d_sec.add_row(2, "Riga 'Studied today'", self._make_seg("studied_today", [("subtle", "Discreta"), ("normal", "Normale"), ("hidden", "Nascosta")]))
        lay.addLayout(d_sec)

        b_sec = SectionCard("Barre e Progress Bar")
        b_sec.add_row(0, "Toolbar superiore", self._make_seg("toolbar_style", [("pills", "Pillole"), ("segmented", "Barra unita")]))
        b_sec.add_row(1, "Tasto Sync", self._make_seg("sync_style", [("subtle", "Solo testo"), ("accent", "Colorato")]))
        b_sec.add_row(2, "Menu nativo", self._make_seg("menubar_style", [("blended", "Fuso"), ("subtle", "Attenuato")]))
        b_sec.add_row(3, "Progress Bar", self._make_seg("progress_style", [("thin", "Sottile"), ("medium", "Media"), ("hidden", "Nascosta")]))
        self.cmb_progress_col = QComboBox()
        self.cmb_progress_col.addItem("Accento tema", "accent")
        self.cmb_progress_col.addItem("Salvia", "sage")
        self.cmb_progress_col.addItem("Ambra", "amber")
        self.cmb_progress_col.addItem("Monocromo", "mono")
        b_sec.add_row(4, "Colore barra", self.cmb_progress_col)
        lay.addLayout(b_sec)

        lay.addStretch(1)
        return page

    def _build_cards_tab(self):
        page = QWidget()
        page.setObjectName("tktPage")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 6, 8, 8)
        lay.setSpacing(14)

        c_sec = SectionCard("Aspetto delle flashcard")
        self.cmb_card_layout = QComboBox()
        self.cmb_card_layout.addItem("Originale (solo colori tema)", "template")
        self.cmb_card_layout.addItem("Impilate", "stacked")
        self.cmb_card_layout.addItem("Flip 3D", "flip3d")
        self.cmb_card_layout.addItem("Flat essenziale", "flat")
        self.chk_prompt_back = QCheckBox("Mostra richiamo domanda sul retro (Flip 3D)")
        self.cmb_card_font = QComboBox()
        for k, v in CARD_FONT_CHOICES.items():
            self.cmb_card_font.addItem(v[0], k)
        self.spn_card_fs = QSpinBox()
        self.spn_card_fs.setRange(15, 28)
        self.spn_card_fs.setSuffix(" px")
        self.spn_card_w = QSpinBox()
        self.spn_card_w.setRange(520, 880)
        self.spn_card_w.setSingleStep(20)
        self.spn_card_w.setSuffix(" px")

        c_sec.add_row(0, "Modalità carta", self.cmb_card_layout)
        c_sec.grid.addWidget(self.chk_prompt_back, 1, 1)
        c_sec.add_row(2, "Font carta", self.cmb_card_font)
        c_sec.add_row(3, "Dimensione testo", self.spn_card_fs)
        c_sec.add_row(4, "Larghezza max", self.spn_card_w)
        c_sec.add_row(5, "Allineamento", self._make_seg("card_align", [("center", "Centrata"), ("top", "In alto")]))
        lay.addLayout(c_sec)

        r_sec = SectionCard("Pulsanti e contatori ripasso")
        r_sec.add_row(
            0,
            "Fail / Pass",
            self._make_seg(
                "button_colors",
                [("text_hover_fill", "Testo + hover"), ("tinted", "Tinte"), ("neutral", "Neutri")],
                tooltip="Standby neutro con testo colorato e riempimento pieno al passaggio del mouse.",
            ),
        )
        r_sec.add_row(1, "Contatori", self._make_seg("count_colors", [("anki", "Colori tema"), ("mono", "Monocromo")]))
        lay.addLayout(r_sec)

        tip = QLabel("Il cambio modalità carta (Impilate / Flip 3D / Flat) si applica dalla prossima domanda o risposta mostrata.")
        tip.setWordWrap(True)
        tip.setObjectName("tktDlgSub")
        lay.addWidget(tip)

        lay.addStretch(1)
        return page

    def _build_system_tab(self):
        page = QWidget()
        page.setObjectName("tktPage")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 6, 8, 8)
        lay.setSpacing(14)

        s_sec = SectionCard("Applicazione globale")
        self.chk_global = QCheckBox("Applica tema a TUTTE le finestre (Browse, Add, Stats, Preferences…)")
        desc = QLabel(
            "Aggiorna la palette Qt (compreso il ruolo Accent) e gli Shadow DOM dell'editor. "
            "Puoi attivare log dettagliati avviando Anki con TAKTO_DEBUG=1."
        )
        desc.setWordWrap(True)
        desc.setObjectName("tktDlgSub")
        s_sec.grid.addWidget(self.chk_global, 0, 0, 1, 2)
        s_sec.grid.addWidget(desc, 1, 0, 1, 2)
        lay.addLayout(s_sec)

        p_sec = SectionCard("File configurazione (protetto dagli aggiornamenti)")
        path_lbl = QLabel(SETTINGS_PATH)
        path_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_lbl.setWordWrap(True)
        path_lbl.setObjectName("tktDlgSub")
        p_sec.grid.addWidget(path_lbl, 0, 0, 1, 2)
        lay.addLayout(p_sec)

        lay.addStretch(1)
        return page

    def _switch_tab(self, idx):
        self.stack.setCurrentIndex(idx)
        for i, btn in enumerate(self._tab_btns):
            btn.setChecked(i == idx)

    def _wire_signals(self):
        for cmb in (self.cmb_sans, self.cmb_mono, self.cmb_progress_col, self.cmb_card_layout, self.cmb_card_font):
            qconnect(cmb.currentIndexChanged, self._on_change)
        qconnect(self.spn_size.valueChanged, self._on_change)
        qconnect(self.spn_card_fs.valueChanged, self._on_change)
        qconnect(self.spn_card_w.valueChanged, self._on_change)
        qconnect(self.chk_dot_grid.toggled, self._on_change)
        qconnect(self.chk_prompt_back.toggled, self._on_change)
        qconnect(self.chk_global.toggled, self._on_change)
        qconnect(self.btn_reset.clicked, self._reset_defaults)
        qconnect(self.btn_save.clicked, self._save_and_close)
        qconnect(self.btn_cancel.clicked, self.reject)
        qconnect(self.rejected, self._revert_on_cancel)

    def _select_theme(self, key):
        if self._syncing:
            return
        self._working["theme"] = key
        self._on_change()

    def _select_accent(self, key):
        if self._syncing:
            return
        self._working["accent"] = key
        self._on_change()

    def _refresh_swatches(self):
        p = resolve_palette(self._working)
        rad = get_radii(self._working)
        cur_theme = self._working["theme"]
        cur_accent = self._working["accent"]
        r_theme = rad["qt_panel"] if self._working["radius"] != "rounded" else 11
        r_acc = rad["qt_btn"]

        for k, btn in self._theme_btns.items():
            t = THEMES[k]
            active = k == cur_theme
            btn.setChecked(active)
            bd = f"2px solid {p['accent']}" if active else f"1px solid {p['border']}"
            btn.setStyleSheet(
                f"QPushButton {{ background-color: {t['surface']}; color: {t['fg']}; "
                f"border: {bd}; border-radius: {r_theme}px; padding: 8px 12px; "
                f"font-weight: {'600' if active else '500'}; }}"
                f"QPushButton:hover {{ border-color: {p['accent']}; background-color: {t['surface_hover']}; }}"
            )

        is_dark = p["is_dark"]
        for k, btn in self._accent_btns.items():
            active = k == cur_accent
            btn.setChecked(active)
            col = self._working["custom_accent"] if k == "custom" else ACCENTS[k]["dark" if is_dark else "light"]
            txt = contrast_fg(col) if active else p["fg"]
            bg = col if active else p["surface"]
            bd = f"2px solid {col}" if active else f"1px solid {rgba(col, 0.45)}"
            btn.setStyleSheet(
                f"QPushButton {{ background-color: {bg}; color: {txt}; "
                f"border: {bd}; border-radius: {r_acc}px; padding: 5px 12px; font-size: 12px; "
                f"font-weight: {'600' if active else '500'}; }}"
                f"QPushButton:hover {{ background-color: {rgba(col, 0.30)}; color: {p['fg']}; border-color: {col}; }}"
            )

    def _apply_dialog_qss(self):
        p = resolve_palette(self._working)
        rad = get_radii(self._working)
        scroll_thumb = "rgba(255,255,255,0.16)" if p["is_dark"] else "rgba(0,0,0,0.18)"
        chev = chevron_path(p["is_dark"])
        self.setStyleSheet(f"""
            QDialog#tktSettingsDlg, QScrollArea#tktScroll, QScrollArea#tktScroll > QWidget > QWidget, QWidget#tktPage {{
                background-color: {p['bg']};
                color: {p['fg']};
            }}
            QLabel#tktDlgTitle {{ font-size: 17px; font-weight: 600; color: {p['fg']}; }}
            QLabel#tktDlgSub {{ font-size: 12px; color: {p['muted']}; }}
            QLabel#tktSectionLabel {{ font-size: 10.5px; font-weight: 700; letter-spacing: 0.9px; color: {p['muted']}; margin-top: 2px; }}
            QLabel#tktRowLabel {{ font-size: 12.5px; color: {p['fg_soft']}; }}
            QFrame#tktCard, QFrame#tktTabStrip {{
                background-color: {p['surface']};
                border: 1px solid {p['border']};
                border-radius: {rad['qt_panel']}px;
            }}
            QPushButton#tktTabBtn {{
                background-color: transparent;
                color: {p['muted']};
                border: 1px solid transparent;
                border-radius: {max(1, rad['qt_tab'] - 2)}px;
                padding: 5px 10px;
                font-size: 12.5px;
                font-weight: 500;
            }}
            QPushButton#tktTabBtn:hover {{ background-color: {p['pill_hover']}; color: {p['fg']}; border-color: {p['border']}; }}
            QPushButton#tktTabBtn:checked {{ background-color: {p['accent_soft']}; color: {p['fg']}; border-color: {p['accent_border']}; font-weight: 600; }}
            QFrame#tktSegBox {{ background-color: {p['bg']}; border: 1px solid {p['border']}; border-radius: {rad['qt_ctrl']}px; }}
            QPushButton#tktSegBtn {{
                background-color: transparent;
                color: {p['muted']};
                border: 1px solid transparent;
                border-radius: {max(1, rad['qt_ctrl'] - 2)}px;
                padding: 4px 6px;
                font-size: 12px;
                font-weight: 500;
            }}
            QPushButton#tktSegBtn:hover {{ background-color: {p['surface_hover']}; color: {p['fg']}; }}
            QPushButton#tktSegBtn:checked {{ background-color: {p['accent_soft']}; color: {p['fg']}; border-color: {p['accent_border']}; font-weight: 600; }}
            QComboBox, QSpinBox {{
                background-color: {p['bg']};
                color: {p['fg']};
                border: 1px solid {p['border']};
                border-radius: {rad['qt_ctrl']}px;
                padding: 4px 10px;
                font-size: 12.5px;
            }}
            QComboBox:hover, QSpinBox:hover {{ border-color: {p['border_strong']}; }}
            QComboBox:focus, QSpinBox:focus {{ border-color: {p['accent']}; }}
            QComboBox::drop-down {{ border: none; width: 22px; padding-right: 4px; }}
            QComboBox::down-arrow {{ image: url("{chev}"); width: 12px; height: 12px; }}
            QComboBox QAbstractItemView {{
                background-color: {p['surface']};
                color: {p['fg']};
                border: 1px solid {p['border_strong']};
                border-radius: {rad['qt_menu']}px;
                selection-background-color: {p['accent_sel']};
                selection-color: {p['fg']};
                padding: 3px;
                outline: none;
            }}
            QCheckBox {{ color: {p['fg']}; font-size: 12.5px; spacing: 8px; }}
            QCheckBox::indicator {{ width: 15px; height: 15px; border-radius: {rad['qt_check']}px; border: 1px solid {p['border_strong']}; background-color: {p['bg']}; }}
            QCheckBox::indicator:hover {{ border-color: {p['accent']}; }}
            QCheckBox::indicator:checked {{ background-color: {p['accent']}; border-color: {p['accent']}; }}
            QFrame#tktSep {{ background-color: {p['border']}; color: {p['border']}; max-height: 1px; border: none; }}
            QPushButton#tktPrimaryBtn {{ background-color: {p['accent']}; color: {p['accent_fg']}; border: 1px solid transparent; border-radius: {rad['qt_btn']}px; padding: 6px 20px; font-weight: 600; }}
            QPushButton#tktPrimaryBtn:hover {{ background-color: {p['accent_hover']}; }}
            QPushButton#tktSecBtn {{ background-color: {p['pill']}; color: {p['fg']}; border: 1px solid {p['border']}; border-radius: {rad['qt_btn']}px; padding: 6px 16px; }}
            QPushButton#tktSecBtn:hover {{ background-color: {p['pill_hover']}; border-color: {p['border_strong']}; }}
            QPushButton#tktGhostBtn {{ background-color: transparent; color: {p['muted']}; border: 1px solid transparent; border-radius: {rad['qt_btn']}px; padding: 6px 12px; }}
            QPushButton#tktGhostBtn:hover {{ background-color: {p['pill']}; color: {p['fg']}; border-color: {p['border']}; }}
            QScrollBar:vertical {{ background: transparent; width: 7px; }}
            QScrollBar::handle:vertical {{ background: {scroll_thumb}; border-radius: {rad['scroll']}px; min-height: 24px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; height: 0; }}
        """)
        self._refresh_swatches()

    def _set_combo(self, cmb, val):
        idx = cmb.findData(val)
        if idx >= 0:
            cmb.setCurrentIndex(idx)

    def _load_into_widgets(self, cfg):
        self._syncing = True
        try:
            self._set_combo(self.cmb_sans, cfg["sans_font"])
            self._set_combo(self.cmb_mono, cfg["mono_font"])
            self.spn_size.setValue(int(cfg["ui_font_size"]))
            self.chk_dot_grid.setChecked(bool(cfg["dot_grid"]))
            self._set_combo(self.cmb_progress_col, cfg["progress_color"])
            self._set_combo(self.cmb_card_layout, cfg["card_layout"])
            self.chk_prompt_back.setChecked(bool(cfg["card_prompt_back"]))
            self._set_combo(self.cmb_card_font, cfg["card_font"])
            self.spn_card_fs.setValue(int(cfg["card_font_size"]))
            self.spn_card_w.setValue(int(cfg["card_width"]))
            self.chk_global.setChecked(bool(cfg["global_theme"]))
            for key, seg in self._segs.items():
                seg.set_value(cfg[key])
            self._refresh_swatches()
        finally:
            self._syncing = False

    def _read_widgets(self):
        out = copy.deepcopy(self._working)
        out.update({
            "sans_font": self.cmb_sans.currentData(),
            "mono_font": self.cmb_mono.currentData(),
            "ui_font_size": int(self.spn_size.value()),
            "dot_grid": self.chk_dot_grid.isChecked(),
            "progress_color": self.cmb_progress_col.currentData(),
            "card_layout": self.cmb_card_layout.currentData(),
            "card_prompt_back": self.chk_prompt_back.isChecked(),
            "card_font": self.cmb_card_font.currentData(),
            "card_font_size": int(self.spn_card_fs.value()),
            "card_width": int(self.spn_card_w.value()),
            "global_theme": self.chk_global.isChecked(),
        })
        return out

    def _on_change(self, *_args):
        if self._syncing:
            return
        self._working = self._read_widgets()
        cfg = set_cfg(self._working)
        self._apply_dialog_qss()
        apply_all_live(cfg)

    def _pick_custom_color(self, *_args):
        p = resolve_palette(self._working)
        col = QColorDialog.getColor(QColor(p["accent"]), self, "Scegli colore d'accento")
        if col.isValid():
            self._working["custom_accent"] = col.name()
            self._working["accent"] = "custom"
            self._on_change()
        else:
            self._refresh_swatches()

    def _reset_defaults(self, *_args):
        self._working = copy.deepcopy(DEFAULT_SETTINGS)
        self._load_into_widgets(self._working)
        self._on_change()

    def _save_and_close(self, *_args):
        self._working = self._read_widgets()
        cfg = set_cfg(self._working)
        save_settings(cfg)
        apply_all_live(cfg)
        self._saved = True
        self.accept()

    def _revert_on_cancel(self, *_args):
        if not self._saved:
            cfg = set_cfg(self._original)
            apply_all_live(cfg)


def open_settings_dialog():
    global _settings_dlg
    if _settings_dlg is not None and _settings_dlg.isVisible():
        _settings_dlg.raise_()
        _settings_dlg.activateWindow()
        return
    _settings_dlg = TaktoSettingsDialog(mw)

    def _clear(*_args):
        global _settings_dlg
        _settings_dlg = None

    qconnect(_settings_dlg.finished, _clear)
    _settings_dlg.show()
