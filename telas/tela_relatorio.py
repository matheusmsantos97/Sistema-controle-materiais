# tela_movimentacoes_atualizada.py
# Esta é uma versão ATUALIZADA do seu arquivo existente com o filtro integrado

from collections import defaultdict
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QPushButton, QMessageBox, QLabel,
                             QFileDialog, QLineEdit, QTextEdit, QDateEdit, QTabWidget, QDialog, QHBoxLayout, QComboBox,
                             QFormLayout, QHeaderView, QCompleter, QGroupBox, QGridLayout, QSplitter, QFrame,
                             QScrollArea, QCheckBox, QSpinBox)
from PyQt5.QtCore import Qt, QDate, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QTextDocument, QTextCursor, QIcon
from PyQt5.QtPrintSupport import QPrinter, QPrintPreviewDialog
from banco_de_dados import Requisicao, Devolucao, EntradaProduto, Material
from database_config import session_scope
from sessao_usuario import SessaoUsuario
from datetime import datetime, timedelta
from pdf_generator_relatorios import PDFGeneratorRelatorios


from telas.tela_base import TelaBaseComESC


class FiltroPeriodoSimples(QGroupBox):
    """Widget simplificado de filtro por período para integração"""
    filtroAplicado = pyqtSignal(dict)

    def __init__(self):
        super().__init__("📅 Filtro por Período")
        self.setupUI()

    def setupUI(self):
        layout = QVBoxLayout()

        # Seção de botões rápidos
        quick_layout = QGridLayout()

        self.btn_hoje = QPushButton("Hoje")
        self.btn_hoje.clicked.connect(lambda: self.aplicar_periodo_rapido(0, 0))
        quick_layout.addWidget(self.btn_hoje, 0, 0)

        self.btn_7dias = QPushButton("7 dias")
        self.btn_7dias.clicked.connect(lambda: self.aplicar_periodo_rapido(7))
        quick_layout.addWidget(self.btn_7dias, 0, 1)

        self.btn_15dias = QPushButton("15 dias")
        self.btn_15dias.clicked.connect(lambda: self.aplicar_periodo_rapido(15))
        quick_layout.addWidget(self.btn_15dias, 0, 2)

        self.btn_30dias = QPushButton("30 dias")
        self.btn_30dias.clicked.connect(lambda: self.aplicar_periodo_rapido(30))
        quick_layout.addWidget(self.btn_30dias, 1, 0)

        self.btn_60dias = QPushButton("60 dias")
        self.btn_60dias.clicked.connect(lambda: self.aplicar_periodo_rapido(60))
        quick_layout.addWidget(self.btn_60dias, 1, 1)

        self.btn_90dias = QPushButton("90 dias")
        self.btn_90dias.clicked.connect(lambda: self.aplicar_periodo_rapido(90))
        quick_layout.addWidget(self.btn_90dias, 1, 2)

        self.btn_mes_atual = QPushButton("Mês Atual")
        self.btn_mes_atual.clicked.connect(self.aplicar_mes_atual)
        quick_layout.addWidget(self.btn_mes_atual, 2, 0)

        self.btn_mes_anterior = QPushButton("Mês Anterior")
        self.btn_mes_anterior.clicked.connect(self.aplicar_mes_anterior)
        quick_layout.addWidget(self.btn_mes_anterior, 2, 1)

        self.btn_ano_atual = QPushButton("Ano Atual")
        self.btn_ano_atual.clicked.connect(self.aplicar_ano_atual)
        quick_layout.addWidget(self.btn_ano_atual, 2, 2)

        layout.addLayout(quick_layout)

        # Separador
        linha = QFrame()
        linha.setFrameShape(QFrame.HLine)
        linha.setFrameShadow(QFrame.Sunken)
        layout.addWidget(linha)

        # Período personalizado
        custom_layout = QGridLayout()

        custom_layout.addWidget(QLabel("De:"), 0, 0)
        self.data_inicio = QDateEdit()
        self.data_inicio.setDate(QDate.currentDate().addDays(-30))
        self.data_inicio.setCalendarPopup(True)
        self.data_inicio.setDisplayFormat("dd/MM/yyyy")
        custom_layout.addWidget(self.data_inicio, 0, 1)

        custom_layout.addWidget(QLabel("Até:"), 0, 2)
        self.data_fim = QDateEdit()
        self.data_fim.setDate(QDate.currentDate())
        self.data_fim.setCalendarPopup(True)
        self.data_fim.setDisplayFormat("dd/MM/yyyy")
        custom_layout.addWidget(self.data_fim, 0, 3)

        layout.addLayout(custom_layout)

        # Botões de ação
        btn_layout = QHBoxLayout()

        self.btn_aplicar = QPushButton("🔍 Aplicar Filtro")
        self.btn_aplicar.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #229954;
            }
        """)
        self.btn_aplicar.clicked.connect(self.aplicar_filtro_personalizado)
        btn_layout.addWidget(self.btn_aplicar)

        self.btn_limpar = QPushButton("🔄 Limpar")
        self.btn_limpar.clicked.connect(self.limpar_filtro)
        btn_layout.addWidget(self.btn_limpar)

        layout.addLayout(btn_layout)

        # Label de informação
        self.label_info = QLabel("Mostrando: Últimos 30 dias")
        self.label_info.setAlignment(Qt.AlignCenter)
        self.label_info.setStyleSheet("""
            QLabel {
                background-color: #e8f4f8;
                padding: 5px;
                border-radius: 3px;
                font-weight: bold;
                color: #2c3e50;
            }
        """)
        layout.addWidget(self.label_info)

        self.setLayout(layout)

    def aplicar_periodo_rapido(self, dias, dias_inicio=None):
        """Aplica um período rápido"""
        if dias_inicio is None:
            dias_inicio = dias

        data_fim = datetime.now().date()
        data_inicio = data_fim - timedelta(days=dias_inicio)

        self.data_inicio.setDate(QDate(data_inicio.year, data_inicio.month, data_inicio.day))
        self.data_fim.setDate(QDate(data_fim.year, data_fim.month, data_fim.day))

        self.aplicar_filtro_personalizado()

        if dias == 0:
            self.label_info.setText("Mostrando: Hoje")
        else:
            self.label_info.setText(f"Mostrando: Últimos {dias} dias")

    def aplicar_mes_atual(self):
        """Aplica o filtro para o mês atual"""
        hoje = datetime.now().date()
        data_inicio = datetime(hoje.year, hoje.month, 1).date()

        self.data_inicio.setDate(QDate(data_inicio.year, data_inicio.month, data_inicio.day))
        self.data_fim.setDate(QDate(hoje.year, hoje.month, hoje.day))

        self.aplicar_filtro_personalizado()
        self.label_info.setText(f"Mostrando: {hoje.strftime('%B/%Y')}")

    def aplicar_mes_anterior(self):
        """Aplica o filtro para o mês anterior"""
        hoje = datetime.now().date()

        if hoje.month == 1:
            mes_anterior = 12
            ano_anterior = hoje.year - 1
        else:
            mes_anterior = hoje.month - 1
            ano_anterior = hoje.year

        data_inicio = datetime(ano_anterior, mes_anterior, 1).date()

        # Último dia do mês anterior
        if mes_anterior == 12:
            data_fim = datetime(ano_anterior, 12, 31).date()
        else:
            data_fim = datetime(hoje.year, hoje.month, 1).date() - timedelta(days=1)

        self.data_inicio.setDate(QDate(data_inicio.year, data_inicio.month, data_inicio.day))
        self.data_fim.setDate(QDate(data_fim.year, data_fim.month, data_fim.day))

        self.aplicar_filtro_personalizado()
        self.label_info.setText(f"Mostrando: {data_inicio.strftime('%B/%Y')}")

    def aplicar_ano_atual(self):
        """Aplica o filtro para o ano atual"""
        hoje = datetime.now().date()
        data_inicio = datetime(hoje.year, 1, 1).date()

        self.data_inicio.setDate(QDate(data_inicio.year, data_inicio.month, data_inicio.day))
        self.data_fim.setDate(QDate(hoje.year, hoje.month, hoje.day))

        self.aplicar_filtro_personalizado()
        self.label_info.setText(f"Mostrando: Ano {hoje.year}")

    def aplicar_filtro_personalizado(self):
        """Aplica o filtro personalizado"""
        data_inicio = self.data_inicio.date().toPyDate()
        data_fim = self.data_fim.date().toPyDate()

        # Atualizar label
        self.label_info.setText(
            f"Mostrando: {data_inicio.strftime('%d/%m/%Y')} - {data_fim.strftime('%d/%m/%Y')}"
        )

        # Emitir sinal
        self.filtroAplicado.emit({
            'data_inicio': data_inicio,
            'data_fim': data_fim
        })

    def limpar_filtro(self):
        """Limpa o filtro e volta ao padrão"""
        self.aplicar_periodo_rapido(30)


class TelaMovimentacoes(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.dados_carregados = False
        self.setWindowTitle('Sistema de Relatórios e Movimentações')
        self.setGeometry(100, 100, 1400, 800)
        self.showMaximized()
        self.setupUI()
        self.aplicar_estilos()
        # Carregar dados iniciais
        self.carregar_dados_iniciais()

    def setupUI(self):
        # Layout principal
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Cabeçalho
        header_layout = self.criar_cabecalho()
        main_layout.addLayout(header_layout)

        # Área principal com splitter
        splitter_principal = QSplitter(Qt.Horizontal)
        main_layout.addWidget(splitter_principal)

        # Painel esquerdo - Controles
        painel_controles = self.criar_painel_controles()
        splitter_principal.addWidget(painel_controles)

        # Painel direito - Dados
        painel_dados = self.criar_painel_dados()
        splitter_principal.addWidget(painel_dados)

        # Configurar proporções do splitter
        splitter_principal.setSizes([400, 1000])

        # Barra de status
        self.status_bar = QLabel("Pronto")
        self.status_bar.setStyleSheet("QLabel { padding: 5px; background-color: #e8f4f8; }")
        main_layout.addWidget(self.status_bar)

    def criar_cabecalho(self):
        layout = QHBoxLayout()

        # Título
        titulo = QLabel("Sistema de Relatórios e Movimentações")
        titulo.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #2c3e50;
                padding: 10px;
            }
        """)
        layout.addWidget(titulo)

        layout.addStretch()

        # Info do usuário
        self.label_usuario = QLabel()
        self.label_usuario.setAlignment(Qt.AlignRight)
        self.label_usuario.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #7f8c8d;
                padding: 10px;
            }
        """)
        layout.addWidget(self.label_usuario)

        # Atualizar info do usuário
        nome_usuario = SessaoUsuario.get_nome_completo()
        if nome_usuario:
            self.label_usuario.setText(nome_usuario)

        return layout

    def criar_painel_controles(self):
        """Cria o painel de controles - VERSÃO ATUALIZADA COM FILTRO E PDF"""
        widget = QWidget()
        widget.setMaximumWidth(420)
        layout = QVBoxLayout(widget)

        # ===== NOVO: Widget de Filtro por Período =====
        self.filtro_periodo = FiltroPeriodoSimples()
        self.filtro_periodo.filtroAplicado.connect(self.aplicar_filtro_periodo)
        layout.addWidget(self.filtro_periodo)

        # ===== MANTÉM OS CONTROLES ORIGINAIS =====

        # Controle de período de carregamento de dados (MODIFICADO)
        periodo_group = QGroupBox("Carregamento de Dados")
        periodo_layout = QVBoxLayout()

        # Botão para carregar todos os dados (mantido mas modificado)
        btn_todos = QPushButton("⚠️ Carregar TODOS os Dados")
        btn_todos.clicked.connect(self.carregar_todos_dados)
        btn_todos.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        periodo_layout.addWidget(btn_todos)

        # Aviso sobre carregamento
        aviso = QLabel("⚠️ Use o filtro acima para períodos específicos")
        aviso.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        aviso.setWordWrap(True)
        periodo_layout.addWidget(aviso)

        periodo_group.setLayout(periodo_layout)
        layout.addWidget(periodo_group)

        # Ações rápidas (MODIFICADO PARA INCLUIR PDF)
        acoes_group = QGroupBox("Ações Rápidas")
        acoes_layout = QVBoxLayout()

        btn_atualizar = QPushButton("🔄 Atualizar Dados")
        btn_atualizar.clicked.connect(self.atualizar_dados_periodo_atual)
        btn_atualizar.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        acoes_layout.addWidget(btn_atualizar)

        # NOVO: Botão de gerar PDF
        btn_pdf = QPushButton("📄 Gerar PDF")
        btn_pdf.clicked.connect(self.gerar_relatorio_pdf)
        btn_pdf.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        acoes_layout.addWidget(btn_pdf)

        btn_backup = QPushButton("💾 Fazer Backup")
        btn_backup.clicked.connect(self.fazer_backup)
        btn_backup.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        acoes_layout.addWidget(btn_backup)

        # Botão de exportar para Excel
        btn_excel = QPushButton("📊 Exportar Excel")
        btn_excel.clicked.connect(self.exportar_excel)
        btn_excel.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #229954;
            }
        """)
        acoes_layout.addWidget(btn_excel)

        acoes_group.setLayout(acoes_layout)
        layout.addWidget(acoes_group)

        # Informações do sistema (mantidas)
        info_group = QGroupBox("Informações do Sistema")
        info_layout = QVBoxLayout()

        self.info_label = QLabel("Sistema inicializado")
        self.info_label.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        info_layout.addWidget(self.info_label)

        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        layout.addStretch()
        return widget

    def gerar_relatorio_pdf(self):
        """Gera relatório PDF das movimentações filtradas"""
        try:
            if self.tabela_movimentacoes.rowCount() == 0:
                QMessageBox.warning(self, "Aviso", "Nenhum dado para gerar o relatório PDF.")
                return

            self.atualizar_status("Gerando relatório PDF...")
            
            # Coletar dados da tabela para o relatório
            movimentacoes = []
            
            for row in range(self.tabela_movimentacoes.rowCount()):
                # Verificar se a linha não está oculta
                if not self.tabela_movimentacoes.isRowHidden(row):
                    # Extrair dados da linha
                    os_item = self.tabela_movimentacoes.item(row, 0)
                    tipo_item = self.tabela_movimentacoes.item(row, 1)
                    produto_item = self.tabela_movimentacoes.item(row, 2)
                    quantidade_item = self.tabela_movimentacoes.item(row, 3)
                    data_item = self.tabela_movimentacoes.item(row, 4)
                    usuario_item = self.tabela_movimentacoes.item(row, 5)
                    local_item = self.tabela_movimentacoes.item(row, 6)
                    
                    # Converter string de data de volta para datetime para o PDF
                    try:
                        data_str = data_item.text() if data_item else ""
                        data_obj = datetime.strptime(data_str, '%d/%m/%Y %H:%M:%S')
                    except:
                        data_obj = datetime.now()
                    
                    movimentacao = {
                        'patrimonio': 'N/A',  # Não temos patrimônio específico nesta tela
                        'data': data_obj,
                        'tipo': tipo_item.text() if tipo_item else "N/A",
                        'os': os_item.text() if os_item else "N/A",
                        'material': produto_item.text() if produto_item else "N/A",
                        'tecnico': usuario_item.text() if usuario_item else "N/A",
                        'local': local_item.text() if local_item else "N/A",
                        'usuario': usuario_item.text() if usuario_item else "N/A",
                        'status_os': 'N/A',  # Não temos status específico
                        'observacoes': f"Qtd: {quantidade_item.text()}" if quantidade_item else "N/A"
                    }
                    movimentacoes.append(movimentacao)
            
            # Gerar estatísticas resumo
            total_registros = len(movimentacoes)
            tipos_count = {}
            
            for mov in movimentacoes:
                tipo = mov['tipo']
                tipos_count[tipo] = tipos_count.get(tipo, 0) + 1
            
            # Montar texto do resumo
            resumo_linhas = [
                f"Total de movimentações: {total_registros}",
                ""
            ]
            
            for tipo, count in tipos_count.items():
                porcentagem = (count / total_registros * 100) if total_registros > 0 else 0
                resumo_linhas.append(f"{tipo}: {count} ({porcentagem:.1f}%)")
            
            # Obter informações do filtro atual
            data_inicio = self.filtro_periodo.data_inicio.date().toPyDate()
            data_fim = self.filtro_periodo.data_fim.date().toPyDate()
            termo_pesquisa = f"Período: {data_inicio.strftime('%d/%m/%Y')} - {data_fim.strftime('%d/%m/%Y')}"
            
            # Preparar dados do relatório
            dados_relatorio = {
                'termo_pesquisa': termo_pesquisa,
                'resumo': '\n'.join(resumo_linhas),
                'movimentacoes': movimentacoes
            }
            
            # Gerar PDF
            pdf_generator = PDFGeneratorRelatorios()
            pdf_generator.gerar_pdf_movimentacoes(dados_relatorio, self)
            
            self.atualizar_status("Relatório PDF gerado com sucesso")
            
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao gerar relatório PDF: {e}")
            self.atualizar_status("Erro ao gerar PDF")
            print(f"❌ Erro ao gerar PDF: {e}")

    def aplicar_filtro_periodo(self, filtro_data):
        """Aplica o filtro de período selecionado"""
        data_inicio = filtro_data['data_inicio']
        data_fim = filtro_data['data_fim']

        self.atualizar_status(f"Aplicando filtro: {data_inicio.strftime('%d/%m/%Y')} - {data_fim.strftime('%d/%m/%Y')}")

        # Usar o método existente com as datas do filtro
        self.carregar_movimentacoes(
            data_inicio=data_inicio,
            data_fim=data_fim,
            apenas_periodo=True
        )

        self.atualizar_contadores()

    def atualizar_dados_periodo_atual(self):
        """Atualiza os dados mantendo o período atual do filtro"""
        # Reaplica o filtro atual
        self.filtro_periodo.aplicar_filtro_personalizado()

    def exportar_excel(self):
        """Exporta os dados filtrados para Excel"""
        if self.tabela_movimentacoes.rowCount() == 0:
            QMessageBox.warning(self, "Aviso", "Nenhum dado para exportar.")
            return

        try:
            # Tentar importar openpyxl
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, PatternFill, Alignment
                usar_openpyxl = True
            except ImportError:
                usar_openpyxl = False

            # Escolher arquivo
            if usar_openpyxl:
                file_name, _ = QFileDialog.getSaveFileName(
                    self, "Exportar para Excel",
                    f"movimentacoes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    "Excel Files (*.xlsx)"
                )
            else:
                file_name, _ = QFileDialog.getSaveFileName(
                    self, "Exportar para CSV",
                    f"movimentacoes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    "CSV Files (*.csv)"
                )

            if not file_name:
                return

            if usar_openpyxl:
                # Exportar como Excel
                wb = Workbook()
                ws = wb.active
                ws.title = "Movimentações"

                # Cabeçalhos
                headers = []
                for col in range(self.tabela_movimentacoes.columnCount()):
                    header = self.tabela_movimentacoes.horizontalHeaderItem(col)
                    headers.append(header.text() if header else f"Col{col}")

                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")

                # Dados
                for row in range(self.tabela_movimentacoes.rowCount()):
                    for col in range(self.tabela_movimentacoes.columnCount()):
                        item = self.tabela_movimentacoes.item(row, col)
                        value = item.text() if item else ""
                        ws.cell(row=row + 2, column=col + 1, value=value)

                # Ajustar larguras
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width

                wb.save(file_name)
                QMessageBox.information(self, "Sucesso", f"Dados exportados para:\n{file_name}")

            else:
                # Exportar como CSV
                with open(file_name, 'w', encoding='utf-8-sig') as file:
                    # Cabeçalhos
                    headers = []
                    for col in range(self.tabela_movimentacoes.columnCount()):
                        header = self.tabela_movimentacoes.horizontalHeaderItem(col)
                        headers.append(header.text() if header else f"Col{col}")
                    file.write(','.join(headers) + '\n')

                    # Dados
                    for row in range(self.tabela_movimentacoes.rowCount()):
                        line = []
                        for col in range(self.tabela_movimentacoes.columnCount()):
                            item = self.tabela_movimentacoes.item(row, col)
                            text = item.text() if item else ""
                            if ',' in text:
                                text = f'"{text}"'
                            line.append(text)
                        file.write(','.join(line) + '\n')

                QMessageBox.information(self, "Sucesso", f"Dados exportados para:\n{file_name}")

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao exportar: {e}")

    # ===== MÉTODOS ORIGINAIS (mantidos como estão) =====

    def criar_painel_dados(self):
        # [Mantém o código original]
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Abas para diferentes visualizações
        self.tab_widget = QTabWidget()

        # Aba: Movimentações
        self.tabela_movimentacoes = QTableWidget()
        self.tabela_movimentacoes.setColumnCount(7)
        self.tabela_movimentacoes.setHorizontalHeaderLabels(
            ["OS", "Tipo", "Produto", "Quantidade", "Data", "Usuário", "Local"])
        self.tabela_movimentacoes.horizontalHeader().setStretchLastSection(True)
        self.tabela_movimentacoes.setAlternatingRowColors(True)
        self.tab_widget.addTab(self.tabela_movimentacoes, "📋 Movimentações")

        layout.addWidget(self.tab_widget)

        # Informações resumidas
        info_layout = QHBoxLayout()

        self.label_total_registros = QLabel("Total: 0 registros")
        self.label_registros_visiveis = QLabel("Visíveis: 0 registros")
        self.label_ultima_atualizacao = QLabel("Última atualização: Nunca")

        info_layout.addWidget(self.label_total_registros)
        info_layout.addWidget(self.label_registros_visiveis)
        info_layout.addStretch()
        info_layout.addWidget(self.label_ultima_atualizacao)

        layout.addLayout(info_layout)

        return widget

    # [Manter todos os outros métodos originais como estão...]
    # aplicar_estilos, atualizar_status, atualizar_contadores,
    # obter_nome_por_username, carregar_dados_iniciais, etc.

    def aplicar_estilos(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #f8f9fa;
                color: #2c3e50;
                font-family: 'Segoe UI', 'Roboto', sans-serif;
                font-size: 12px;
            }

            QGroupBox {
                font-weight: bold;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                margin-top: 1ex;
                padding-top: 10px;
                background-color: white;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #2c3e50;
                font-size: 14px;
            }

            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: bold;
                min-height: 24px;
            }

            QPushButton:hover {
                background-color: #2980b9;
            }

            QTableWidget {
                background-color: white;
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                gridline-color: #ecf0f1;
            }

            QHeaderView::section {
                background-color: #34495e;
                color: white;
                padding: 8px;
                font-weight: bold;
                border: none;
                border-right: 1px solid #2c3e50;
            }

            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #ecf0f1;
            }

            QTableWidget::item:selected {
                background-color: #3498db;
                color: white;
            }

            QTabWidget::pane {
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                background-color: white;
            }

            QTabBar::tab {
                background: #ecf0f1;
                color: #2c3e50;
                padding: 10px 20px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
                font-weight: bold;
            }

            QTabBar::tab:selected {
                background: #3498db;
                color: white;
            }
        """)

    def atualizar_status(self, mensagem):
        """Atualiza a barra de status"""
        if hasattr(self, 'status_bar'):
            self.status_bar.setText(f"{datetime.now().strftime('%H:%M:%S')} - {mensagem}")
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {mensagem}")

    def atualizar_contadores(self):
        """Atualiza os contadores de registros"""
        if hasattr(self, 'tabela_movimentacoes'):
            total = self.tabela_movimentacoes.rowCount()
            visiveis = 0

            for row in range(total):
                if not self.tabela_movimentacoes.isRowHidden(row):
                    visiveis += 1

            if hasattr(self, 'label_total_registros'):
                self.label_total_registros.setText(f"Total: {total} registros")
            if hasattr(self, 'label_registros_visiveis'):
                self.label_registros_visiveis.setText(f"Visíveis: {visiveis} registros")

    def obter_nome_por_username(self, session, username):
        """Converte username para nome completo"""
        if not username:
            return "Não informado"

        if username == SessaoUsuario.get_usuario():
            return SessaoUsuario.get_nome_completo()

        try:
            from banco_de_dados import Usuario
            usuario = session.query(Usuario).filter_by(username=username).first()
            if usuario:
                return usuario.nome
        except Exception as e:
            print(f"Erro ao buscar nome do usuário {username}: {e}")

        return username

    def carregar_dados_iniciais(self):
        """Carrega dados iniciais com período padrão (últimos 30 dias) - MODIFICADO"""
        self.atualizar_status("Carregando dados iniciais...")
        # Aplicar o filtro padrão de 30 dias através do widget
        self.filtro_periodo.aplicar_periodo_rapido(30)
        self.dados_carregados = True
        print("🚀 Sistema inicializado com dados dos últimos 30 dias")

    def carregar_periodo_predefinido(self, dias):
        """DEPRECATED - Usa o filtro de período agora"""
        # Redireciona para o novo sistema de filtros
        self.filtro_periodo.aplicar_periodo_rapido(dias)

    def carregar_todos_dados(self):
        """Carrega todos os dados históricos"""
        try:
            reply = QMessageBox.question(
                self, 'Carregar Todos os Dados',
                'Isso irá carregar todo o histórico de movimentações.\n'
                'Pode levar alguns minutos dependendo da quantidade de dados.\n\n'
                'Deseja continuar?',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                self.atualizar_status("Carregando todos os dados históricos...")
                self.carregar_movimentacoes(apenas_periodo=False)
                self.atualizar_contadores()
                self.atualizar_status("Todos os dados históricos carregados")

                if hasattr(self, 'info_label'):
                    self.info_label.setText("Carregado: todos os dados históricos")

                # Atualizar o label do filtro
                self.filtro_periodo.label_info.setText("Mostrando: TODOS os dados")

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar todos os dados: {e}")

    def carregar_movimentacoes(self, data_inicio=None, data_fim=None, apenas_periodo=False):
        """Carrega movimentações do banco de dados - VERSÃO CORRIGIDA COM FILTRO DE PERÍODO"""
        try:
            self.atualizar_status("Carregando movimentações...")
            self.tabela_movimentacoes.setRowCount(0)

            with session_scope() as session:
                # Query base para requisições COM FILTRO DE PERÍODO
                query_req = session.query(Requisicao)
                if apenas_periodo and data_inicio and data_fim:
                    query_req = query_req.filter(
                        Requisicao.data_requisicao >= datetime.combine(data_inicio, datetime.min.time()),
                        Requisicao.data_requisicao <= datetime.combine(data_fim, datetime.max.time())
                    )
                requisicoes = query_req.all()

                # Query para entradas COM FILTRO DE PERÍODO
                query_entradas = session.query(EntradaProduto)
                if apenas_periodo and data_inicio and data_fim:
                    query_entradas = query_entradas.filter(
                        EntradaProduto.data_entrada >= datetime.combine(data_inicio, datetime.min.time()),
                        EntradaProduto.data_entrada <= datetime.combine(data_fim, datetime.max.time())
                    )
                entradas = query_entradas.all()

                # Query para retornos COM FILTRO DE PERÍODO
                query_retornos = session.query(Devolucao)
                if apenas_periodo and data_inicio and data_fim:
                    query_retornos = query_retornos.filter(
                        Devolucao.data_devolucao >= datetime.combine(data_inicio, datetime.min.time()),
                        Devolucao.data_devolucao <= datetime.combine(data_fim, datetime.max.time())
                    )
                retornos = query_retornos.all()

                print(f"🔍 FILTRO APLICADO:")
                print(f"   Período: {data_inicio} a {data_fim}" if apenas_periodo else "   Todos os dados")
                print(f"   Requisições encontradas: {len(requisicoes)}")
                print(f"   Entradas encontradas: {len(entradas)}")
                print(f"   Retornos encontrados: {len(retornos)}")

                # Adicionar requisições
                for requisicao in requisicoes:
                    self.add_table_row(
                        requisicao.ordem_servico,
                        "Requisição",
                        requisicao.produto_nome,
                        requisicao.quantidade,
                        requisicao.data_requisicao,
                        self.obter_nome_por_username(session, requisicao.nome_usuario),
                        requisicao.local_retirada
                    )

                # Adicionar entradas
                for entrada in entradas:
                    produto_nome = "Produto não encontrado"
                    if entrada.produto:
                        produto_nome = entrada.produto.nome
                    else:
                        try:
                            produto = session.query(Material).filter_by(id=entrada.produto_id).first()
                            if produto:
                                produto_nome = produto.nome
                        except:
                            produto_nome = f"Produto ID: {entrada.produto_id}"

                    self.add_table_row(
                        entrada.numero_documento if hasattr(entrada, 'numero_documento') else "",
                        "Entrada",
                        produto_nome,
                        entrada.quantidade,
                        entrada.data_entrada,
                        "Sistema",
                        ""
                    )

                # Adicionar retornos
                for retorno in retornos:
                    # Obter o nome do usuário que fez o retorno
                    usuario_retorno = retorno.usuario_fechou if retorno.usuario_fechou else "Sistema"
                    
                    # Se o usuario_fechou contém apenas username, tentar converter para nome completo
                    if usuario_retorno and usuario_retorno != "Sistema":
                        nome_completo_retorno = self.obter_nome_por_username(session, usuario_retorno)
                        usuario_retorno = nome_completo_retorno
                    
                    self.add_table_row(
                        retorno.ordem_servico,
                        "Retorno",
                        retorno.produto_nome,
                        retorno.quantidade,
                        retorno.data_devolucao,
                        usuario_retorno,  # ← CORREÇÃO: usar o usuário que fez o retorno
                        ""
                    )

            # ATUALIZAR STATUS APÓS O WITH
            self.atualizar_contadores()
            if hasattr(self, 'label_ultima_atualizacao'):
                self.label_ultima_atualizacao.setText(f"Última atualização: {datetime.now().strftime('%H:%M:%S')}")

            if apenas_periodo:
                self.atualizar_status(f"Movimentações do período {data_inicio} a {data_fim} carregadas")
                print(f"✅ Carregadas {self.tabela_movimentacoes.rowCount()} movimentações do período")
            else:
                self.atualizar_status("Movimentações carregadas com sucesso")
                print(f"✅ Carregadas {self.tabela_movimentacoes.rowCount()} movimentações totais")

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao carregar movimentações: {e}")
            self.atualizar_status("Erro ao carregar movimentações")
            print(f"❌ Erro ao carregar movimentações: {e}")

    def add_table_row(self, ordem_servico, tipo, produto, quantidade, data, usuario, local_retirada=None):
        """Adiciona uma linha na tabela de movimentações - COM CORES"""
        row_position = self.tabela_movimentacoes.rowCount()
        self.tabela_movimentacoes.insertRow(row_position)

        items = [
            QTableWidgetItem(str(ordem_servico)),
            QTableWidgetItem(str(tipo)),
            QTableWidgetItem(str(produto) if produto else "Desconhecido"),
            QTableWidgetItem(str(quantidade)),
            QTableWidgetItem(data.strftime('%d/%m/%Y %H:%M:%S') if isinstance(data, datetime) else str(data)),
            QTableWidgetItem(str(usuario)),
            QTableWidgetItem(str(local_retirada) if local_retirada else "")
        ]

        # Definir cores baseadas no tipo
        cor = None
        if tipo == "Entrada":
            cor = QColor(46, 204, 113, 30)  # Verde claro
        elif tipo == "Requisição":
            cor = QColor(52, 152, 219, 30)  # Azul claro
        elif tipo == "Retorno":
            cor = QColor(241, 196, 15, 30)  # Amarelo claro

        for col, item in enumerate(items):
            if cor:
                item.setBackground(cor)
            self.tabela_movimentacoes.setItem(row_position, col, item)

    def fazer_backup(self):
        """Faz backup dos dados da tabela"""
        try:
            if self.tabela_movimentacoes.rowCount() == 0:
                QMessageBox.warning(self, "Aviso", "Nenhum dado para fazer backup.")
                return

            options = QFileDialog.Options()
            file_name, _ = QFileDialog.getSaveFileName(
                self, "Salvar Backup",
                f"backup_movimentacoes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                "CSV Files (*.csv)",
                options=options
            )

            if file_name:
                with open(file_name, 'w', encoding='utf-8-sig') as file:
                    # Escrever cabeçalhos
                    headers = []
                    for col in range(self.tabela_movimentacoes.columnCount()):
                        header_item = self.tabela_movimentacoes.horizontalHeaderItem(col)
                        headers.append(header_item.text() if header_item else f"Coluna_{col}")
                    file.write(','.join(headers) + '\n')

                    # Escrever dados
                    for row in range(self.tabela_movimentacoes.rowCount()):
                        line = []
                        for col in range(self.tabela_movimentacoes.columnCount()):
                            item = self.tabela_movimentacoes.item(row, col)
                            text = item.text() if item else ""
                            # Escapar vírgulas
                            if ',' in text:
                                text = f'"{text}"'
                            line.append(text)
                        file.write(','.join(line) + '\n')

                QMessageBox.information(self, "Sucesso", "Backup realizado com sucesso!")
                self.atualizar_status(f"Backup salvo em: {file_name}")

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao fazer backup: {e}")
            self.atualizar_status("Erro no backup")