import unicodedata
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QTableWidget, QTableWidgetItem, QMessageBox, QHeaderView, QFrame,
                             QTextEdit, QSplitter, QGroupBox, QGridLayout, QFileDialog, QProgressBar)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal, QAbstractTableModel, QVariant
from PyQt5.QtGui import QFont, QColor
from banco_de_dados import Requisicao, Devolucao, Usuario, Material
from database_config import session_scope
from telas.tela_base import TelaBaseComESC
from sqlalchemy import text, or_, and_
import csv
from pdf_generator import PDFGenerator


def normalizar_texto(texto):
    """Remove acentos e converte para minúsculo"""
    if not texto:
        return ""
    texto_sem_acento = unicodedata.normalize('NFD', texto)
    texto_sem_acento = ''.join(char for char in texto_sem_acento if unicodedata.category(char) != 'Mn')
    return texto_sem_acento.lower()


class MovimentacaoTableModel(QAbstractTableModel):
    """Model otimizado para grandes volumes de dados"""

    def __init__(self, data=None):
        super().__init__()
        self._data = data or []
        self._headers = [
            'Patrimônio/DIS', 'Data/Hora', 'Tipo', 'OS', 'Material', 'Técnico',
            'Local', 'Usuário Sistema', 'Status OS', 'Observações'
        ]

    def rowCount(self, parent=None):
        return len(self._data)

    def columnCount(self, parent=None):
        return len(self._headers)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._data)):
            return QVariant()

        if role == Qt.DisplayRole:
            mov = self._data[index.row()]
            col = index.column()

            if col == 0:
                return mov['patrimonio']
            elif col == 1:
                return mov['data'].strftime('%d/%m/%Y %H:%M:%S')
            elif col == 2:
                return mov['tipo']
            elif col == 3:
                return mov['os']
            elif col == 4:
                return mov['material']
            elif col == 5:
                return mov['tecnico']
            elif col == 6:
                return mov['local']
            elif col == 7:
                return mov['usuario']
            elif col == 8:
                return mov['status_os']
            elif col == 9:
                return mov['observacoes']

        elif role == Qt.BackgroundRole:
            mov = self._data[index.row()]
            col = index.column()
            if col == 2:  # Tipo
                if mov['tipo'] == 'RETIRADA':
                    return QColor(255, 235, 235)  # Vermelho claro
                elif mov['tipo'] == 'DEVOLUÇÃO':
                    return QColor(235, 255, 235)  # Verde claro  
                elif mov['tipo'] == 'ENTRADA':  # NOVA COR PARA ENTRADAS
                    return QColor(235, 245, 255)  # Azul claro
            elif col == 8:  # Status OS
                if mov['status_os'] == 'Fechada' or mov['status_os'] == 'Processada':
                    return QColor(235, 255, 235)  # Verde claro
                else:
                    return QColor(255, 255, 235)  # Amarelo claro

        elif role == Qt.TextAlignmentRole:
            col = index.column()
            if col in [0, 1, 2, 3, 8]:  # Patrimônio, Data, Tipo, OS, Status
                return Qt.AlignCenter

        return QVariant()

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self._headers[section]
        return QVariant()

    def updateData(self, new_data):
        """Atualiza os dados do model de forma eficiente"""
        self.beginResetModel()
        self._data = new_data
        self.endResetModel()


class SearchWorker(QThread):
    """Worker thread para pesquisas otimizadas em background"""

    finished = pyqtSignal(dict)  # Sinal com resultados
    error = pyqtSignal(str)  # Sinal de erro
    progress = pyqtSignal(str)  # Sinal de progresso

    def __init__(self, termo_pesquisa):
        super().__init__()
        self.termo_pesquisa = termo_pesquisa
        self.limit = 1000  # Limite máximo de registros

    # Substitua o método run() completo da classe SearchWorker em tela_pesquisa_patrimonio.py:

    def run(self):
        try:
            self.progress.emit("Iniciando pesquisa...")

            with session_scope() as session:
                resultado = {
                    'movimentacoes': [],
                    'patrimonio_info': {},
                    'estatisticas': {}
                }

                if self.termo_pesquisa:
                    # PESQUISA COM FILTRO
                    self.progress.emit("Buscando requisições...")

                    req_sql = text("""
                        SELECT r.*, u.nome as usuario_nome, m.nome as material_nome
                        FROM requisicoes r
                        LEFT JOIN usuarios u ON r.nome_usuario = u.username
                        LEFT JOIN materiais m ON r.produto_id = m.id
                        WHERE r.patrimonio IS NOT NULL 
                        AND r.patrimonio != '' 
                        AND r.patrimonio != 'N/A'
                        AND (r.patrimonio ILIKE :termo 
                            OR r.ordem_servico ILIKE :termo 
                            OR r.produto_nome ILIKE :termo
                            OR r.nome_tecnico ILIKE :termo
                            OR r.local_retirada ILIKE :termo
                            OR r.observacao ILIKE :termo)
                        ORDER BY r.data_requisicao DESC
                        LIMIT :limit
                    """)

                    req_results = session.execute(req_sql, {
                        'termo': f'%{self.termo_pesquisa}%',
                        'limit': self.limit
                    }).fetchall()

                    self.progress.emit("Buscando devoluções...")

                    dev_sql = text("""
                        SELECT d.*, u.nome as usuario_nome
                        FROM devolucoes d
                        LEFT JOIN usuarios u ON d.usuario_fechou = u.username
                        WHERE d.patrimonio IS NOT NULL 
                        AND d.patrimonio != '' 
                        AND d.patrimonio != 'N/A'
                        AND (d.patrimonio ILIKE :termo 
                            OR d.ordem_servico ILIKE :termo 
                            OR d.produto_nome ILIKE :termo
                            OR d.motivo_retorno ILIKE :termo)
                        ORDER BY d.data_devolucao DESC
                        LIMIT :limit
                    """)

                    dev_results = session.execute(dev_sql, {
                        'termo': f'%{self.termo_pesquisa}%',
                        'limit': self.limit
                    }).fetchall()

                    self.progress.emit("Buscando entradas...")

                    ent_sql = text("""
                        SELECT e.*, m.nome as material_nome
                        FROM entradas_produtos e
                        LEFT JOIN materiais m ON e.produto_id = m.id
                        WHERE e.patrimonio IS NOT NULL 
                        AND e.patrimonio != '' 
                        AND e.patrimonio != 'N/A'
                        AND (e.patrimonio ILIKE :termo 
                            OR e.numero_documento ILIKE :termo 
                            OR e.observacao ILIKE :termo)
                        ORDER BY e.data_entrada DESC
                        LIMIT :limit
                    """)

                    ent_results = session.execute(ent_sql, {
                        'termo': f'%{self.termo_pesquisa}%',
                        'limit': self.limit
                    }).fetchall()

                else:
                    # MOSTRAR TUDO (sem filtro de pesquisa)
                    self.progress.emit("Buscando todas as movimentações...")

                    req_sql = text("""
                        SELECT r.*, u.nome as usuario_nome, m.nome as material_nome
                        FROM requisicoes r
                        LEFT JOIN usuarios u ON r.nome_usuario = u.username
                        LEFT JOIN materiais m ON r.produto_id = m.id
                        WHERE r.patrimonio IS NOT NULL 
                        AND r.patrimonio != '' 
                        AND r.patrimonio != 'N/A'
                        ORDER BY r.data_requisicao DESC
                        LIMIT :limit
                    """)

                    req_results = session.execute(req_sql, {'limit': self.limit}).fetchall()

                    dev_sql = text("""
                        SELECT d.*, u.nome as usuario_nome
                        FROM devolucoes d
                        LEFT JOIN usuarios u ON d.usuario_fechou = u.username
                        WHERE d.patrimonio IS NOT NULL 
                        AND d.patrimonio != '' 
                        AND d.patrimonio != 'N/A'
                        ORDER BY d.data_devolucao DESC
                        LIMIT :limit
                    """)

                    dev_results = session.execute(dev_sql, {'limit': self.limit}).fetchall()

                    ent_sql = text("""
                        SELECT e.*, m.nome as material_nome
                        FROM entradas_produtos e
                        LEFT JOIN materiais m ON e.produto_id = m.id
                        WHERE e.patrimonio IS NOT NULL 
                        AND e.patrimonio != '' 
                        AND e.patrimonio != 'N/A'
                        ORDER BY e.data_entrada DESC
                        LIMIT :limit
                    """)

                    ent_results = session.execute(ent_sql, {'limit': self.limit}).fetchall()

                self.progress.emit("Processando dados...")

                # Converter resultados para formato padrão
                movimentacoes = []
                patrimonios_unicos = set()

                # Processar requisições
                for row in req_results:
                    patrimonios_unicos.add(row.patrimonio)
                    movimentacoes.append({
                        'patrimonio': row.patrimonio or "N/A",
                        'data': row.data_requisicao,
                        'tipo': 'RETIRADA',
                        'os': row.ordem_servico,
                        'material': row.material_nome or row.produto_nome,
                        'tecnico': row.nome_tecnico or "N/A",
                        'local': row.local_retirada or "N/A",
                        'usuario': row.usuario_nome or row.nome_usuario,
                        'status_os': row.status,
                        'observacoes': row.observacao or "N/A"
                    })

                # Processar devoluções
                for row in dev_results:
                    patrimonios_unicos.add(row.patrimonio)
                    movimentacoes.append({
                        'patrimonio': row.patrimonio or "N/A",
                        'data': row.data_devolucao,
                        'tipo': 'DEVOLUÇÃO',
                        'os': row.ordem_servico,
                        'material': row.produto_nome,
                        'tecnico': "N/A",
                        'local': "N/A",
                        'usuario': row.usuario_nome or row.usuario_fechou,
                        'status_os': "Fechada",
                        'observacoes': row.motivo_retorno or "N/A"
                    })

                # Processar entradas
                for row in ent_results:
                    patrimonios_unicos.add(row.patrimonio)
                    movimentacoes.append({
                        'patrimonio': row.patrimonio or "N/A",
                        'data': row.data_entrada,
                        'tipo': 'ENTRADA',
                        'os': row.numero_documento,
                        'material': row.material_nome or "Material não identificado",
                        'tecnico': "Sistema",
                        'local': "Estoque",
                        'usuario': "Sistema",
                        'status_os': "Processada",
                        'observacoes': f"Qtd: {row.quantidade} | {row.observacao or 'Entrada de material'}"
                    })

                # Ordenar por data (mais recente primeiro)
                movimentacoes.sort(key=lambda x: x['data'], reverse=True)

                # Preparar informações do patrimônio
                if self.termo_pesquisa:
                    resultado['patrimonio_info'] = {
                        'material': f"Pesquisa: '{self.termo_pesquisa}' - {len(patrimonios_unicos)} patrimônios",
                        'status': "PESQUISA MÚLTIPLA",
                        'ultima_os': movimentacoes[0]['os'] if movimentacoes else "-",
                        'tecnico': movimentacoes[0]['tecnico'] if movimentacoes else "-",
                        'local': movimentacoes[0]['local'] if movimentacoes else "-",
                        'total_mov': str(len(movimentacoes))
                    }
                else:
                    resultado['patrimonio_info'] = {
                        'material': f"{len(patrimonios_unicos)} patrimônios/DIS diferentes",
                        'status': "VISUALIZAÇÃO GERAL",
                        'ultima_os': movimentacoes[0]['os'] if movimentacoes else "-",
                        'tecnico': movimentacoes[0]['tecnico'] if movimentacoes else "-",
                        'local': movimentacoes[0]['local'] if movimentacoes else "-",
                        'total_mov': str(len(movimentacoes))
                    }

                # Estatísticas
                total_retiradas = sum(1 for m in movimentacoes if m['tipo'] == 'RETIRADA')
                total_devolucoes = sum(1 for m in movimentacoes if m['tipo'] == 'DEVOLUÇÃO')
                total_entradas = sum(1 for m in movimentacoes if m['tipo'] == 'ENTRADA')

                resultado['estatisticas'] = {
                    'total_patrimonios': len(patrimonios_unicos),
                    'total_movimentacoes': len(movimentacoes),
                    'total_retiradas': total_retiradas,
                    'total_devolucoes': total_devolucoes,
                    'total_entradas': total_entradas,
                    'oss_unicas': len(set(m['os'] for m in movimentacoes)),
                    'primeira_data': min(m['data'] for m in movimentacoes).strftime(
                        '%d/%m/%Y') if movimentacoes else "N/A",
                    'ultima_data': max(m['data'] for m in movimentacoes).strftime(
                        '%d/%m/%Y') if movimentacoes else "N/A"
                }

                resultado['movimentacoes'] = movimentacoes

                self.progress.emit("Concluído!")
                self.finished.emit(resultado)

        except Exception as e:
            self.error.emit(str(e))


class TelaPesquisaPatrimonio(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        # Timer para pesquisa dinâmica
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.pesquisar_patrimonio)

        # Worker thread para pesquisas
        self.search_worker = None

        # Model para tabela otimizada
        self.table_model = MovimentacaoTableModel()

        # Inicializar gerador de PDF
        self.pdf_generator = PDFGenerator()

        # Cache de dados atual
        self.movimentacoes_atual = []

        self.init_ui()
        self.setWindowTitle('Pesquisa de Patrimônio/DIS - OTIMIZADO')
        self.showMaximized()

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Aplicar estilo geral (mantido igual)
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
            QPushButton:disabled {
                background-color: #9e9e9e;
                color: #616161;
            }
            QTableView {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                font-size: 12px;
                color: #37474f;
                selection-background-color: #81c784;
            }
            QHeaderView::section {
                background-color: #90a4ae;
                color: white;
                padding: 4px;
                font-size: 13px;
                font-weight: bold;
                border: none;
            }
            QGroupBox {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                color: #37474f;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QTextEdit {
                background-color: rgba(255, 255, 255, 0.9);
                border: 1px solid #78909c;
                border-radius: 6px;
                font-size: 12px;
                color: #37474f;
            }
            QProgressBar {
                border: 1px solid #78909c;
                border-radius: 6px;
                text-align: center;
                background-color: rgba(255, 255, 255, 0.8);
            }
            QProgressBar::chunk {
                background-color: #4caf50;
                border-radius: 5px;
            }
        """)

        # Título
        title_label = QLabel("Pesquisa de Patrimônio/DIS - VERSÃO OTIMIZADA")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            color: #0D47A1;
            background-color: transparent;
            padding: 10px;
            margin-bottom: 10px;
        """)
        main_layout.addWidget(title_label)

        # Área de pesquisa
        search_frame = QFrame()
        search_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.9);
                border: 1px solid #78909c;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        search_layout = QHBoxLayout(search_frame)

        search_label = QLabel('Patrimônio/DIS:')
        search_label.setStyleSheet("font-size: 16px; font-weight: bold;")

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Pesquise em patrimônios/DIS (números ou contendo 'DIS')...")
        self.search_input.setStyleSheet("font-size: 14px; padding: 10px;")
        self.search_input.textChanged.connect(self.iniciar_pesquisa_dinamica)
        self.search_input.returnPressed.connect(self.pesquisar_patrimonio)

        self.search_button = QPushButton('Pesquisar')
        self.search_button.clicked.connect(self.pesquisar_patrimonio)
        self.search_button.setStyleSheet("font-size: 14px; padding: 10px 20px;")

        self.clear_button = QPushButton('Limpar')
        self.clear_button.clicked.connect(self.limpar_pesquisa)
        self.clear_button.setStyleSheet("font-size: 14px; padding: 10px 20px;")

        self.show_all_button = QPushButton('Mostrar Tudo')
        self.show_all_button.clicked.connect(self.mostrar_todos)
        self.show_all_button.setStyleSheet("font-size: 14px; padding: 10px 20px; background-color: #2ecc71;")

        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input, 1)
        search_layout.addWidget(self.search_button)
        search_layout.addWidget(self.show_all_button)
        search_layout.addWidget(self.clear_button)

        main_layout.addWidget(search_frame)

        # Barra de progresso
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 0)  # Modo indeterminado
        main_layout.addWidget(self.progress_bar)

        # Label de status
        self.status_label_search = QLabel("")
        self.status_label_search.setAlignment(Qt.AlignCenter)
        self.status_label_search.setStyleSheet("color: #666; font-style: italic;")
        self.status_label_search.setVisible(False)
        main_layout.addWidget(self.status_label_search)

        # Splitter principal para dividir informações e histórico
        splitter = QSplitter(Qt.Vertical)

        # Área de informações do patrimônio
        info_group = QGroupBox("Informações do Patrimônio")
        info_layout = QGridLayout(info_group)

        # Labels para informações
        info_layout.addWidget(QLabel("Material:"), 0, 0)
        self.material_label = QLabel("-")
        self.material_label.setStyleSheet(
            "font-weight: normal; background-color: rgba(255, 255, 255, 0.5); padding: 5px; border-radius: 3px;")
        info_layout.addWidget(self.material_label, 0, 1)

        info_layout.addWidget(QLabel("Status Atual:"), 0, 2)
        self.status_label = QLabel("-")
        self.status_label.setStyleSheet(
            "font-weight: normal; background-color: rgba(255, 255, 255, 0.5); padding: 5px; border-radius: 3px;")
        info_layout.addWidget(self.status_label, 0, 3)

        info_layout.addWidget(QLabel("Última OS:"), 1, 0)
        self.ultima_os_label = QLabel("-")
        self.ultima_os_label.setStyleSheet(
            "font-weight: normal; background-color: rgba(255, 255, 255, 0.5); padding: 5px; border-radius: 3px;")
        info_layout.addWidget(self.ultima_os_label, 1, 1)

        info_layout.addWidget(QLabel("Técnico Atual:"), 1, 2)
        self.tecnico_label = QLabel("-")
        self.tecnico_label.setStyleSheet(
            "font-weight: normal; background-color: rgba(255, 255, 255, 0.5); padding: 5px; border-radius: 3px;")
        info_layout.addWidget(self.tecnico_label, 1, 3)

        info_layout.addWidget(QLabel("Local Atual:"), 2, 0)
        self.local_label = QLabel("-")
        self.local_label.setStyleSheet(
            "font-weight: normal; background-color: rgba(255, 255, 255, 0.5); padding: 5px; border-radius: 3px;")
        info_layout.addWidget(self.local_label, 2, 1)

        info_layout.addWidget(QLabel("Total de Movimentações:"), 2, 2)
        self.total_mov_label = QLabel("-")
        self.total_mov_label.setStyleSheet(
            "font-weight: normal; background-color: rgba(255, 255, 255, 0.5); padding: 5px; border-radius: 3px;")
        info_layout.addWidget(self.total_mov_label, 2, 3)

        splitter.addWidget(info_group)

        # Área de histórico
        historico_group = QGroupBox("Histórico de Movimentações")
        historico_layout = QVBoxLayout(historico_group)

        # Tabela de histórico otimizada (QTableView + Model)
        from PyQt5.QtWidgets import QTableView
        self.historico_table = QTableView()
        self.historico_table.setModel(self.table_model)

        # Configurar propriedades da tabela
        self.historico_table.setAlternatingRowColors(True)
        self.historico_table.setSelectionBehavior(QTableView.SelectRows)
        self.historico_table.setSortingEnabled(True)

        # Configurar larguras das colunas
        header = self.historico_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # Patrimônio
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Data/Hora
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # Tipo
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # OS
        header.setSectionResizeMode(4, QHeaderView.Interactive)  # Material
        header.setSectionResizeMode(5, QHeaderView.Interactive)  # Técnico
        header.setSectionResizeMode(6, QHeaderView.Interactive)  # Local
        header.setSectionResizeMode(7, QHeaderView.Interactive)  # Usuário
        header.setSectionResizeMode(8, QHeaderView.ResizeToContents)  # Status OS
        header.setSectionResizeMode(9, QHeaderView.Interactive)  # Observações

        self.historico_table.setColumnWidth(4, 200)  # Material
        self.historico_table.setColumnWidth(5, 150)  # Técnico
        self.historico_table.setColumnWidth(6, 150)  # Local
        self.historico_table.setColumnWidth(7, 120)  # Usuário
        self.historico_table.setColumnWidth(9, 200)  # Observações

        historico_layout.addWidget(self.historico_table)

        # Resumo estatístico
        self.resumo_text = QTextEdit()
        self.resumo_text.setMaximumHeight(100)
        self.resumo_text.setReadOnly(True)
        historico_layout.addWidget(QLabel("Resumo:"))
        historico_layout.addWidget(self.resumo_text)

        splitter.addWidget(historico_group)
        splitter.setSizes([150, 400])  # Proporção entre as áreas

        main_layout.addWidget(splitter)

        # Botões de ação
        button_layout = QHBoxLayout()

        self.export_button = QPushButton('Exportar CSV')
        self.export_button.clicked.connect(self.exportar_historico)
        self.export_button.setEnabled(False)

        self.pdf_button = QPushButton('Gerar PDF')
        self.pdf_button.clicked.connect(self.gerar_pdf)
        self.pdf_button.setEnabled(False)
        self.pdf_button.setStyleSheet("font-size: 14px; padding: 10px 20px; background-color: #e74c3c;")

        self.refresh_button = QPushButton('Atualizar')
        self.refresh_button.clicked.connect(self.pesquisar_patrimonio)
        self.refresh_button.setEnabled(False)

        button_layout.addWidget(self.export_button)
        button_layout.addWidget(self.pdf_button)
        button_layout.addWidget(self.refresh_button)
        button_layout.addStretch()

        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)

    def iniciar_pesquisa_dinamica(self):
        """Inicia o timer para pesquisa dinâmica"""
        self.search_timer.stop()
        texto = self.search_input.text().strip()

        # Só inicia timer se tiver 2+ caracteres
        if len(texto) >= 2:
            self.search_timer.start(1000)  # Aumentado para 1 segundo
        elif len(texto) == 0:
            # Campo vazio = limpar dados
            self.limpar_dados_silencioso()

    def mostrar_todos(self):
        """Mostra todas as movimentações que tenham patrimônio/DIS"""
        self.search_timer.stop()
        self.search_input.blockSignals(True)
        self.search_input.clear()
        self.search_input.blockSignals(False)
        self.pesquisar_patrimonio()

    def limpar_pesquisa(self):
        """Limpa a pesquisa e reseta a interface"""
        self.search_input.clear()
        self.limpar_dados_silencioso()

    def limpar_dados_silencioso(self):
        """Limpa os dados sem mostrar mensagens"""
        self.table_model.updateData([])
        self.resumo_text.clear()
        self.movimentacoes_atual = []

        # Resetar labels
        self.material_label.setText("-")
        self.status_label.setText("-")
        self.status_label.setStyleSheet(
            "font-weight: normal; background-color: rgba(255, 255, 255, 0.5); padding: 5px; border-radius: 3px;")
        self.ultima_os_label.setText("-")
        self.tecnico_label.setText("-")
        self.local_label.setText("-")
        self.total_mov_label.setText("-")

        self.export_button.setEnabled(False)
        self.pdf_button.setEnabled(False)
        self.refresh_button.setEnabled(False)

    def pesquisar_patrimonio(self):
        """Inicia pesquisa otimizada em thread separada"""
        # Cancelar pesquisa anterior se existir
        if self.search_worker and self.search_worker.isRunning():
            self.search_worker.terminate()
            self.search_worker.wait()

        termo_pesquisa = self.search_input.text().strip()

        # Mostrar indicadores de progresso
        self.progress_bar.setVisible(True)
        self.status_label_search.setVisible(True)

        # Desabilitar botões durante pesquisa
        self.search_button.setEnabled(False)
        self.show_all_button.setEnabled(False)
        self.clear_button.setEnabled(False)

        # Criar e configurar worker
        self.search_worker = SearchWorker(termo_pesquisa)
        self.search_worker.finished.connect(self.on_search_finished)
        self.search_worker.error.connect(self.on_search_error)
        self.search_worker.progress.connect(self.on_search_progress)

        # Iniciar pesquisa
        self.search_worker.start()

    def on_search_progress(self, message):
        """Atualiza status de progresso"""
        self.status_label_search.setText(message)

    def on_search_finished(self, resultado):
        """Processa resultados da pesquisa"""
        try:
            # Esconder indicadores de progresso
            self.progress_bar.setVisible(False)
            self.status_label_search.setVisible(False)

            # Reabilitar botões
            self.search_button.setEnabled(True)
            self.show_all_button.setEnabled(True)
            self.clear_button.setEnabled(True)

            # Verificar se há resultados
            if not resultado['movimentacoes']:
                self.limpar_dados_silencioso()
                QMessageBox.information(self, 'Informação', 'Nenhuma movimentação encontrada.')
                return

            # Atualizar dados da interface
            self.movimentacoes_atual = resultado['movimentacoes']

            # Atualizar informações do patrimônio
            info = resultado['patrimonio_info']
            self.material_label.setText(info['material'])
            self.status_label.setText(info['status'])

            # Definir cor do status
            if info['status'] == "PESQUISA MÚLTIPLA":
                self.status_label.setStyleSheet(
                    "font-weight: bold; color: purple; background-color: rgba(230, 230, 250, 0.8); padding: 5px; border-radius: 3px;")
            elif info['status'] == "VISUALIZAÇÃO GERAL":
                self.status_label.setStyleSheet(
                    "font-weight: bold; color: blue; background-color: rgba(173, 216, 230, 0.3); padding: 5px; border-radius: 3px;")

            self.ultima_os_label.setText(info['ultima_os'])
            self.tecnico_label.setText(info['tecnico'])
            self.local_label.setText(info['local'])
            self.total_mov_label.setText(info['total_mov'])

            # Atualizar tabela usando model otimizado
            self.table_model.updateData(resultado['movimentacoes'])

            # Gerar resumo
            self.gerar_resumo_otimizado(resultado['estatisticas'])

            # Habilitar botões de ação
            self.export_button.setEnabled(True)
            self.pdf_button.setEnabled(True)
            self.refresh_button.setEnabled(True)

        except Exception as e:
            self.on_search_error(f"Erro ao processar resultados: {str(e)}")

    def on_search_error(self, error_message):
        """Trata erros da pesquisa"""
        # Esconder indicadores de progresso
        self.progress_bar.setVisible(False)
        self.status_label_search.setVisible(False)

        # Reabilitar botões
        self.search_button.setEnabled(True)
        self.show_all_button.setEnabled(True)
        self.clear_button.setEnabled(True)

        # Mostrar erro
        QMessageBox.critical(self, 'Erro', f'Erro na pesquisa: {error_message}')

    def gerar_resumo_otimizado(self, estatisticas):
        """Gera resumo usando estatísticas pré-calculadas"""
        resumo = f"""📊 RESUMO OTIMIZADO:
    • Total de Patrimônios/DIS: {estatisticas['total_patrimonios']}
    • Total de Movimentações: {estatisticas['total_movimentacoes']} 
    - Retiradas: {estatisticas['total_retiradas']}
    - Devoluções: {estatisticas['total_devolucoes']}
    - Entradas: {estatisticas['total_entradas']}
    • Ordens de Serviço Envolvidas: {estatisticas['oss_unicas']}
    • Período: {estatisticas['primeira_data']} até {estatisticas['ultima_data']}
    """

        self.resumo_text.setPlainText(resumo)

    def gerar_pdf(self):
        """Gera relatório em PDF do histórico de movimentações"""
        try:
            termo_pesquisa = self.search_input.text().strip()

            # Coletar dados para o PDF
            dados_relatorio = {
                'termo_pesquisa': termo_pesquisa,
                'material': self.material_label.text(),
                'status': self.status_label.text(),
                'ultima_os': self.ultima_os_label.text(),
                'tecnico': self.tecnico_label.text(),
                'local': self.local_label.text(),
                'total_movimentacoes': self.total_mov_label.text(),
                'resumo': self.resumo_text.toPlainText(),
                'movimentacoes': self.movimentacoes_atual
            }

            # Gerar PDF usando o gerador externo
            self.pdf_generator.gerar_pdf_patrimonio(dados_relatorio, self)

        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao gerar PDF: {str(e)}')

    def exportar_historico(self):
        """Exporta o histórico para CSV de forma otimizada"""
        try:
            if not self.movimentacoes_atual:
                QMessageBox.warning(self, 'Aviso', 'Nenhum dado para exportar.')
                return

            termo_pesquisa = self.search_input.text().strip()
            if termo_pesquisa:
                filename = f"historico_patrimonio_{termo_pesquisa}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            else:
                filename = f"historico_todos_patrimonios_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

            # Sanitizar nome do arquivo
            import re
            filename = re.sub(r'[<>:"/\\|?*]', '_', filename)

            filepath, _ = QFileDialog.getSaveFileName(
                self,
                "Exportar Histórico",
                filename,
                "CSV Files (*.csv);;All Files (*)"
            )

            if filepath:
                # Mostrar progresso para grandes volumes
                if len(self.movimentacoes_atual) > 100:
                    self.progress_bar.setVisible(True)
                    self.status_label_search.setText("Exportando dados...")
                    self.status_label_search.setVisible(True)

                with open(filepath, 'w', newline='', encoding='utf-8-sig') as csvfile:  # utf-8-sig para Excel
                    writer = csv.writer(csvfile, delimiter=';')  # Ponto e vírgula para Excel brasileiro

                    # Cabeçalho
                    writer.writerow([
                        'Patrimônio/DIS', 'Data/Hora', 'Tipo', 'OS', 'Material', 'Técnico',
                        'Local', 'Usuário Sistema', 'Status OS', 'Observações'
                    ])

                    # Dados otimizados
                    for i, mov in enumerate(self.movimentacoes_atual):
                        if i % 100 == 0 and len(self.movimentacoes_atual) > 100:
                            # Atualizar progresso a cada 100 registros
                            from PyQt5.QtWidgets import QApplication
                            QApplication.processEvents()

                        writer.writerow([
                            mov['patrimonio'],
                            mov['data'].strftime('%d/%m/%Y %H:%M:%S'),
                            mov['tipo'],
                            mov['os'],
                            mov['material'],
                            mov['tecnico'],
                            mov['local'],
                            mov['usuario'],
                            mov['status_os'],
                            mov['observacoes']
                        ])

                # Esconder progresso
                self.progress_bar.setVisible(False)
                self.status_label_search.setVisible(False)

                QMessageBox.information(
                    self,
                    'Sucesso',
                    f'Histórico exportado com sucesso!\n'
                    f'{len(self.movimentacoes_atual)} registros salvos em:\n{filepath}'
                )

        except Exception as e:
            # Esconder progresso em caso de erro
            self.progress_bar.setVisible(False)
            self.status_label_search.setVisible(False)
            QMessageBox.critical(self, 'Erro', f'Erro ao exportar: {str(e)}')

    def closeEvent(self, event):
        """Cancela worker ao fechar a janela"""
        if self.search_worker and self.search_worker.isRunning():
            self.search_worker.terminate()
            self.search_worker.wait()
        event.accept()