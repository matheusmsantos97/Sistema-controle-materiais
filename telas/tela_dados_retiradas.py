import logging
import traceback

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (QWidget, QFormLayout, QLineEdit, QComboBox, QPushButton, QMessageBox,
                             QVBoxLayout, QCheckBox, QHBoxLayout, QLabel, QDialog, QDialogButtonBox,
                             QGraphicsDropShadowEffect, QFrame)
from banco_de_dados import Requisicao, Tecnico, Usuario, Material
from database_config import session_scope
from telas.tela_base import TelaBaseComESC
from telas.tela_retirar_material import FormularioRequisicao

from sessao_usuario import SessaoUsuario
import bcrypt


class DadosIniciaisForm(QDialog):
    def __init__(self, main_app=None):
        super().__init__()
        self.main_app = main_app
        self.requisicao_form = None
        self.initUI()
        self.showMaximized()

    def initUI(self):
        self.setWindowTitle('Dados Iniciais da Requisição')
        self.resize(800, 600)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QLabel("Dados Iniciais da Requisição")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            color: #0D47A1;
            background-color: transparent;
            padding: 10px;
        """)
        main_layout.addWidget(title_label)

        # Frame principal
        main_frame = QFrame()
        main_frame.setObjectName("mainFrame")
        frame_layout = QVBoxLayout(main_frame)

        # Checkbox para retirada sem OS
        self.sem_os_checkbox = QCheckBox("Retirada sem Ordem de Serviço")
        self.sem_os_checkbox.stateChanged.connect(self.toggle_sem_os)
        frame_layout.addWidget(self.sem_os_checkbox)

        # Campo para justificativa (inicialmente oculto)
        self.justificativa_layout = QHBoxLayout()
        self.justificativa_label = QLabel("Justificativa:")
        self.justificativa_input = QLineEdit()
        self.justificativa_layout.addWidget(self.justificativa_label)
        self.justificativa_layout.addWidget(self.justificativa_input)
        self.justificativa_widget = QWidget()
        self.justificativa_widget.setLayout(self.justificativa_layout)
        self.justificativa_widget.setVisible(False)
        frame_layout.addWidget(self.justificativa_widget)

        # Campos de entrada
        self.form_layout = QFormLayout()
        self.ordem_servico = QLineEdit()
        self.matricula_tecnico = QLineEdit()
        self.nome_tecnico = QLineEdit()
        self.nome_tecnico.setReadOnly(True)
        self.nome_usuario = QLineEdit()
        self.local = QLineEdit()

        self.form_layout.addRow("Ordem de Serviço:", self.ordem_servico)
        self.form_layout.addRow("Matrícula do Técnico:", self.matricula_tecnico)
        self.form_layout.addRow("Nome do Técnico:", self.nome_tecnico)
        self.form_layout.addRow("Nome do Usuário:", self.nome_usuario)
        self.form_layout.addRow("Local:", self.local)

        frame_layout.addLayout(self.form_layout)

        main_layout.addWidget(main_frame)

        # Botão para prosseguir
        self.btn_prosseguir = QPushButton("Prosseguir")
        self.btn_prosseguir.clicked.connect(self.prosseguir)
        main_layout.addWidget(self.btn_prosseguir, alignment=Qt.AlignCenter)

        self.setLayout(main_layout)

        # Aplicar estilo CSS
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
            QLineEdit, QComboBox {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                padding: 8px;
                font-size: 13px;
                color: #37474f;
            }
            QLineEdit:focus, QComboBox:focus {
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
            QCheckBox {
                font-size: 14px;
                color: #37474f;
            }
            QFrame#mainFrame {
                background: rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                padding: 20px;
            }
        """)
        self.setStyleSheet(self.styleSheet() + """
                  QLineEdit:read-only {
                      background-color: #f0f0f0;
                      color: #606060;
                      border: 1px solid #d0d0d0;
                  }
              """)


        # Adicionar sombra ao frame principal
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 5)
        main_frame.setGraphicsEffect(shadow)

        # Conectar o sinal de alteração da matrícula do técnico
        self.matricula_tecnico.textChanged.connect(self.atualizar_nome_tecnico)

        # Preencher o nome do usuário logado
        self.preencher_nome_usuario()

    def toggle_sem_os(self, state):
        self.justificativa_widget.setVisible(state == 2)  # 2 é o estado checked
        self.ordem_servico.setEnabled(not state)  # Desabilita o campo de OS quando sem OS está marcado

    def atualizar_nome_tecnico(self, matricula):
        try:
            with session_scope() as session:
                tecnico = session.query(Tecnico).filter_by(matricula=matricula).first()
                if tecnico:
                    self.nome_tecnico.setText(tecnico.nome)
                else:
                    self.nome_tecnico.setText("Técnico não encontrado")
        except Exception as e:
            print(f"Erro ao atualizar nome do técnico: {e}")
            self.nome_tecnico.setText("Erro ao buscar técnico")

    def carregar_tecnicos(self):
        self.nome_tecnico.clear()
        with session_scope() as session:
            tecnicos = session.query(Tecnico).all()
        for tecnico in tecnicos:
            self.nome_tecnico.addItem(tecnico.nome, tecnico.matricula)

    def atualizar_matricula_tecnico(self):
        matricula_tecnico = self.nome_tecnico.currentData()
        if matricula_tecnico:
            self.matricula_tecnico.setText(matricula_tecnico)
        else:
            self.matricula_tecnico.clear()

    def preencher_nome_usuario(self):
        nome_usuario_logado = SessaoUsuario.get_usuario()
        if nome_usuario_logado:
            self.nome_usuario.setText(nome_usuario_logado)
    def solicitar_aprovacao_admin(self, justificativa):
        dialog = QDialog(self)
        dialog.setWindowTitle("Aprovação do Administrador")
        layout = QVBoxLayout()

        info_label = QLabel(f"Justificativa para retirada sem OS:\n{justificativa}")
        layout.addWidget(info_label)

        senha_label = QLabel("Senha do Administrador:")
        senha_input = QLineEdit()
        senha_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(senha_label)
        layout.addWidget(senha_input)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)

        dialog.setLayout(layout)

        if dialog.exec_() == QDialog.Accepted:
            senha = senha_input.text().strip()
            return self.verificar_senha_admin(senha)
        return False

    def verificar_senha_admin(self, senha):
        with session_scope() as session:
            admin = session.query(Usuario).filter_by(username='admin').first()
        if admin and bcrypt.checkpw(senha.encode('utf-8'), admin.senha.encode('utf-8')):
            return True
        else:
            QMessageBox.warning(self, "Erro", "Senha do administrador inválida.")
            return False

    def prosseguir(self):
        try:
            ordem_servico = self.ordem_servico.text().strip()
            matricula_tecnico = self.matricula_tecnico.text().strip()
            nome_tecnico = self.nome_tecnico.text().strip()
            nome_usuario = self.nome_usuario.text().strip()
            local = self.local.text().strip()

            if self.sem_os_checkbox.isChecked():
                justificativa = self.justificativa_input.text().strip()
                if not justificativa or not self.solicitar_aprovacao_admin(justificativa):
                    return
                ordem_servico = "SEM_OS"
            elif not ordem_servico:
                QMessageBox.warning(self, "Erro", "O campo Ordem de Serviço deve ser preenchido.")
                return

            if not matricula_tecnico or not nome_tecnico or not nome_usuario or not local:
                QMessageBox.warning(self, "Erro", "Todos os campos devem ser preenchidos.")
                return

            if not self.sem_os_checkbox.isChecked():
                with session_scope() as session:
                    requisicao_existente = session.query(Requisicao).filter_by(ordem_servico=ordem_servico).first()
                if requisicao_existente:
                    QMessageBox.warning(self, "Erro", "Esta Ordem de Serviço já foi utilizada.")
                    return

            with session_scope() as session:
                tecnico = session.query(Tecnico).filter_by(matricula=matricula_tecnico).first()
                if not tecnico:
                    QMessageBox.warning(self, "Erro", "Matrícula do técnico não encontrada no banco de dados.")
                    return

                usuario = session.query(Usuario).filter_by(nome=nome_usuario).first()
                if not usuario:
                    QMessageBox.warning(self, "Erro", "Nome do usuário não encontrado no banco de dados.")
                    return

            nome_logado = SessaoUsuario.get_usuario()
            if nome_usuario != nome_logado:
                QMessageBox.warning(self, "Erro",
                                    f"O nome do usuário fornecido '{nome_usuario}' deve corresponder ao nome logado '{nome_logado}'.")
                return

            # Criar nova instância de FormularioRequisicao
            self.requisicao_form = FormularioRequisicao()  # Usando a nova classe
            self.requisicao_form.ordem_servico.setText(ordem_servico)
            self.requisicao_form.matricula_tecnico.setText(matricula_tecnico)
            self.requisicao_form.nome_tecnico.setText(nome_tecnico)
            self.requisicao_form.nome_usuario.setText(nome_usuario)
            self.requisicao_form.local.setText(local)

            self.requisicao_form.setWindowModality(Qt.NonModal)
            self.requisicao_form.closed.connect(self.on_requisicao_closed)
            self.requisicao_form.show()
            self.hide()

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro inesperado: {str(e)}")

    def on_requisicao_closed(self):
        logging.info("DadosIniciaisForm: Requisição fechada")
        if self.main_app and hasattr(self.main_app, 'telas_abertas'):
            if self.requisicao_form in self.main_app.telas_abertas:
                self.main_app.telas_abertas.remove(self.requisicao_form)
        self.requisicao_form = None
        self.close()

    def fechar(self):
        logging.info("DadosIniciaisForm: Método fechar chamado")
        if self.requisicao_form:
            self.requisicao_form.close()
        if self.main_app and hasattr(self.main_app, 'telas_abertas'):
            if self in self.main_app.telas_abertas:
                self.main_app.telas_abertas.remove(self)
        self.close()

    def closeEvent(self, event):
        self.fechar()
        event.accept()