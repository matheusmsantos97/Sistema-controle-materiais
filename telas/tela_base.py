from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QWidget


class TelaBaseComESC(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)  # Passa o parent corretamente para a classe base QWidget
        self.setWindowFlags(self.windowFlags() | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)
