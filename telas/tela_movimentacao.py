from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QPushButton, QMessageBox, QLabel,
                             QFileDialog, QLineEdit, QTextEdit, QDateEdit, QTabWidget)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import QHeaderView
from banco_de_dados import Requisicao, Devolucao, EntradaProduto, session
from sessao_usuario import SessaoUsuario
from datetime import datetime

from telas.tela_base import TelaBaseComESC


class TelaMovimentacoes(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Movimentações')
        self.resize(800, 600)

        self.layout = QVBoxLayout()

        # Criação do QTabWidget para abas
        self.tab_widget = QTabWidget()
        self.layout.addWidget(self.tab_widget)

        # Aba 1: Pesquisa de Movimentações
        self.aba_pesquisa = QWidget()
        self.tab_widget.addTab(self.aba_pesquisa, "Pesquisar Movimentações")

        self.layout_pesquisa = QVBoxLayout()
        self.aba_pesquisa.setLayout(self.layout_pesquisa)

        self.nome_usuario_label = QLabel()
        self.nome_usuario_label.setAlignment(Qt.AlignCenter)
        self.nome_usuario_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 10px;")
        self.layout_pesquisa.addWidget(self.nome_usuario_label)

        self.barra_pesquisa = QLineEdit()
        self.barra_pesquisa.setPlaceholderText("Pesquisar por nome do produto...")
        self.barra_pesquisa.textChanged.connect(self.filtrar_tabela)
        self.layout_pesquisa.addWidget(self.barra_pesquisa)

        self.tabela_movimentacoes = QTableWidget()
        self.tabela_movimentacoes.setColumnCount(7)
        self.tabela_movimentacoes.setHorizontalHeaderLabels(
            ["OS", "Tipo", "Produto", "Quantidade", "Data", "Usuário", "Local"])
        self.tabela_movimentacoes.horizontalHeader().setStretchLastSection(True)
        self.layout_pesquisa.addWidget(self.tabela_movimentacoes)

        self.btn_carregar = QPushButton("Carregar Movimentações")
        self.btn_carregar.setStyleSheet("background-color: #3498db; color: white; font-size: 16px; padding: 10px;")
        self.btn_carregar.clicked.connect(self.carregar_movimentacoes)
        self.layout_pesquisa.addWidget(self.btn_carregar)

        self.btn_backup = QPushButton("Fazer Backup")
        self.btn_backup.setStyleSheet("background-color: #2ecc71; color: white; font-size: 16px; padding: 10px;")
        self.btn_backup.clicked.connect(self.fazer_backup)
        self.layout_pesquisa.addWidget(self.btn_backup)

        # Aba 2: Gerar Relatório
        self.aba_relatorio = QWidget()
        self.tab_widget.addTab(self.aba_relatorio, "Gerar Relatório")

        self.layout_relatorio = QVBoxLayout()
        self.aba_relatorio.setLayout(self.layout_relatorio)

        self.data_inicio = QDateEdit(calendarPopup=True)
        self.data_inicio.setDate(datetime.now())
        self.layout_relatorio.addWidget(QLabel("Data Início:"))
        self.layout_relatorio.addWidget(self.data_inicio)

        self.data_fim = QDateEdit(calendarPopup=True)
        self.data_fim.setDate(datetime.now())
        self.layout_relatorio.addWidget(QLabel("Data Fim:"))
        self.layout_relatorio.addWidget(self.data_fim)

        self.btn_gerar_relatorio = QPushButton("Gerar Relatório")
        self.btn_gerar_relatorio.setStyleSheet(
            "background-color: #3498db; color: white; font-size: 16px; padding: 10px;")
        self.btn_gerar_relatorio.clicked.connect(self.gerar_relatorio)
        self.layout_relatorio.addWidget(self.btn_gerar_relatorio)

        self.relatorio_texto = QTextEdit()
        self.relatorio_texto.setReadOnly(True)
        self.layout_relatorio.addWidget(self.relatorio_texto)

        self.setLayout(self.layout)
        self.preencher_nome_usuario()

    def preencher_nome_usuario(self):
        nome_usuario_logado = SessaoUsuario.get_nome_completo()
        if nome_usuario_logado:
            self.nome_usuario_label.setText(f"Usuário Logado: {nome_usuario_logado}")

    def carregar_movimentacoes(self):
        try:
            self.tabela_movimentacoes.setRowCount(0)
            requisicoes = session.query(Requisicao).all()
            entradas = session.query(EntradaProduto).all()
            retornos = session.query(Devolucao).all()

            for requisicao in requisicoes:
                self.add_table_row(
                    requisicao.ordem_servico,
                    "Requisição",
                    requisicao.produto_nome,
                    requisicao.quantidade,
                    requisicao.data_requisicao,
                    requisicao.nome_usuario,
                    requisicao.local_retirada
                )

            for entrada in entradas:
                self.add_table_row(
                    entrada.nota_fiscal,
                    "Entrada",
                    entrada.produto.nome,
                    entrada.quantidade,
                    entrada.data_entrada,
                    SessaoUsuario.get_nome_completo()
                )

            for retorno in retornos:
                self.add_table_row(
                    retorno.ordem_servico,
                    "Retorno",
                    retorno.produto_nome,
                    retorno.quantidade,
                    retorno.data_devolucao,
                    SessaoUsuario.get_nome_completo()
                )

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao carregar as movimentações: {e}")

    def add_table_row(self, ordem_servico, tipo, produto, quantidade, data, usuario, local_retirada=None):
        row_position = self.tabela_movimentacoes.rowCount()
        self.tabela_movimentacoes.insertRow(row_position)

        items = [
            QTableWidgetItem(ordem_servico),
            QTableWidgetItem(tipo),
            QTableWidgetItem(produto if produto else "Desconhecido"),
            QTableWidgetItem(str(quantidade)),
            QTableWidgetItem(data.strftime('%d/%m/%Y %H:%M:%S')),
            QTableWidgetItem(usuario)
        ]
        if local_retirada:
            items.append(QTableWidgetItem(local_retirada))
        else:
            items.append(QTableWidgetItem(""))

        for col, item in enumerate(items):
            self.tabela_movimentacoes.setItem(row_position, col, item)

    def filtrar_tabela(self):
        filtro = self.barra_pesquisa.text().lower()
        for row in range(self.tabela_movimentacoes.rowCount()):
            item_produto = self.tabela_movimentacoes.item(row, 2)  # Coluna do produto
            if filtro in (item_produto.text().lower() if item_produto else ""):
                self.tabela_movimentacoes.setRowHidden(row, False)
            else:
                self.tabela_movimentacoes.setRowHidden(row, True)

    def gerar_relatorio(self):
        try:
            data_inicio = self.data_inicio.date().toPyDate()
            data_fim = self.data_fim.date().toPyDate()

            retiradas = {}
            total_retiradas = 0

            # Coletar e agrupar retiradas por produto
            for row in range(self.tabela_movimentacoes.rowCount()):
                if not self.tabela_movimentacoes.isRowHidden(row):
                    item_tipo = self.tabela_movimentacoes.item(row, 1)
                    if item_tipo.text() == "Requisição":
                        item_produto = self.tabela_movimentacoes.item(row, 2)
                        item_quantidade = self.tabela_movimentacoes.item(row, 3)
                        item_data = self.tabela_movimentacoes.item(row, 4)
                        data_movimentacao = datetime.strptime(item_data.text(), '%d/%m/%Y %H:%M:%S').date()

                        if data_inicio <= data_movimentacao <= data_fim:
                            produto = item_produto.text()
                            quantidade = float(item_quantidade.text())

                            if produto not in retiradas:
                                retiradas[produto] = {'total': 0, 'count': 0}

                            retiradas[produto]['total'] += quantidade
                            retiradas[produto]['count'] += 1
                            total_retiradas += quantidade

            # Criar tabela de relatório
            self.tabela_relatorio = QTableWidget()
            self.tabela_relatorio.setColumnCount(4)
            self.tabela_relatorio.setHorizontalHeaderLabels(
                ["Produto", "Quantidade Retirada", "Média por Retirada", "Número de Retiradas"])
            self.tabela_relatorio.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

            # Estilo para o cabeçalho
            header_font = QFont()
            header_font.setBold(True)
            header = self.tabela_relatorio.horizontalHeader()
            header.setFont(header_font)
            header.setStyleSheet("QHeaderView::section { background-color: #4CAF50; color: white; }")

            # Preencher a tabela com os dados
            for produto, dados in retiradas.items():
                row_position = self.tabela_relatorio.rowCount()
                self.tabela_relatorio.insertRow(row_position)
                media = dados['total'] / dados['count'] if dados['count'] > 0 else 0

                self.tabela_relatorio.setItem(row_position, 0, QTableWidgetItem(produto))
                self.tabela_relatorio.setItem(row_position, 1, QTableWidgetItem(f"{dados['total']:.2f}"))
                self.tabela_relatorio.setItem(row_position, 2, QTableWidgetItem(f"{media:.2f}"))
                self.tabela_relatorio.setItem(row_position, 3, QTableWidgetItem(str(dados['count'])))

            # Adicionar linha de total
            total_row = self.tabela_relatorio.rowCount()
            self.tabela_relatorio.insertRow(total_row)
            self.tabela_relatorio.setItem(total_row, 0, QTableWidgetItem("TOTAL"))
            self.tabela_relatorio.setItem(total_row, 1, QTableWidgetItem(f"{total_retiradas:.2f}"))
            self.tabela_relatorio.setItem(total_row, 2, QTableWidgetItem("-"))
            self.tabela_relatorio.setItem(total_row, 3, QTableWidgetItem("-"))

            # Estilo para a linha de total
            for col in range(4):
                item = self.tabela_relatorio.item(total_row, col)
                item.setBackground(QColor("#4CAF50"))
                item.setForeground(QColor("#ffffff"))
                font = item.font()
                font.setBold(True)
                item.setFont(font)

            # Substituir o QTextEdit pelo QTableWidget no layout
            self.layout_relatorio.replaceWidget(self.relatorio_texto, self.tabela_relatorio)
            self.relatorio_texto.hide()
            self.tabela_relatorio.show()

            if len(retiradas) > 0:
                QMessageBox.information(self, "Relatório Gerado", "Relatório de retiradas gerado com sucesso!")
            else:
                QMessageBox.warning(self, "Aviso", "Nenhuma retirada encontrada para o período selecionado.")

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao gerar o relatório: {e}")
            print(f"Erro detalhado: {e}")  # Para debug

    def fazer_backup(self):
        try:
            options = QFileDialog.Options()
            file_name, _ = QFileDialog.getSaveFileName(self, "Salvar Backup", "", "CSV Files (*.csv)", options=options)
            if file_name:
                with open(file_name, 'w') as file:
                    for row in range(self.tabela_movimentacoes.rowCount()):
                        line = [self.tabela_movimentacoes.item(row, col).text() for col in
                                range(self.tabela_movimentacoes.columnCount())]
                        file.write(','.join(line) + '\n')
                QMessageBox.information(self, "Backup", "Backup realizado com sucesso!")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao fazer o backup: {e}")