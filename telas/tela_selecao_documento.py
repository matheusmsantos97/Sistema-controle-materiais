from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QComboBox, QMessageBox, \
    QFrame, QFormLayout, QRadioButton
from PyQt5.QtCore import Qt, pyqtSignal

from banco_de_dados import Fornecedor
from database_config import session_scope


class TelaSelecaoDocumento(QDialog):
    documento_selecionado = pyqtSignal(str, str)  # Sinal para enviar tipo e número do documento

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Seleção de Documento')
        self.setModal(True)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)

        # Label de instrução
        label = QLabel("Selecione o tipo de entrada:")
        label.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(label)

        # Frame para as opções
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        frame_layout = QVBoxLayout(frame)

        # Opção Fornecedor
        self.fornecedor_radio = QRadioButton("Fornecedor")
        frame_layout.addWidget(self.fornecedor_radio)

        # Campos do Fornecedor (inicialmente ocultos)
        self.fornecedor_frame = QFrame()
        fornecedor_layout = QFormLayout(self.fornecedor_frame)

        self.fornecedor_combo = QComboBox()
        self.fornecedor_combo.setPlaceholderText("Selecione o fornecedor")
        self.nf_input = QLineEdit()
        self.nf_input.setPlaceholderText("Digite o número da NF")

        fornecedor_layout.addRow("Fornecedor:", self.fornecedor_combo)
        fornecedor_layout.addRow("Nota Fiscal:", self.nf_input)
        self.fornecedor_frame.hide()
        frame_layout.addWidget(self.fornecedor_frame)

        # Opção Laboratório
        self.laboratorio_radio = QRadioButton("Laboratório")
        frame_layout.addWidget(self.laboratorio_radio)

        # Campo OS do Laboratório (inicialmente oculto)
        self.laboratorio_frame = QFrame()
        laboratorio_layout = QFormLayout(self.laboratorio_frame)

        self.os_input = QLineEdit()
        self.os_input.setPlaceholderText("Digite o número da OS")

        laboratorio_layout.addRow("Ordem de Serviço:", self.os_input)
        self.laboratorio_frame.hide()
        frame_layout.addWidget(self.laboratorio_frame)

        # Opção Solicitação de Material
        self.sm_radio = QRadioButton("Solicitação de Material")
        frame_layout.addWidget(self.sm_radio)

        # Campo SM (inicialmente oculto)
        self.sm_frame = QFrame()
        sm_layout = QFormLayout(self.sm_frame)

        self.sm_input = QLineEdit()
        self.sm_input.setPlaceholderText("Digite o número da SM")

        sm_layout.addRow("Número SM:", self.sm_input)
        self.sm_frame.hide()
        frame_layout.addWidget(self.sm_frame)

        layout.addWidget(frame)

        # Botões
        btn_layout = QHBoxLayout()

        self.confirmar_btn = QPushButton("Confirmar")
        self.confirmar_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.confirmar_btn.clicked.connect(self.confirmar_selecao)

        cancelar_btn = QPushButton("Cancelar")
        cancelar_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        cancelar_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.confirmar_btn)
        btn_layout.addWidget(cancelar_btn)
        layout.addLayout(btn_layout)

        # Conectar eventos dos radio buttons
        self.fornecedor_radio.toggled.connect(lambda: self.toggle_frame(self.fornecedor_frame))
        self.laboratorio_radio.toggled.connect(lambda: self.toggle_frame(self.laboratorio_frame))
        self.sm_radio.toggled.connect(lambda: self.toggle_frame(self.sm_frame))

        # Carregar fornecedores
        self.carregar_fornecedores()

    def carregar_fornecedores(self):
        try:
            with session_scope() as session:
                fornecedores = session.query(Fornecedor).order_by(Fornecedor.nome).all()
                for fornecedor in fornecedores:
                    self.fornecedor_combo.addItem(fornecedor.nome, fornecedor.id)
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar fornecedores: {str(e)}")

    def toggle_frame(self, frame):
        for f in [self.fornecedor_frame, self.laboratorio_frame, self.sm_frame]:
            f.hide()
        if self.sender().isChecked():
            frame.show()

    def confirmar_selecao(self):
        if self.fornecedor_radio.isChecked():
            if not self.fornecedor_combo.currentText() or not self.nf_input.text():
                QMessageBox.warning(self, "Aviso", "Preencha o fornecedor e o número da NF!")
                return
            tipo = "Fornecedor"
            numero = f"{self.fornecedor_combo.currentText()} - NF:{self.nf_input.text()}"

        elif self.laboratorio_radio.isChecked():
            if not self.os_input.text():
                QMessageBox.warning(self, "Aviso", "Preencha o número da OS!")
                return
            tipo = "Laboratório"
            numero = self.os_input.text()

        elif self.sm_radio.isChecked():
            if not self.sm_input.text():
                QMessageBox.warning(self, "Aviso", "Preencha o número da SM!")
                return
            tipo = "SM"
            numero = self.sm_input.text()

        else:
            QMessageBox.warning(self, "Aviso", "Selecione um tipo de entrada!")
            return

        self.documento_selecionado.emit(tipo, numero)
        self.accept()