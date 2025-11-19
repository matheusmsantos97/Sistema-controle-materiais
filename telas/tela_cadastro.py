import logging

from PyQt5 import QtWidgets, QtGui, QtCore
import bcrypt
from banco_de_dados import Usuario
from database_config import session_scope
from sessao_usuario import SessaoUsuario
from telas.tela_base import TelaBaseComESC


class TelaCadastro(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Cadastro de Usuário')
        self.setGeometry(100, 100, 600, 400)
        self.init_ui()

    def init_ui(self):
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QtWidgets.QLabel("Cadastro de Usuário")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #0D47A1; background-color: transparent;")
        title_label.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        main_layout.addWidget(title_label)

        # Frame para o formulário
        form_frame = QtWidgets.QFrame()
        form_frame.setObjectName("formFrame")
        form_layout = QtWidgets.QFormLayout(form_frame)
        form_layout.setLabelAlignment(QtCore.Qt.AlignRight)
        form_layout.setFormAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignTop)
        form_layout.setHorizontalSpacing(20)
        form_layout.setVerticalSpacing(15)

        # Grupo de botões para tipo de usuário
        self.tipo_usuario_group = QtWidgets.QButtonGroup(self)
        self.radio_admin = QtWidgets.QRadioButton('Administrador')
        self.radio_supervisor = QtWidgets.QRadioButton('Supervisor')
        self.radio_tecnico = QtWidgets.QRadioButton('Técnico')
        self.tipo_usuario_group.addButton(self.radio_admin)
        self.tipo_usuario_group.addButton(self.radio_supervisor)
        self.tipo_usuario_group.addButton(self.radio_tecnico)

        tipo_usuario_layout = QtWidgets.QHBoxLayout()
        tipo_usuario_layout.addWidget(self.radio_admin)
        tipo_usuario_layout.addWidget(self.radio_supervisor)
        tipo_usuario_layout.addWidget(self.radio_tecnico)
        form_layout.addRow(QtWidgets.QLabel('Tipo de Usuário:'), tipo_usuario_layout)

        self.entry_nome = QtWidgets.QLineEdit()
        self.entry_nome.setPlaceholderText("Digite o nome completo")
        form_layout.addRow(QtWidgets.QLabel('Nome:'), self.entry_nome)

        self.entry_username = QtWidgets.QLineEdit()
        self.entry_username.setPlaceholderText("Digite o nome de usuário")
        form_layout.addRow(QtWidgets.QLabel('Username:'), self.entry_username)

        self.entry_senha = QtWidgets.QLineEdit()
        self.entry_senha.setEchoMode(QtWidgets.QLineEdit.Password)
        self.entry_senha.setPlaceholderText("Digite a senha")
        form_layout.addRow(QtWidgets.QLabel('Senha:'), self.entry_senha)

        self.entry_confirma_senha = QtWidgets.QLineEdit()
        self.entry_confirma_senha.setEchoMode(QtWidgets.QLineEdit.Password)
        self.entry_confirma_senha.setPlaceholderText("Confirme a senha")
        form_layout.addRow(QtWidgets.QLabel('Confirme a Senha:'), self.entry_confirma_senha)

        main_layout.addWidget(form_frame)

        # Botão de cadastrar
        self.botao_cadastrar = QtWidgets.QPushButton('Cadastrar')
        self.botao_cadastrar.setFixedSize(200, 40)
        self.botao_cadastrar.clicked.connect(self.cadastrar_usuario)
        button_layout = QtWidgets.QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(self.botao_cadastrar)
        button_layout.addStretch()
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
            QRadioButton {
                background-color: transparent;
                color: #37474f;
                padding: 5px;
                border-radius: 4px;
            }
            QRadioButton::indicator {
                width: 18px;
                height: 18px;
                border-radius: 9px;
            }
            QRadioButton::indicator:unchecked {
                background-color: #e0e0e0;
                border: 2px solid #78909c;
            }
            QRadioButton::indicator:checked {
                background-color: #90caf9;
                border: 2px solid #1e88e5;
            }
            QRadioButton:hover {
                background-color: rgba(144, 202, 249, 0.2);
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

    def cadastrar_usuario(self):
        nome = self.entry_nome.text()
        username = self.entry_username.text()
        senha = self.entry_senha.text()
        confirma_senha = self.entry_confirma_senha.text()

        is_admin = self.radio_admin.isChecked()
        is_supervisor = self.radio_supervisor.isChecked()
        is_tecnico = self.radio_tecnico.isChecked()

        if nome and username and senha:
            if senha == confirma_senha:
                if not (is_admin or is_supervisor or is_tecnico):
                    QtWidgets.QMessageBox.warning(self, 'Erro', 'Selecione um tipo de usuário.')
                    return
                try:
                    with session_scope() as session:
                        usuario_existente = session.query(Usuario).filter_by(username=username).first()
                        if usuario_existente:
                            QtWidgets.QMessageBox.warning(self, 'Erro', 'Username já existe.')
                            return

                        hash_senha = bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()

                        novo_usuario = Usuario(
                            nome=nome,
                            username=username,
                            senha=hash_senha,
                            is_admin=is_admin,
                            is_supervisor=is_supervisor,
                            is_tecnico=is_tecnico
                        )
                        session.add(novo_usuario)
                        session.commit()
                        QtWidgets.QMessageBox.information(self, 'Sucesso', 'Usuário cadastrado com sucesso!')
                        self.limpar_campos()
                except Exception as e:
                    logging.error(f"Erro ao cadastrar usuário: {str(e)}")
                    QtWidgets.QMessageBox.critical(self, 'Erro',
                                                   f'Erro ao cadastrar usuário. Por favor, tente novamente.')
            else:
                QtWidgets.QMessageBox.warning(self, 'Erro', 'As senhas não coincidem.')
        else:
            QtWidgets.QMessageBox.warning(self, 'Erro', 'Todos os campos devem ser preenchidos.')

    def limpar_campos(self):
        self.entry_nome.clear()
        self.entry_username.clear()
        self.entry_senha.clear()
        self.entry_confirma_senha.clear()
        self.radio_admin.setChecked(False)
        self.radio_supervisor.setChecked(False)
        self.radio_tecnico.setChecked(False)