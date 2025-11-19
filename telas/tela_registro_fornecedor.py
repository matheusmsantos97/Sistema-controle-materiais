from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
from banco_de_dados import Fornecedor
from database_config import session_scope
import re

from telas.tela_base import TelaBaseComESC


class TelaRegistroFornecedor(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.showMaximized()

    def init_ui(self):
        self.setWindowTitle('Registrar Fornecedor')
        self.setGeometry(100, 100, 600, 400)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QLabel("Registro de Fornecedor")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #0D47A1; background-color: transparent;")
        main_layout.addWidget(title_label)

        # Frame para o formulário
        form_frame = QtWidgets.QFrame()
        form_frame.setObjectName("formFrame")
        form_layout = QtWidgets.QFormLayout(form_frame)
        form_layout.setLabelAlignment(QtCore.Qt.AlignRight)
        form_layout.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop)
        form_layout.setHorizontalSpacing(20)
        form_layout.setVerticalSpacing(15)

        self.nome_input = QLineEdit()
        self.nome_input.setPlaceholderText('Digite o nome do fornecedor')
        form_layout.addRow(QLabel('Nome:'), self.nome_input)

        self.cnpj_input = QLineEdit()
        self.cnpj_input.setInputMask('00.000.000/0000-00')
        self.cnpj_input.setPlaceholderText('Digite o CNPJ do fornecedor')
        form_layout.addRow(QLabel('CNPJ:'), self.cnpj_input)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText('Digite o email do fornecedor')
        form_layout.addRow(QLabel('Email:'), self.email_input)

        self.telefone_input = QLineEdit()
        self.telefone_input.setInputMask('(00) 00000-0000')
        self.telefone_input.setPlaceholderText('Digite o telefone do fornecedor')
        form_layout.addRow(QLabel('Telefone:'), self.telefone_input)

        main_layout.addWidget(form_frame)

        # Botões
        button_layout = QHBoxLayout()
        self.save_button = QPushButton('Salvar')
        self.save_button.clicked.connect(self.salvar_fornecedor)
        button_layout.addWidget(self.save_button)

        self.close_button = QPushButton('Fechar')
        self.close_button.clicked.connect(self.close)
        button_layout.addWidget(self.close_button)

        main_layout.addLayout(button_layout)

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
        form_frame = self.findChild(QtWidgets.QFrame, "formFrame")
        if form_frame:
            shadow = QtWidgets.QGraphicsDropShadowEffect()
            shadow.setBlurRadius(15)
            shadow.setColor(QtGui.QColor(0, 0, 0, 40))
            shadow.setOffset(0, 5)
            form_frame.setGraphicsEffect(shadow)

    def salvar_fornecedor(self):
        nome = self.nome_input.text().strip()
        cnpj = self.cnpj_input.text().strip()
        email = self.email_input.text().strip()
        telefone = self.telefone_input.text().strip()

        if not nome:
            QMessageBox.warning(self, 'Erro', 'O campo Nome é obrigatório.')
            return

        # Se tiver email, validar se está correto
        if email and not self.validar_email(email):
            QMessageBox.warning(self, 'Erro', 'O email fornecido não é válido.')
            return

        cnpj = cnpj.replace('.', '').replace('/', '').replace('-', '')
        if len(cnpj) != 14:
            QMessageBox.warning(self, 'Erro', 'O CNPJ deve conter 14 dígitos numéricos.')
            return

        with session_scope() as session:
            try:
                novo_fornecedor = Fornecedor(
                    nome=nome,
                    cnpj=self.cnpj_input.text(),
                    email=email if email else None,
                    telefone=telefone if telefone else None
                )
                session.add(novo_fornecedor)
                session.commit()
                QMessageBox.information(self, 'Sucesso', 'Fornecedor registrado com sucesso!')
                self.limpar_campos()
            except Exception as e:
                session.rollback()
                QMessageBox.critical(self, 'Erro', f'Erro ao registrar fornecedor: {e}')

    def limpar_campos(self):
        self.nome_input.clear()
        self.cnpj_input.clear()
        self.email_input.clear()
        self.telefone_input.clear()

    def validar_email(self, email):
        email_regex = re.compile(r"[^@]+@[^@]+\.[^@]+")
        return email_regex.match(email) is not None


# Código de execução para testar a tela
if __name__ == "__main__":
    import sys

    app = QtWidgets.QApplication(sys.argv)
    window = TelaRegistroFornecedor()
    window.show()
    sys.exit(app.exec_())