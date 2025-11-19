from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QTableWidget, QTableWidgetItem, QPushButton,
                             QHeaderView, QFileDialog, QTextEdit, QSplitter, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
from banco_de_dados import Requisicao, Devolucao, EntradaProduto, Usuario
from database_config import session_scope
from telas.tela_base import TelaBaseComESC
import csv


class TelaHistoricoMaterial(TelaBaseComESC):
    def __init__(self, material_id, material_nome):
        super().__init__()
        self.material_id = material_id
        self.material_nome = material_nome
        self.init_ui()
        self.setWindowTitle(f'Histórico - {material_nome}')
        self.showMaximized()
        self.carregar_historico()

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Aplicar estilo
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
                font-size: 12px;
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
            QTextEdit {
                background-color: rgba(255, 255, 255, 0.9);
                border: 1px solid #78909c;
                border-radius: 6px;
                font-size: 12px;
                color: #37474f;
            }
        """)

        # Título
        title_label = QLabel(f"Histórico de Movimentações: {self.material_nome}")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #0D47A1;
            background-color: rgba(255, 255, 255, 0.8);
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
        """)
        main_layout.addWidget(title_label)

        # Splitter para dividir tabela e resumo
        splitter = QSplitter(Qt.Vertical)

        # Tabela de histórico
        self.historico_table = QTableWidget()
        self.historico_table.setColumnCount(9)
        self.historico_table.setHorizontalHeaderLabels([
            'Data/Hora', 'Tipo', 'OS/NF', 'Técnico', 'Quantidade',
            'Local', 'Usuário', 'Patrimônio', 'Observações'
        ])

        # Configurar colunas
        header = self.historico_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # Data
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Tipo
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # OS/NF
        header.setSectionResizeMode(3, QHeaderView.Interactive)  # Técnico
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Quantidade
        header.setSectionResizeMode(5, QHeaderView.Interactive)  # Local
        header.setSectionResizeMode(6, QHeaderView.Interactive)  # Usuário
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)  # Patrimônio
        header.setSectionResizeMode(8, QHeaderView.Interactive)  # Observações

        self.historico_table.setColumnWidth(3, 150)  # Técnico
        self.historico_table.setColumnWidth(5, 150)  # Local
        self.historico_table.setColumnWidth(6, 120)  # Usuário
        self.historico_table.setColumnWidth(8, 200)  # Observações

        self.historico_table.setAlternatingRowColors(True)
        self.historico_table.setSelectionBehavior(QTableWidget.SelectRows)

        splitter.addWidget(self.historico_table)

        # Área de resumo
        self.resumo_text = QTextEdit()
        self.resumo_text.setMaximumHeight(120)
        self.resumo_text.setReadOnly(True)
        splitter.addWidget(self.resumo_text)

        splitter.setSizes([400, 120])
        main_layout.addWidget(splitter)

        # Botões
        button_layout = QHBoxLayout()

        self.export_button = QPushButton('Exportar CSV')
        self.export_button.clicked.connect(self.exportar_historico)

        self.refresh_button = QPushButton('Atualizar')
        self.refresh_button.clicked.connect(self.carregar_historico)

        self.close_button = QPushButton('Fechar')
        self.close_button.clicked.connect(self.close)

        button_layout.addWidget(self.export_button)
        button_layout.addWidget(self.refresh_button)
        button_layout.addStretch()
        button_layout.addWidget(self.close_button)

        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

    def carregar_historico(self):
        """Carrega o histórico de movimentações do material"""
        try:
            with session_scope() as session:
                # Buscar todas as movimentações
                requisicoes = session.query(Requisicao).filter_by(produto_id=self.material_id).all()
                devolucoes = session.query(Devolucao).filter_by(produto_id=self.material_id).all()
                entradas = session.query(EntradaProduto).filter_by(produto_id=self.material_id).all()

                # Combinar todas as movimentações
                movimentacoes = []

                # Adicionar requisições (retiradas)
                for req in requisicoes:
                    usuario = session.query(Usuario).filter_by(username=req.nome_usuario).first()
                    nome_usuario = usuario.nome if usuario else req.nome_usuario

                    movimentacoes.append({
                        'data': req.data_requisicao,
                        'tipo': 'RETIRADA',
                        'os_nf': req.ordem_servico,
                        'tecnico': req.nome_tecnico or 'N/A',
                        'quantidade': f"-{req.quantidade:.2f}",  # Negativo para retirada
                        'local': req.local_retirada or 'N/A',
                        'usuario': nome_usuario,
                        'patrimonio': req.patrimonio or 'N/A',
                        'observacoes': req.observacao or 'N/A'
                    })

                # Adicionar devoluções
                for dev in devolucoes:
                    usuario = session.query(Usuario).filter_by(username=dev.usuario_fechou).first()
                    nome_usuario = usuario.nome if usuario else dev.usuario_fechou

                    movimentacoes.append({
                        'data': dev.data_devolucao,
                        'tipo': 'DEVOLUÇÃO',
                        'os_nf': dev.ordem_servico,
                        'tecnico': 'N/A',
                        'quantidade': f"+{dev.quantidade:.2f}",  # Positivo para devolução
                        'local': 'Almoxarifado',
                        'usuario': nome_usuario,
                        'patrimonio': dev.patrimonio or 'N/A',
                        'observacoes': dev.motivo_retorno or 'N/A'
                    })

                # Adicionar entradas
                for ent in entradas:
                    movimentacoes.append({
                        'data': ent.data_entrada,
                        'tipo': 'ENTRADA',
                        'os_nf': ent.numero_nf or ent.numero_documento,
                        'tecnico': 'N/A',
                        'quantidade': f"+{ent.quantidade:.2f}",  # Positivo para entrada
                        'local': 'Almoxarifado',
                        'usuario': 'Sistema',
                        'patrimonio': 'N/A',
                        'observacoes': ent.observacao or 'N/A'
                    })

                # Ordenar por data (mais recente primeiro)
                movimentacoes.sort(key=lambda x: x['data'], reverse=True)

                # Preencher tabela
                self.preencher_tabela(movimentacoes)

                # Gerar resumo
                self.gerar_resumo(movimentacoes, requisicoes, devolucoes, entradas)

        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao carregar histórico: {str(e)}')

    def preencher_tabela(self, movimentacoes):
        """Preenche a tabela com as movimentações"""
        self.historico_table.setRowCount(len(movimentacoes))

        for row, mov in enumerate(movimentacoes):
            # Data/Hora
            item_data = QTableWidgetItem(mov['data'].strftime('%d/%m/%Y %H:%M:%S'))
            item_data.setTextAlignment(Qt.AlignCenter)
            self.historico_table.setItem(row, 0, item_data)

            # Tipo
            item_tipo = QTableWidgetItem(mov['tipo'])
            item_tipo.setTextAlignment(Qt.AlignCenter)
            if mov['tipo'] == 'RETIRADA':
                item_tipo.setBackground(QColor(255, 235, 235))  # Vermelho claro
            elif mov['tipo'] == 'DEVOLUÇÃO':
                item_tipo.setBackground(QColor(235, 255, 235))  # Verde claro
            else:  # ENTRADA
                item_tipo.setBackground(QColor(235, 235, 255))  # Azul claro
            self.historico_table.setItem(row, 1, item_tipo)

            # OS/NF
            item_os = QTableWidgetItem(mov['os_nf'])
            item_os.setTextAlignment(Qt.AlignCenter)
            self.historico_table.setItem(row, 2, item_os)

            # Técnico
            self.historico_table.setItem(row, 3, QTableWidgetItem(mov['tecnico']))

            # Quantidade
            item_qtd = QTableWidgetItem(mov['quantidade'])
            item_qtd.setTextAlignment(Qt.AlignCenter)
            if mov['quantidade'].startswith('-'):
                item_qtd.setForeground(QColor(200, 0, 0))  # Vermelho para saída
            else:
                item_qtd.setForeground(QColor(0, 150, 0))  # Verde para entrada
            self.historico_table.setItem(row, 4, item_qtd)

            # Local
            self.historico_table.setItem(row, 5, QTableWidgetItem(mov['local']))

            # Usuário
            self.historico_table.setItem(row, 6, QTableWidgetItem(mov['usuario']))

            # Patrimônio
            item_pat = QTableWidgetItem(mov['patrimonio'])
            item_pat.setTextAlignment(Qt.AlignCenter)
            self.historico_table.setItem(row, 7, item_pat)

            # Observações
            self.historico_table.setItem(row, 8, QTableWidgetItem(mov['observacoes']))

    def gerar_resumo(self, movimentacoes, requisicoes, devolucoes, entradas):
        """Gera resumo estatístico"""
        try:
            total_retiradas = len(requisicoes)
            total_devolucoes = len(devolucoes)
            total_entradas = len(entradas)
            total_movimentacoes = len(movimentacoes)

            # Calcular quantidades
            qtd_total_entrada = sum(ent.quantidade for ent in entradas)
            qtd_total_retirada = sum(req.quantidade for req in requisicoes)
            qtd_total_devolvida = sum(dev.quantidade for dev in devolucoes)
            saldo_atual = qtd_total_entrada + qtd_total_devolvida - qtd_total_retirada

            # Datas
            if movimentacoes:
                primeira_mov = min(movimentacoes, key=lambda x: x['data'])['data']
                ultima_mov = max(movimentacoes, key=lambda x: x['data'])['data']
                primeira_data = primeira_mov.strftime('%d/%m/%Y')
                ultima_data = ultima_mov.strftime('%d/%m/%Y')
            else:
                primeira_data = ultima_data = "N/A"

            resumo = f"""📊 RESUMO DO MATERIAL: {self.material_nome}

- Total de Movimentações: {total_movimentacoes}
  - Entradas: {total_entradas} | Retiradas: {total_retiradas} | Devoluções: {total_devolucoes}

- Quantidades:
  - Total Entrada: +{qtd_total_entrada:.2f}
  - Total Retirada: -{qtd_total_retirada:.2f}  
  - Total Devolvida: +{qtd_total_devolvida:.2f}
  - Saldo Atual: {saldo_atual:.2f}

- Período: {primeira_data} até {ultima_data}"""

            self.resumo_text.setPlainText(resumo)

        except Exception as e:
            self.resumo_text.setPlainText(f"Erro ao gerar resumo: {str(e)}")

    def exportar_historico(self):
        """Exporta o histórico para CSV"""
        try:
            filename = f"historico_{self.material_nome.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

            filepath, _ = QFileDialog.getSaveFileName(
                self,
                "Exportar Histórico",
                filename,
                "CSV Files (*.csv);;All Files (*)"
            )

            if filepath:
                with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)

                    # Cabeçalho
                    writer.writerow([
                        'Data/Hora', 'Tipo', 'OS/NF', 'Técnico', 'Quantidade',
                        'Local', 'Usuário', 'Patrimônio', 'Observações'
                    ])

                    # Dados
                    for row in range(self.historico_table.rowCount()):
                        row_data = []
                        for col in range(self.historico_table.columnCount()):
                            item = self.historico_table.item(row, col)
                            row_data.append(item.text() if item else "")
                        writer.writerow(row_data)

                QMessageBox.information(
                    self,
                    'Sucesso',
                    f'Histórico exportado com sucesso!\nSalvo em: {filepath}'
                )

        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao exportar: {str(e)}')