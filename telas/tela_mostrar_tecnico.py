from PyQt5 import QtWidgets, QtGui, QtCore
from banco_de_dados import Tecnico
from database_config import session_scope
from telas.tela_base import TelaBaseComESC

class TelaMostrarTecnicos(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Técnicos Cadastrados')
        self.setGeometry(100, 100, 800, 600)
        self.showMaximized()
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
            QTableWidget {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                font-size: 13px;
                color: #37474f;
            }
            QHeaderView::section {
                background-color: #90a4ae;
                color: white;
                padding: 4px;
                font-size: 13px;
                font-weight: bold;
                border: none;
            }
            QTableWidget::item {
                padding: 4px;
            }
        """)
        self.init_ui()

    def init_ui(self):
        layout = QtWidgets.QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        title_label = QtWidgets.QLabel("Técnicos Cadastrados")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        title_label.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            color: #0D47A1;
            background-color: transparent;
            padding: 10px;
        """)
        layout.addWidget(title_label)

        search_layout = QtWidgets.QHBoxLayout()
        self.campo_pesquisa = QtWidgets.QLineEdit()
        self.campo_pesquisa.setPlaceholderText("Pesquisar por Nome ou Matrícula...")
        # Conectar o sinal textChanged ao método de filtro
        self.campo_pesquisa.textChanged.connect(self.filtrar_dados)
        search_layout.addWidget(self.campo_pesquisa)

        # Remover o botão de pesquisa já que agora a pesquisa é dinâmica
        layout.addLayout(search_layout)

        self.tabela_tecnicos = QtWidgets.QTableWidget()
        self.tabela_tecnicos.setColumnCount(3)
        self.tabela_tecnicos.setHorizontalHeaderLabels(['Nome', 'Matrícula', 'Telefone'])
        self.tabela_tecnicos.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.tabela_tecnicos.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.tabela_tecnicos.setColumnWidth(0, 250)  # Nome
        self.tabela_tecnicos.setColumnWidth(1, 150)  # Matrícula
        self.tabela_tecnicos.setColumnWidth(2, 200)  # Telefone

        atualizar_button = QtWidgets.QPushButton('Atualizar Lista')
        atualizar_button.setFixedSize(200, 50)
        atualizar_button.clicked.connect(self.carregar_dados)

        layout.addWidget(atualizar_button)
        layout.addWidget(self.tabela_tecnicos)
        self.setLayout(layout)

        self.carregar_dados()

    def carregar_dados(self):
        try:
            self.tabela_tecnicos.setRowCount(0)
            with session_scope() as session:
                self.tecnicos = session.query(Tecnico).all()

                for tecnico in self.tecnicos:
                    row_position = self.tabela_tecnicos.rowCount()
                    self.tabela_tecnicos.insertRow(row_position)
                    self.tabela_tecnicos.setItem(row_position, 0, QtWidgets.QTableWidgetItem(tecnico.nome))
                    self.tabela_tecnicos.setItem(row_position, 1, QtWidgets.QTableWidgetItem(tecnico.matricula))
                    self.tabela_tecnicos.setItem(row_position, 2, QtWidgets.QTableWidgetItem(tecnico.telefone))

        except Exception as e:
            QtWidgets.QMessageBox.critical(self, 'Erro', f'Erro ao carregar dados: {str(e)}')

    def filtrar_dados(self):
        texto_pesquisa = self.campo_pesquisa.text().lower().strip()
        for row in range(self.tabela_tecnicos.rowCount()):
            nome = self.tabela_tecnicos.item(row, 0).text().lower()
            matricula = self.tabela_tecnicos.item(row, 1).text().lower()
            if texto_pesquisa in nome or texto_pesquisa in matricula:
                self.tabela_tecnicos.setRowHidden(row, False)
            else:
                self.tabela_tecnicos.setRowHidden(row, True)