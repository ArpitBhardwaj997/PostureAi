from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class StatusCard(QFrame):
    """A small card with a title, a big value and an optional note. level: good | warn | bad | None."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("stat")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(2)
        self._title = QLabel(title)
        self._title.setObjectName("cardTitle")
        self.value = QLabel("-")
        self.value.setObjectName("cardValue")
        self.note = QLabel("")
        self.note.setObjectName("muted")
        self.note.setWordWrap(True)
        for w in (self._title, self.value, self.note):
            lay.addWidget(w)

    def set_value(self, text: str, note: str = "", level=None):
        self.value.setText(text)
        self.note.setText(note)
        self.note.setVisible(bool(note))
        self.value.setProperty("level", level or "")
        self.value.style().unpolish(self.value)
        self.value.style().polish(self.value)
