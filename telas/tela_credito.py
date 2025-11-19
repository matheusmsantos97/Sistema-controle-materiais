from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import Qt


class DeveloperCard(QtWidgets.QWidget):
    def __init__(self, role, name):
        super().__init__()
        layout = QtWidgets.QVBoxLayout()

        role_label = QtWidgets.QLabel(role)
        role_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #4a90e2;")
        layout.addWidget(role_label)

        name_label = QtWidgets.QLabel(name)
        name_label.setStyleSheet("font-size: 16px; color: #333333;")
        layout.addWidget(name_label)

        self.setLayout(layout)
        self.setStyleSheet("""
            background-color: white;
            border-radius: 10px;
            padding: 15px;
        """)

        # Adiciona sombra
        shadow = QtWidgets.QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QtGui.QColor(0, 0, 0, 60))
        shadow.setOffset(0, 0)
        self.setGraphicsEffect(shadow)


class TelaCreditos(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Créditos')
        self.setGeometry(100, 100, 500, 600)
        self.setStyleSheet("background-color: #f0f0f0;")
        self.init_ui()

    def init_ui(self):
        layout = QtWidgets.QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # Título
        title_label = QtWidgets.QLabel("Equipe de Desenvolvimento")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #4a90e2; margin-bottom: 20px;")
        layout.addWidget(title_label)

        # Cards dos desenvolvedores
        developers = [
            ("Coordenador", "Ricardo Paz"),
            ("Gerente", "Isabel Domingues"),
            ("Supervisor", "Marcelo de Paula"),
            ("Desenvolvedor", "Matheus de Medeiros")
        ]

        for role, name in developers:
            card = DeveloperCard(role, name)
            layout.addWidget(card)

        # Botão de fechar
        close_button = QtWidgets.QPushButton("Fechar")
        close_button.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 16px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #3a7fc1;
            }
        """)
        close_button.clicked.connect(self.close)
        layout.addWidget(close_button, alignment=Qt.AlignCenter)

        self.setLayout(layout)


if __name__ == '__main__':
    import sys

    app = QtWidgets.QApplication(sys.argv)
    window = TelaCreditos()
    window.show()
    sys.exit(app.exec_())