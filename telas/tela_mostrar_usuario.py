from PyQt5 import QtCore
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QFrame, QSizePolicy, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QGraphicsDropShadowEffect
from banco_de_dados import Usuario
from database_config import session_scope
from telas.tela_base import TelaBaseComESC


class TelaMostrarUsuarios(TelaBaseComESC):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.showMaximized()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('Usuários Cadastrados - Futurista')
        self.resize(800, 600)
        self.setMinimumSize(600, 400)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QLabel("Usuários Cadastrados")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #0D47A1; background-color: transparent;")
        title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        main_layout.addWidget(title_label)

        # Frame para a tabela
        table_frame = QFrame()
        table_frame.setObjectName("tableFrame")
        table_layout = QVBoxLayout(table_frame)

        # Tabela de usuários
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(3)
        self.tabela.setHorizontalHeaderLabels(['ID', 'Nome', 'Username'])
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela.setAlternatingRowColors(True)
        table_layout.addWidget(self.tabela)

        main_layout.addWidget(table_frame)

        # Botão de atualizar
        refresh_button_layout = QHBoxLayout()
        refresh_button_layout.addStretch()
        self.refresh_button = QPushButton('Atualizar Lista')
        self.refresh_button.setFixedSize(200, 40)
        self.refresh_button.clicked.connect(self.mostrar_usuarios)
        refresh_button_layout.addWidget(self.refresh_button)
        refresh_button_layout.addStretch()
        main_layout.addLayout(refresh_button_layout)

        self.mostrar_usuarios()
        self.aplicar_estilo()
        QtCore.QTimer.singleShot(0, self.mostrar_usuarios)

    def mostrar_usuarios(self):
        try:
            with session_scope() as session:
                usuarios = session.query(Usuario).all()
                self.tabela.setRowCount(len(usuarios))

                for row, usuario in enumerate(usuarios):
                    self.tabela.setItem(row, 0, QTableWidgetItem(str(usuario.id)))
                    self.tabela.setItem(row, 1, QTableWidgetItem(usuario.nome))
                    self.tabela.setItem(row, 2, QTableWidgetItem(usuario.username))
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao carregar os usuários: {str(e)}")

    def aplicar_estilo(self):
        self.setStyleSheet("""
            QWidget {
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, 
                                                  stop:0 #e0e0e0, stop:1 #bdbdbd);
                color: #37474f;
                font-family: 'Roboto', sans-serif;
            }
            QLabel {
                background: none;
                border: none;
                padding: 0;
                margin: 0;
                font-size: 14px;
                font-weight: bold;
                color: #37474f;
            }
            QPushButton {
                background-color: #546e7a;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #607d8b;
            }
            QTableWidget {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                color: #37474f;
                font-size: 13px;
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #90a4ae;
                color: white;
            }
            QHeaderView::section {
                background-color: #546e7a;
                color: white;
                padding: 5px;
                border: 1px solid #78909c;
                font-weight: bold;
            }
            QFrame#tableFrame {
                background: rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                padding: 10px;
            }
        """)

        # Adicionar sombra ao frame da tabela
        table_frame = self.findChild(QFrame, "tableFrame")
        if table_frame:
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(15)
            shadow.setColor(QColor(0, 0, 0, 40))
            shadow.setOffset(0, 5)
            table_frame.setGraphicsEffect(shadow)

def abrir_tela_mostrar_usuarios(parent=None):
    tela = TelaMostrarUsuarios(parent)
    tela.showMaximized()

if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    window = TelaMostrarUsuarios()
    window.show()
    sys.exit(app.exec_())