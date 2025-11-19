from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QTableWidget, QTableWidgetItem, QPushButton,
                             QHeaderView, QFileDialog, QTextEdit, QSplitter, 
                             QMessageBox, QLineEdit, QComboBox, QDateEdit,
                             QGroupBox, QFormLayout)
from PyQt5.QtCore import Qt, QDate, QTimer
from PyQt5.QtGui import QColor, QFont
from banco_de_dados import EntradaProduto, Material, Usuario, Fornecedor
from database_config import session_scope
from telas.tela_base import TelaBaseComESC
import csv
import unicodedata


def normalizar_texto(texto):
    """Remove acentos e converte para minúsculo para comparação insensível a acentos"""
    if not texto:
        return ""
    texto_sem_acento = unicodedata.normalize('NFD', texto)
    texto_sem_acento = ''.join(char for char in texto_sem_acento if unicodedata.category(char) != 'Mn')
    return texto_sem_acento.lower()


class TelaPesquisaNF(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.pesquisar_nf)
        
        self.todas_entradas = []
        self.init_ui()
        self.setWindowTitle('Pesquisa por Nota Fiscal')
        self.showMaximized()
        self.carregar_cache_entradas()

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
            QLineEdit, QComboBox, QDateEdit {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                padding: 8px;
                font-size: 13px;
                color: #37474f;
                min-height: 20px;
            }
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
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
            QGroupBox {
                background-color: rgba(255, 255, 255, 0.6);
                border: 2px solid #90a4ae;
                border-radius: 8px;
                margin-top: 10px;
                font-weight: bold;
                color: #37474f;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                background-color: rgba(255, 255, 255, 0.8);
                border-radius: 4px;
            }
        """)

        # Título
        title_label = QLabel("Pesquisa por Nota Fiscal")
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

        # Área de filtros
        filtros_group = QGroupBox("Filtros de Pesquisa")
        filtros_layout = QFormLayout()

        # Campo de pesquisa por NF
        self.search_nf_input = QLineEdit()
        self.search_nf_input.setPlaceholderText("Digite o número da NF...")
        self.search_nf_input.textChanged.connect(self.iniciar_pesquisa_dinamica)
        filtros_layout.addRow("Número da NF:", self.search_nf_input)

        # Campo de pesquisa por fornecedor
        self.search_fornecedor_input = QLineEdit()
        self.search_fornecedor_input.setPlaceholderText("Digite o nome do fornecedor...")
        self.search_fornecedor_input.textChanged.connect(self.iniciar_pesquisa_dinamica)
        filtros_layout.addRow("Fornecedor:", self.search_fornecedor_input)

        # Campo de pesquisa por material
        self.search_material_input = QLineEdit()
        self.search_material_input.setPlaceholderText("Digite o nome do material...")
        self.search_material_input.textChanged.connect(self.iniciar_pesquisa_dinamica)
        filtros_layout.addRow("Material:", self.search_material_input)

        # Botões de ação na área de filtros
        botoes_filtro_layout = QHBoxLayout()
        
        self.search_button = QPushButton('Pesquisar')
        self.search_button.clicked.connect(self.pesquisar_nf)
        
        self.clear_button = QPushButton('Limpar Filtros')
        self.clear_button.clicked.connect(self.limpar_filtros)
        
        botoes_filtro_layout.addWidget(self.search_button)
        botoes_filtro_layout.addWidget(self.clear_button)
        botoes_filtro_layout.addStretch()
        
        filtros_layout.addRow("", botoes_filtro_layout)
        
        filtros_group.setLayout(filtros_layout)
        main_layout.addWidget(filtros_group)

        # Splitter para dividir tabela e resumo
        splitter = QSplitter(Qt.Vertical)

        # Tabela de resultados
        self.resultados_table = QTableWidget()
        self.resultados_table.setColumnCount(8)
        self.resultados_table.setHorizontalHeaderLabels([
            'Data/Hora Entrada', 'Nº NF', 'Fornecedor', 'Material', 'Quantidade',
            'Usuário', 'Nº Documento', 'Observações'
        ])

        # Configurar colunas
        header = self.resultados_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # Data
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # NF
        header.setSectionResizeMode(2, QHeaderView.Interactive)       # Fornecedor
        header.setSectionResizeMode(3, QHeaderView.Interactive)       # Material
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Quantidade
        header.setSectionResizeMode(5, QHeaderView.Interactive)       # Usuário
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)  # Nº Doc
        header.setSectionResizeMode(7, QHeaderView.Interactive)       # Observações

        self.resultados_table.setColumnWidth(2, 200)  # Fornecedor
        self.resultados_table.setColumnWidth(3, 250)  # Material
        self.resultados_table.setColumnWidth(5, 150)  # Usuário
        self.resultados_table.setColumnWidth(7, 200)  # Observações

        self.resultados_table.setAlternatingRowColors(True)
        self.resultados_table.setSelectionBehavior(QTableWidget.SelectRows)

        splitter.addWidget(self.resultados_table)

        # Área de resumo
        self.resumo_text = QTextEdit()
        self.resumo_text.setMaximumHeight(120)
        self.resumo_text.setReadOnly(True)
        splitter.addWidget(self.resumo_text)

        splitter.setSizes([400, 120])
        main_layout.addWidget(splitter)

        # Botões principais
        button_layout = QHBoxLayout()

        self.export_button = QPushButton('Exportar CSV')
        self.export_button.clicked.connect(self.exportar_resultados)

        self.refresh_button = QPushButton('Atualizar')
        self.refresh_button.clicked.connect(self.carregar_cache_entradas)

        self.close_button = QPushButton('Fechar')
        self.close_button.clicked.connect(self.close)

        button_layout.addWidget(self.export_button)
        button_layout.addWidget(self.refresh_button)
        button_layout.addStretch()
        button_layout.addWidget(self.close_button)

        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

    def extrair_fornecedor_do_documento(self, numero_documento, tipo_documento):
        """Extrai informações do fornecedor baseado no número do documento"""
        fornecedor_nome = 'N/A'
        
        if tipo_documento == "Fornecedor" and numero_documento:
            # Se o documento for do tipo "Fornecedor", extrair o nome do fornecedor
            if " - NF:" in numero_documento:
                fornecedor_nome = numero_documento.split(" - NF:")[0]
            else:
                fornecedor_nome = numero_documento
        
        return fornecedor_nome

    def buscar_fornecedor_por_nf(self, session, numero_nf):
        """Busca fornecedor pela NF na tabela de fornecedores"""
        if not numero_nf:
            return None
            
        try:
            # Buscar na tabela EntradaProduto por entradas com essa NF
            entradas_com_nf = session.query(EntradaProduto).filter(
                EntradaProduto.numero_nf == numero_nf
            ).all()
            
            for entrada in entradas_com_nf:
                fornecedor_extraido = self.extrair_fornecedor_do_documento(
                    entrada.numero_documento, 
                    entrada.tipo_documento
                )
                if fornecedor_extraido != 'N/A':
                    return fornecedor_extraido
            
            return None
        except Exception as e:
            print(f"Erro ao buscar fornecedor por NF: {e}")
            return None

    def carregar_cache_entradas(self):
        """Carrega todas as entradas de material no cache para pesquisa"""
        try:
            with session_scope() as session:
                entradas_orm = session.query(EntradaProduto).order_by(EntradaProduto.data_entrada.desc()).all()
                
                self.todas_entradas = []
                fornecedores_cache = {}  # Cache para evitar buscas repetidas
                
                for entrada in entradas_orm:
                    # Buscar informações do material
                    material = session.query(Material).filter_by(id=entrada.produto_id).first()
                    
                    # MELHORADO: Estratégia mais robusta para encontrar fornecedor
                    fornecedor_nome = 'N/A'
                    
                    # 1. Verificar se existe campo fornecedor direto na entrada
                    if hasattr(entrada, 'fornecedor_nome') and entrada.fornecedor_nome:
                        fornecedor_nome = entrada.fornecedor_nome
                    elif hasattr(entrada, 'fornecedor') and entrada.fornecedor:
                        fornecedor_nome = entrada.fornecedor
                    
                    # 2. Extrair do número do documento se for tipo "Fornecedor"
                    elif entrada.tipo_documento == "Fornecedor" and entrada.numero_documento:
                        fornecedor_nome = self.extrair_fornecedor_do_documento(
                            entrada.numero_documento, 
                            entrada.tipo_documento
                        )
                    
                    # 3. Buscar na tabela de fornecedores se tiver número de NF
                    elif hasattr(entrada, 'numero_nf') and entrada.numero_nf:
                        nf_key = entrada.numero_nf
                        if nf_key in fornecedores_cache:
                            fornecedor_nome = fornecedores_cache[nf_key]
                        else:
                            fornecedor_encontrado = self.buscar_fornecedor_por_nf(session, entrada.numero_nf)
                            if fornecedor_encontrado:
                                fornecedor_nome = fornecedor_encontrado
                                fornecedores_cache[nf_key] = fornecedor_nome
                    
                    # 4. Se ainda não encontrou, tentar buscar por CNPJ/nome no documento
                    if fornecedor_nome == 'N/A' and entrada.numero_documento:
                        # Tentar buscar fornecedor na tabela pelo documento
                        try:
                            doc_limpo = entrada.numero_documento.replace('-', '').replace('.', '').replace('/', '')
                            fornecedor_db = session.query(Fornecedor).filter(
                                (Fornecedor.cnpj.like(f'%{doc_limpo}%')) |
                                (Fornecedor.nome.ilike(f'%{entrada.numero_documento}%'))
                            ).first()
                            
                            if fornecedor_db:
                                fornecedor_nome = fornecedor_db.nome
                        except Exception as e:
                            print(f"Erro ao buscar fornecedor por documento: {e}")
                    
                    # Buscar informações do usuário
                    usuario_entrada = 'Sistema'
                    campos_usuario_possiveis = [
                        'usuario', 'usuario_criacao', 'criado_por', 'responsavel', 
                        'nome_usuario', 'user_id', 'usuario_id', 'created_by',
                        'user', 'login', 'username', 'autor', 'operador'
                    ]
                    
                    for campo_usuario in campos_usuario_possiveis:
                        if hasattr(entrada, campo_usuario):
                            valor_campo = getattr(entrada, campo_usuario)
                            if valor_campo:
                                # Buscar o usuário na tabela de usuários
                                usuario = session.query(Usuario).filter_by(username=valor_campo).first()
                                if usuario:
                                    usuario_entrada = f"{usuario.nome} ({valor_campo})"
                                else:
                                    usuario_entrada = valor_campo
                                break
                    
                    entrada_dict = {
                        'id': entrada.id,
                        'data_entrada': entrada.data_entrada,
                        'numero_nf': entrada.numero_nf if hasattr(entrada, 'numero_nf') and entrada.numero_nf else '',
                        'numero_documento': entrada.numero_documento if hasattr(entrada, 'numero_documento') and entrada.numero_documento else '',
                        'fornecedor_nome': fornecedor_nome,
                        'material_nome': material.nome if material else 'Material não encontrado',
                        'material_id': entrada.produto_id,
                        'quantidade': entrada.quantidade,
                        'usuario': usuario_entrada,
                        'observacao': entrada.observacao if hasattr(entrada, 'observacao') and entrada.observacao else '',
                        'tipo_documento': entrada.tipo_documento if hasattr(entrada, 'tipo_documento') else 'N/A'
                    }
                    self.todas_entradas.append(entrada_dict)
                
                # Log para debug
                print(f"DEBUG: Carregadas {len(self.todas_entradas)} entradas")
                fornecedores_encontrados = [e for e in self.todas_entradas if e['fornecedor_nome'] != 'N/A']
                print(f"DEBUG: {len(fornecedores_encontrados)} entradas com fornecedor identificado")
                
                # Atualizar tabela com todos os dados inicialmente
                self.preencher_tabela(self.todas_entradas)
                self.gerar_resumo_total()
                
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao carregar dados: {str(e)}')
            print(f"Erro completo: {e}")
            import traceback
            print(traceback.format_exc())
            self.todas_entradas = []

    def iniciar_pesquisa_dinamica(self):
        """Inicia o timer para pesquisa dinâmica"""
        self.search_timer.stop()
        self.search_timer.start(300)  # 300ms de delay

    def limpar_filtros(self):
        """Limpa todos os filtros de pesquisa"""
        self.search_nf_input.clear()
        self.search_fornecedor_input.clear()
        self.search_material_input.clear()
        self.pesquisar_nf()

    def filtrar_entradas(self):
        """Filtra as entradas baseado nos critérios de pesquisa"""
        nf_termo = normalizar_texto(self.search_nf_input.text().strip())
        fornecedor_termo = normalizar_texto(self.search_fornecedor_input.text().strip())
        material_termo = normalizar_texto(self.search_material_input.text().strip())
        
        entradas_filtradas = []
        
        for entrada in self.todas_entradas:
            # Filtro por NF
            if nf_termo and nf_termo not in normalizar_texto(entrada['numero_nf']):
                continue
                
            # Filtro por fornecedor
            if fornecedor_termo and fornecedor_termo not in normalizar_texto(entrada['fornecedor_nome']):
                continue
                
            # Filtro por material
            if material_termo and material_termo not in normalizar_texto(entrada['material_nome']):
                continue
                
            entradas_filtradas.append(entrada)
        
        return entradas_filtradas

    def pesquisar_nf(self):
        """Executa a pesquisa e atualiza a tabela"""
        try:
            # Se não há filtros, mostra todos os dados
            if (not self.search_nf_input.text().strip() and 
                not self.search_fornecedor_input.text().strip() and 
                not self.search_material_input.text().strip()):
                entradas_filtradas = self.todas_entradas
            else:
                entradas_filtradas = self.filtrar_entradas()
            
            self.preencher_tabela(entradas_filtradas)
            self.gerar_resumo(entradas_filtradas)
            
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro durante a pesquisa: {str(e)}')

    def preencher_tabela(self, entradas):
        """Preenche a tabela com os resultados"""
        self.resultados_table.setRowCount(len(entradas))
        
        for row, entrada in enumerate(entradas):
            # Data/Hora de entrada
            item_data = QTableWidgetItem(entrada['data_entrada'].strftime('%d/%m/%Y %H:%M:%S'))
            item_data.setTextAlignment(Qt.AlignCenter)
            self.resultados_table.setItem(row, 0, item_data)
            
            # Número da NF
            item_nf = QTableWidgetItem(entrada['numero_nf'])
            item_nf.setTextAlignment(Qt.AlignCenter)
            if entrada['numero_nf']:
                item_nf.setBackground(QColor(235, 255, 235))  # Verde claro para NFs preenchidas
            self.resultados_table.setItem(row, 1, item_nf)
            
            # Fornecedor - MELHORADO
            item_fornecedor = QTableWidgetItem(entrada['fornecedor_nome'])
            if entrada['fornecedor_nome'] != 'N/A':
                item_fornecedor.setBackground(QColor(240, 248, 255))  # Azul claro para fornecedores identificados
            else:
                item_fornecedor.setBackground(QColor(255, 245, 245))  # Rosa claro para não identificados
            self.resultados_table.setItem(row, 2, item_fornecedor)
            
            # Material
            self.resultados_table.setItem(row, 3, QTableWidgetItem(entrada['material_nome']))
            
            # Quantidade
            item_qtd = QTableWidgetItem(f"{entrada['quantidade']:.2f}")
            item_qtd.setTextAlignment(Qt.AlignCenter)
            self.resultados_table.setItem(row, 4, item_qtd)
            
            # Usuário que fez a entrada
            item_usuario = QTableWidgetItem(entrada['usuario'])
            item_usuario.setTextAlignment(Qt.AlignCenter)
            # Destacar quando há nome completo do usuário
            if '(' in entrada['usuario'] and ')' in entrada['usuario']:
                item_usuario.setBackground(QColor(235, 245, 255))  # Azul claro
            self.resultados_table.setItem(row, 5, item_usuario)
            
            # Número do documento
            item_doc = QTableWidgetItem(entrada['numero_documento'])
            item_doc.setTextAlignment(Qt.AlignCenter)
            self.resultados_table.setItem(row, 6, item_doc)
            
            # Observações
            self.resultados_table.setItem(row, 7, QTableWidgetItem(entrada['observacao']))

    def gerar_resumo(self, entradas):
        """Gera resumo dos resultados filtrados"""
        if not entradas:
            self.resumo_text.setPlainText("Nenhum resultado encontrado para os filtros aplicados.")
            return
            
        total_entradas = len(entradas)
        total_quantidade = sum(entrada['quantidade'] for entrada in entradas)
        
        # Contar NFs únicas
        nfs_unicas = set(entrada['numero_nf'] for entrada in entradas if entrada['numero_nf'])
        total_nfs = len(nfs_unicas)
        
        # Fornecedores únicos
        fornecedores_unicos = set(entrada['fornecedor_nome'] for entrada in entradas if entrada['fornecedor_nome'] != 'N/A')
        total_fornecedores = len(fornecedores_unicos)
        
        # Entradas com fornecedor identificado
        entradas_com_fornecedor = len([e for e in entradas if e['fornecedor_nome'] != 'N/A'])
        
        # Usuários únicos
        usuarios_unicos = set(entrada['usuario'] for entrada in entradas if entrada['usuario'] != 'N/A')
        total_usuarios = len(usuarios_unicos)
        
        # Período dos resultados
        if entradas:
            data_mais_antiga = min(entrada['data_entrada'] for entrada in entradas)
            data_mais_recente = max(entrada['data_entrada'] for entrada in entradas)
            periodo = f"{data_mais_antiga.strftime('%d/%m/%Y')} a {data_mais_recente.strftime('%d/%m/%Y')}"
        else:
            periodo = "N/A"
        
        resumo = f"""📋 RESUMO DOS RESULTADOS:

• Total de Entradas: {total_entradas}
• Entradas com Fornecedor Identificado: {entradas_com_fornecedor}
• Notas Fiscais Únicas: {total_nfs}
• Fornecedores Únicos: {total_fornecedores}
• Usuários que fizeram entradas: {total_usuarios}
• Quantidade Total: {total_quantidade:.2f}
• Período: {periodo}"""
        
        self.resumo_text.setPlainText(resumo)

    def gerar_resumo_total(self):
        """Gera resumo total quando não há filtros"""
        if not self.todas_entradas:
            self.resumo_text.setPlainText("Nenhuma entrada de material encontrada.")
            return
            
        total_entradas = len(self.todas_entradas)
        nfs_com_numero = [e for e in self.todas_entradas if e['numero_nf']]
        total_com_nf = len(nfs_com_numero)
        
        # Entradas com fornecedor identificado
        entradas_com_fornecedor = len([e for e in self.todas_entradas if e['fornecedor_nome'] != 'N/A'])
        
        # Usuários únicos que fizeram entradas
        usuarios_unicos = set(e['usuario'] for e in self.todas_entradas if e['usuario'] != 'N/A')
        total_usuarios = len(usuarios_unicos)
        
        resumo = f"""📊 RESUMO GERAL:

• Total de Entradas Cadastradas: {total_entradas}
• Entradas com Nº NF: {total_com_nf}
• Entradas sem Nº NF: {total_entradas - total_com_nf}
• Entradas com Fornecedor Identificado: {entradas_com_fornecedor}
• Entradas sem Fornecedor: {total_entradas - entradas_com_fornecedor}
• Usuários que fizeram entradas: {total_usuarios}

💡 Use os filtros acima para refinar sua pesquisa."""
        
        self.resumo_text.setPlainText(resumo)

    def exportar_resultados(self):
        """Exporta os resultados atuais para CSV"""
        try:
            if self.resultados_table.rowCount() == 0:
                QMessageBox.warning(self, 'Aviso', 'Não há resultados para exportar.')
                return
                
            filename = f"pesquisa_nf_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            filepath, _ = QFileDialog.getSaveFileName(
                self,
                "Exportar Resultados",
                filename,
                "CSV Files (*.csv);;All Files (*)"
            )
            
            if filepath:
                with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    
                    # Cabeçalho
                    headers = []
                    for col in range(self.resultados_table.columnCount()):
                        headers.append(self.resultados_table.horizontalHeaderItem(col).text())
                    writer.writerow(headers)
                    
                    # Dados
                    for row in range(self.resultados_table.rowCount()):
                        row_data = []
                        for col in range(self.resultados_table.columnCount()):
                            item = self.resultados_table.item(row, col)
                            row_data.append(item.text() if item else "")
                        writer.writerow(row_data)
                
                QMessageBox.information(
                    self,
                    'Sucesso',
                    f'Resultados exportados com sucesso!\nSalvo em: {filepath}'
                )
                
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao exportar: {str(e)}')