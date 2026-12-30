"""Reusable Qt widgets for Takto settings."""

from aqt.qt import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, Qt, QVBoxLayout


class SegmentedControl(QFrame):
    def __init__(self, options, on_change=None, tooltip=None, parent=None):
        super().__init__(parent)
        self.setObjectName("tktSegBox")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if tooltip:
            self.setToolTip(tooltip)
        self._on_change = on_change
        self._value = None
        self._buttons = {}

        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(3)
        for val, label in options:
            btn = QPushButton(label)
            btn.setObjectName("tktSegBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(28)
            btn.clicked.connect(lambda _c, v=val: self._picked(v))
            self._buttons[val] = btn
            lay.addWidget(btn, 1)

    def _picked(self, val):
        self.set_value(val)
        if self._on_change is not None:
            self._on_change(val)

    def value(self):
        return self._value

    def set_value(self, val):
        self._value = val
        for k, btn in self._buttons.items():
            btn.setChecked(k == val)


class SectionCard(QVBoxLayout):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setSpacing(6)
        lbl = QLabel(title.upper())
        lbl.setObjectName("tktSectionLabel")
        self.card = QFrame()
        self.card.setObjectName("tktCard")
        self.grid = QGridLayout(self.card)
        self.grid.setContentsMargins(14, 12, 14, 12)
        self.grid.setHorizontalSpacing(14)
        self.grid.setVerticalSpacing(10)
        self.grid.setColumnStretch(0, 0)
        self.grid.setColumnStretch(1, 1)
        self.addWidget(lbl)
        self.addWidget(self.card)

    def add_row(self, row, label_text, widget):
        lbl = QLabel(label_text)
        lbl.setObjectName("tktRowLabel")
        lbl.setMinimumWidth(132)
        lbl.setWordWrap(True)
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if hasattr(widget, "setMinimumHeight") and widget.__class__.__name__ in ("QComboBox", "QSpinBox"):
            widget.setMinimumHeight(32)
        self.grid.addWidget(lbl, row, 0)
        self.grid.addWidget(widget, row, 1)
