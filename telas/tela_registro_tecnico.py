from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
                             QFormLayout, QFrame, QSizePolicy, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QIntValidator
from PyQt5.QtWidgets import QGraphicsDropShadowEffect
from banco_de_dados import Tecnico
from database_config import session_scope
from telas.tela_base import TelaBaseComESC


class TelaRegistroTecnico(TelaBaseComESC):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('Registro de Técnico - Futurista')
        self.resize(600, 400)
        self.setMinimumSize(400, 300)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QLabel("Registro de Técnico")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #0D47A1; background-color: transparent;")
        title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        main_layout.addWidget(title_label)

        # Frame para o formulário
        form_frame = QFrame()
        form_frame.setObjectName("formFrame")
        form_layout = QFormLayout(form_frame)
        form_layout.setLabelAlignment(Qt.AlignRight)
        form_layout.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        form_layout.setHorizontalSpacing(20)
        form_layout.setVerticalSpacing(15)

        self.nome_input = QLineEdit()
        self.nome_input.setPlaceholderText("Digite o nome do técnico")
        self.nome_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        form_layout.addRow(QLabel('Nome:'), self.nome_input)

        self.matricula_input = QLineEdit()
        self.matricula_input.setPlaceholderText("Digite a matrícula do técnico")
        self.matricula_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        form_layout.addRow(QLabel('Matrícula:'), self.matricula_input)

        self.telefone_input = QLineEdit()
        self.telefone_input.setPlaceholderText("Digite o telefone do técnico")
        self.telefone_input.setValidator(QIntValidator())
        self.telefone_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        form_layout.addRow(QLabel('Telefone:'), self.telefone_input)

        main_layout.addWidget(form_frame)

        # Botão de salvar
        save_button_layout = QHBoxLayout()
        save_button_layout.addStretch()
        self.save_button = QPushButton('Salvar Técnico')
        self.save_button.setFixedSize(200, 40)
        self.save_button.clicked.connect(self.salvar_tecnico)
        save_button_layout.addWidget(self.save_button)
        save_button_layout.addStretch()
        main_layout.addLayout(save_button_layout)

        self.aplicar_estilo()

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
            QLineEdit {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                padding: 8px;
                font-size: 13px;
                color: #37474f;
            }
            QLineEdit:focus {
                border: 2px solid #546e7a;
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
            QFrame#formFrame {
                background: rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                padding: 10px;
            }
        """)

        # Adicionar sombra ao frame do formulário
        form_frame = self.findChild(QFrame, "formFrame")
        if form_frame:
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(15)
            shadow.setColor(QColor(0, 0, 0, 40))
            shadow.setOffset(0, 5)
            form_frame.setGraphicsEffect(shadow)

    def salvar_tecnico(self):
        nome = self.nome_input.text().strip()
        matricula = self.matricula_input.text().strip()
        telefone = self.telefone_input.text().strip()

        if nome and matricula and telefone:
            # Verificar se já existe um técnico com o mesmo nome ou matrícula
            with session_scope() as session:
                tecnico_existente = session.query(Tecnico).filter(
                (Tecnico.nome == nome) | (Tecnico.matricula == matricula)
            ).first()

            if tecnico_existente:
                QMessageBox.warning(self, 'Erro', 'Já existe um técnico com o mesmo nome ou matrícula.')
            else:
                try:
                    novo_tecnico = Tecnico(nome=nome, matricula=matricula, telefone=telefone)
                    session.add(novo_tecnico)
                    session.commit()
                    QMessageBox.information(self, 'Sucesso', 'Técnico registrado com sucesso!')
                    self.limpar_campos()
                except Exception as e:
                    session.rollback()
                    QMessageBox.critical(self, 'Erro', f'Erro ao registrar técnico: {e}')
        else:
            QMessageBox.warning(self, 'Erro', 'Todos os campos são obrigatórios.')

    def limpar_campos(self):
        self.nome_input.clear()
        self.matricula_input.clear()
        self.telefone_input.clear()

def abrir_tela_registro_tecnico(parent=None):
    tela = TelaRegistroTecnico(parent)
    tela.show()

if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    window = TelaRegistroTecnico()
    window.show()
    sys.exit(app.exec_())