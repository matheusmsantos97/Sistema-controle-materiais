from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QTableWidget, QTableWidgetItem, QHeaderView
from banco_de_dados import Fornecedor
from database_config import session_scope
from telas.tela_base import TelaBaseComESC


class TelaFornecedores(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Lista de Fornecedores')
        self.setGeometry(100, 100, 800, 600)
        self.init_ui()
        self.showMaximized()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QLabel("Lista de Fornecedores")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #0D47A1; background-color: transparent;")
        main_layout.addWidget(title_label)

        # Barra de pesquisa
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Pesquisar fornecedor...")
        self.search_button = QPushButton("Buscar")
        self.search_button.clicked.connect(self.pesquisar_fornecedor)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.search_button)
        main_layout.addLayout(search_layout)

        # Tabela de fornecedores
        self.tabela_fornecedores = QTableWidget()
        self.tabela_fornecedores.setColumnCount(4)  # Aumentando o número de colunas para incluir o telefone
        self.tabela_fornecedores.setHorizontalHeaderLabels(['Nome do Fornecedor', 'CNPJ', 'Email', 'Telefone'])
        self.tabela_fornecedores.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.tabela_fornecedores.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main_layout.addWidget(self.tabela_fornecedores)

        # Botões
        button_layout = QHBoxLayout()
        self.atualizar_button = QPushButton('Atualizar')
        self.atualizar_button.clicked.connect(self.carregar_dados)
        button_layout.addWidget(self.atualizar_button)

        self.fechar_button = QPushButton('Fechar')
        self.fechar_button.clicked.connect(self.close)
        button_layout.addWidget(self.fechar_button)

        main_layout.addLayout(button_layout)

        self.aplicar_estilo()
        self.carregar_dados()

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
            QTableWidget {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
            }
            QHeaderView::section {
                background-color: #90a4ae;
                color: white;
                padding: 8px;
                font-size: 13px;
                font-weight: bold;
                border: none;
            }
        """)

    def carregar_dados(self):
        try:
            self.tabela_fornecedores.setRowCount(0)
            with session_scope() as session:
                fornecedores = session.query(Fornecedor).all()

                for fornecedor in fornecedores:
                    row_position = self.tabela_fornecedores.rowCount()
                    self.tabela_fornecedores.insertRow(row_position)
                    # Acesse os atributos dentro do contexto da sessão
                    self.tabela_fornecedores.setItem(row_position, 0, QTableWidgetItem(str(fornecedor.nome)))
                    self.tabela_fornecedores.setItem(row_position, 1, QTableWidgetItem(str(fornecedor.cnpj)))
                    self.tabela_fornecedores.setItem(row_position, 2, QTableWidgetItem(str(fornecedor.email)))
                    self.tabela_fornecedores.setItem(row_position, 3, QTableWidgetItem(str(fornecedor.telefone)))
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao carregar dados: {e}')

    def pesquisar_fornecedor(self):
        termo_pesquisa = self.search_input.text().strip().lower()
        for row in range(self.tabela_fornecedores.rowCount()):
            fornecedor_nome = self.tabela_fornecedores.item(row, 0).text().lower()
            fornecedor_cnpj = self.tabela_fornecedores.item(row, 1).text().lower()
            fornecedor_telefone = self.tabela_fornecedores.item(row, 3).text().lower()
            if termo_pesquisa in fornecedor_nome or termo_pesquisa in fornecedor_cnpj or termo_pesquisa in fornecedor_telefone:
                self.tabela_fornecedores.setRowHidden(row, False)
            else:
                self.tabela_fornecedores.setRowHidden(row, True)


if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    window = TelaFornecedores()
    window.show()
    sys.exit(app.exec_())