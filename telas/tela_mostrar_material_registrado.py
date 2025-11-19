import csv
import unicodedata
from datetime import datetime

from PyQt5.QtWidgets import (QWidget, QTableView, QVBoxLayout, QPushButton, QMessageBox, QHBoxLayout, QLabel, QLineEdit,
                             QComboBox, QHeaderView, QFileDialog)
from PyQt5.QtCore import Qt, QAbstractTableModel, QModelIndex, QTimer
from banco_de_dados import Material
from database_config import session_scope
from sessao_usuario import SessaoUsuario
from telas.tela_base import TelaBaseComESC
from telas.material_table_model import MaterialTableModel
from telas.tela_inativos import TelaMostrarMateriaisInativos

from PyQt5.QtCore import Qt, QAbstractTableModel, QModelIndex


def normalizar_texto(texto):
    """
    Remove acentos e converte para minúsculo para comparação insensível a acentos
    """
    if not texto:
        return ""
    # Remove acentos usando unicodedata
    texto_sem_acento = unicodedata.normalize('NFD', texto)
    texto_sem_acento = ''.join(char for char in texto_sem_acento if unicodedata.category(char) != 'Mn')
    return texto_sem_acento.lower()


class MaterialTableModel(QAbstractTableModel):
    def __init__(self, materials, parent=None):
        super().__init__(parent)
        self.materials = materials or []  # Garante que nunca será None

    def rowCount(self, parent=QModelIndex()):
        if parent.isValid():
            return 0
        return len(self.materials)

    def columnCount(self, parent=QModelIndex()):
        return 6  # ID, Nome, Descrição, Tipo, Unidade de Medida, Status

    def data(self, index, role):
        if not index.isValid():
            return None

        if role == Qt.DisplayRole or role == Qt.EditRole:  # Adicionar EditRole
            material = self.materials[index.row()]
            column = index.column()

            if column == 0:
                return str(material['id'])
            elif column == 1:
                return material['nome']
            elif column == 2:
                return material['descricao']
            elif column == 3:
                return material['tipo']
            elif column == 4:
                return material['unidade_medida']
            elif column == 5:
                return "Ativo" if material['ativo'] else "Inativo"

        return None

    def flags(self, index):
        """Define quais células são editáveis"""
        if not index.isValid():
            return Qt.NoItemFlags

        # Permitir edição nas colunas Nome (coluna 1) e Descrição (coluna 2)
        if index.column() in [1, 2]:
            return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

        return Qt.ItemIsEnabled | Qt.ItemIsSelectable

    def setData(self, index, value, role):
        """Permite modificar dados na tabela"""
        if not index.isValid() or role != Qt.EditRole:
            return False

        if index.column() == 1:  # Coluna Nome
            # Validar se o novo nome não está vazio
            novo_nome = str(value).strip()
            if not novo_nome:
                return False

            # Atualizar o cache local
            self.materials[index.row()]['nome'] = novo_nome
            self.dataChanged.emit(index, index)
            return True
            
        elif index.column() == 2:  # Coluna Descrição/Localização
            # Permitir descrição vazia (opcional)
            nova_descricao = str(value).strip()
            
            # Atualizar o cache local
            self.materials[index.row()]['descricao'] = nova_descricao
            self.dataChanged.emit(index, index)
            return True

        return False

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            headers = ['ID', 'Nome', 'Descrição/Localização', 'Tipo', 'Unidade de Medida', 'Status']
            return headers[section]
        return None

    def removeRow(self, row, parent=QModelIndex()):
        self.beginRemoveRows(parent, row, row)
        del self.materials[row]
        self.endRemoveRows()
        return True

    def update_data(self, materials):
        self.beginResetModel()
        self.materials = materials or []
        self.endResetModel()


class TelaMostrarMateriais(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        # Timer para pesquisa dinâmica
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)  # Executa apenas uma vez
        self.search_timer.timeout.connect(self.pesquisar_material)

        # Cache de todos os materiais para pesquisa mais rápida
        self.todos_materiais = []

        self.init_ui()
        self.showMaximized()
        self.tela_inativos = None

        # Carregar todos os materiais no cache
        self.carregar_cache_materiais()

    def carregar_cache_materiais(self):
        """Carrega todos os materiais ativos no cache para pesquisa mais rápida"""
        try:
            with session_scope() as session:
                materiais_orm = session.query(Material) \
                    .filter(Material.ativo == True) \
                    .order_by(Material.id.asc()) \
                    .all()

                # Converter para dicionários para evitar problemas de sessão
                self.todos_materiais = [
                    {
                        'id': m.id,
                        'nome': m.nome,
                        'descricao': m.descricao,
                        'tipo': m.tipo,
                        'unidade_medida': m.unidade_medida,
                        'ativo': m.ativo
                    } for m in materiais_orm
                ]
        except Exception as e:
            print(f"Erro ao carregar cache de materiais: {str(e)}")
            self.todos_materiais = []

    def init_ui(self):
        layout = QVBoxLayout()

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
            QTableView {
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
            QComboBox {
                background-color: #eceff1;
                border: 1px solid #90a4ae;
                border-radius: 6px;
                padding: 6px;
                min-width: 6em;
                color: #37474f;
            }
            QComboBox:hover {
                background-color: #cfd8dc;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 20px;
                border-left-width: 1px;
                border-left-color: #90a4ae;
                border-left-style: solid;
                border-top-right-radius: 3px;
                border-bottom-right-radius: 3px;
            }
        """)

        search_layout = QHBoxLayout()
        self.search_label = QLabel('Pesquisar:')
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Digite para pesquisar (ID, nome ou descrição)...")

        # Conectar eventos para pesquisa dinâmica
        self.search_input.textChanged.connect(self.iniciar_pesquisa_dinamica)
        self.search_input.returnPressed.connect(self.pesquisar_material)

        self.search_button = QPushButton('Buscar')
        self.search_button.clicked.connect(self.pesquisar_material)

        self.tipo_bem_combo = QComboBox()
        self.tipo_bem_combo.addItems(['Todos', 'Bem de Consumo', 'Bem Permanente'])
        self.tipo_bem_combo.currentTextChanged.connect(self.iniciar_pesquisa_dinamica)

        # Botão para limpar pesquisa
        self.clear_search_button = QPushButton('Limpar')
        self.clear_search_button.clicked.connect(self.limpar_pesquisa)

        search_layout.addWidget(self.search_label)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.tipo_bem_combo)
        search_layout.addWidget(self.search_button)
        search_layout.addWidget(self.clear_search_button)

        layout.addLayout(search_layout)

        self.table_view = QTableView()

        # Carregar dados iniciais
        self.atualizar_tabela_inicial()

        # self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        # table_view.horizontalHeader().setSectionResizeMode(True)
        self.table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID
        header = self.table_view.horizontalHeader()

        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID
        header.setSectionResizeMode(1, QHeaderView.Interactive)  # Nome
        header.setSectionResizeMode(2, QHeaderView.Interactive)  # Descrição/Localização
        header.setSectionResizeMode(3, QHeaderView.Interactive)  # Tipo
        header.setSectionResizeMode(4, QHeaderView.Interactive)  # Unidade de Medida
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Status

        self.table_view.setColumnWidth(0, 60)  # ID - pequeno
        self.table_view.setColumnWidth(1, 200)  # Nome - médio
        self.table_view.setColumnWidth(2, 350)  # Descrição/Localização - maior para acomodar informações de localização
        self.table_view.setColumnWidth(3, 150)  # Tipo - médio
        self.table_view.setColumnWidth(4, 150)  # Unidade de Medida - médio
        self.table_view.setColumnWidth(5, 80)  # Status - pequeno

        layout.addWidget(self.table_view)

        info_label = QLabel('💡 Dica: Clique duas vezes no nome ou na descrição de um material para editá-los')
        info_label.setStyleSheet("""
            color: #546e7a;
            font-style: italic;
            padding: 5px;
            background-color: rgba(255, 255, 255, 0.3);
            border-radius: 3px;
        """)
        layout.addWidget(info_label)

        botoes_layout = QHBoxLayout()

        self.delete_button = QPushButton('Excluir')
        self.delete_button.clicked.connect(self.excluir_material)
        botoes_layout.addWidget(self.delete_button)

        self.show_inactive_button = QPushButton('Mostrar Inativos')
        self.show_inactive_button.clicked.connect(self.mostrar_inativos)
        botoes_layout.addWidget(self.show_inactive_button)

        self.historico_button = QPushButton('Histórico')
        self.historico_button.clicked.connect(self.mostrar_historico)
        botoes_layout.addWidget(self.historico_button)

        if not (SessaoUsuario.is_admin() or SessaoUsuario.is_supervisor()):
            self.delete_button.setEnabled(False)
            self.delete_button.setToolTip("Apenas administradores e supervisores podem excluir materiais")
            self.show_inactive_button.setEnabled(False)
            self.show_inactive_button.setToolTip("Apenas administradores e supervisores podem ver materiais inativos")

        self.backup_button = QPushButton('Backup CSV')
        self.backup_button.clicked.connect(self.fazer_backup)
        botoes_layout.addWidget(self.backup_button)

        self.close_button = QPushButton('Fechar')
        self.close_button.clicked.connect(self.close)
        botoes_layout.addWidget(self.close_button)

        layout.addLayout(botoes_layout)

        self.setLayout(layout)
        self.setWindowTitle('Materiais Registrados')
        self.setGeometry(100, 100, 800, 600)

    def mostrar_historico(self):
        """Mostra o histórico de movimentações do material selecionado"""
        index = self.table_view.currentIndex()
        if not index.isValid():
            QMessageBox.warning(self, 'Erro', 'Selecione um material para ver o histórico.')
            return

        material_dict = self.model.materials[index.row()]
        material_id = material_dict['id']
        material_nome = material_dict['nome']

        try:
            from telas.tela_historico_material import TelaHistoricoMaterial
            self.tela_historico = TelaHistoricoMaterial(material_id, material_nome)
            self.tela_historico.show()
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao abrir histórico: {str(e)}')

    def atualizar_tabela_inicial(self):
        """Carrega dados iniciais na tabela"""
        try:
            with session_scope() as session:
                self.materials = session.query(Material) \
                    .filter(Material.ativo == True) \
                    .order_by(Material.id.asc()) \
                    .all()

                # Criar uma lista de dicionários com os dados dos materiais
                self.material_data = [
                    {
                        'id': m.id,
                        'nome': m.nome,
                        'descricao': m.descricao,
                        'tipo': m.tipo,
                        'unidade_medida': m.unidade_medida,
                        'ativo': m.ativo
                    } for m in self.materials
                ]

            # Criar e configurar o modelo
            self.model = MaterialTableModel(self.material_data)
            self.table_view.setModel(self.model)

            # Conectar sinal de mudança de dados APÓS configurar o modelo
            self.model.dataChanged.connect(self.on_material_data_changed)
            
            # Limpar seleção para evitar warnings
            self.table_view.clearSelection()

        except Exception as e:
            print(f"Erro ao carregar dados iniciais: {str(e)}")
            QMessageBox.critical(self, 'Erro', f'Erro ao carregar dados: {str(e)}')

    def on_material_data_changed(self, top_left, bottom_right):
        """Trata mudanças nos dados da tabela"""
        try:
            row = top_left.row()
            column = top_left.column()

            material_id = self.model.materials[row]['id']
            
            if column == 1:  # Coluna Nome foi alterada
                novo_nome = self.model.materials[row]['nome']

                # Confirmar a mudança
                reply = QMessageBox.question(
                    self,
                    'Confirmar Alteração',
                    f'Deseja alterar o nome do material ID {material_id} para "{novo_nome}"?\n\n'
                    f'ATENÇÃO: Esta alteração será refletida em todas as operações que utilizaram este material.',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )

                if reply == QMessageBox.Yes:
                    self.atualizar_nome_material(material_id, novo_nome)
                else:
                    # Reverter a mudança se o usuário cancelar
                    self.pesquisar_material()  # Recarrega os dados originais
                    
            elif column == 2:  # Coluna Descrição/Localização foi alterada
                nova_descricao = self.model.materials[row]['descricao']

                # Confirmar a mudança
                reply = QMessageBox.question(
                    self,
                    'Confirmar Alteração',
                    f'Deseja alterar a descrição/localização do material ID {material_id}?\n\n'
                    f'Nova descrição: "{nova_descricao}"',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes  # Default é Yes para descrição (menos crítico que nome)
                )

                if reply == QMessageBox.Yes:
                    self.atualizar_descricao_material(material_id, nova_descricao)
                else:
                    # Reverter a mudança se o usuário cancelar
                    self.pesquisar_material()  # Recarrega os dados originais

        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao processar alteração: {str(e)}')
            self.pesquisar_material()  # Recarrega em caso de erro

    def atualizar_nome_material(self, material_id, novo_nome):
        """Atualiza o nome do material no banco de dados e em todas as tabelas relacionadas"""
        try:
            with session_scope() as session:
                # Buscar o material na sessão atual
                material = session.query(Material).filter_by(id=material_id).first()
                if not material:
                    raise Exception(f"Material ID {material_id} não encontrado")

                # Guardar o nome anterior antes da alteração
                nome_anterior = material.nome
                material.nome = novo_nome

                # Atualizar na tabela requisicoes
                from banco_de_dados import Requisicao
                requisicoes = session.query(Requisicao).filter_by(produto_id=material_id).all()
                for req in requisicoes:
                    req.produto_nome = novo_nome

                # Atualizar na tabela devolucoes
                from banco_de_dados import Devolucao
                devolucoes = session.query(Devolucao).filter_by(produto_id=material_id).all()
                for dev in devolucoes:
                    dev.produto_nome = novo_nome

                # Fazer commit explícito dentro da sessão
                session.commit()

                # Contar registros para mensagem (usando valores locais)
                total_requisicoes = len(requisicoes)
                total_devolucoes = len(devolucoes)

                # Atualizar cache local após commit bem-sucedido
                self.carregar_cache_materiais()

                # Mostrar mensagem de sucesso
                QMessageBox.information(
                    self,
                    'Sucesso',
                    f'Nome do material alterado com sucesso!\n\n'
                    f'De: "{nome_anterior}"\n'
                    f'Para: "{novo_nome}"\n\n'
                    f'Atualizados: {total_requisicoes} requisições e {total_devolucoes} devoluções'
                )

        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao atualizar nome do material: {str(e)}')
            # Recarregar dados em caso de erro
            self.pesquisar_material()

    def atualizar_descricao_material(self, material_id, nova_descricao):
        """Atualiza a descrição/localização do material no banco de dados"""
        try:
            with session_scope() as session:
                # Buscar o material na sessão atual
                material = session.query(Material).filter_by(id=material_id).first()
                if not material:
                    raise Exception(f"Material ID {material_id} não encontrado")

                # Guardar valores antes da alteração
                descricao_anterior = material.descricao or ""
                nome_material = material.nome  # Guardar o nome antes de fazer alterações
                
                # Atualizar a descrição
                material.descricao = nova_descricao

                # Fazer commit explícito dentro da sessão
                session.commit()

                # Atualizar cache local após commit bem-sucedido
                self.carregar_cache_materiais()

                # Mostrar mensagem de sucesso usando valores capturados
                QMessageBox.information(
                    self,
                    'Sucesso',
                    f'Descrição/Localização do material alterada com sucesso!\n\n'
                    f'Material: {nome_material}\n'
                    f'De: "{descricao_anterior}"\n'
                    f'Para: "{nova_descricao}"'
                )

        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao atualizar descrição do material: {str(e)}')
            # Recarregar dados em caso de erro
            self.pesquisar_material()

    def iniciar_pesquisa_dinamica(self):
        """Inicia o timer para pesquisa dinâmica (evita muitas consultas)"""
        self.search_timer.stop()  # Para o timer anterior se estiver rodando
        self.search_timer.start(300)  # Espera 300ms antes de pesquisar

    def limpar_pesquisa(self):
        """Limpa a pesquisa e mostra todos os materiais"""
        self.search_input.clear()
        self.tipo_bem_combo.setCurrentText('Todos')
        self.pesquisar_material()

    def filtrar_materiais_local(self, termo_pesquisa, tipo_bem):
        """
        Filtra materiais usando o cache local com pesquisa insensível a acentos
        """
        materiais_filtrados = []
        termo_normalizado = normalizar_texto(termo_pesquisa) if termo_pesquisa else ""

        for material in self.todos_materiais:
            # Filtro por tipo
            if tipo_bem != 'Todos' and material['tipo'] != tipo_bem:
                continue

            # Se não há termo de pesquisa, inclui o material
            if not termo_normalizado:
                materiais_filtrados.append(material)
                continue

            # Verifica se o termo está no ID (pesquisa exata para números)
            if termo_pesquisa.isdigit() and str(material['id']) == termo_pesquisa:
                materiais_filtrados.append(material)
                continue

            # Pesquisa insensível a acentos no nome e descrição
            nome_normalizado = normalizar_texto(material['nome'])
            descricao_normalizada = normalizar_texto(material['descricao'] or "")

            if (termo_normalizado in nome_normalizado or
                    termo_normalizado in descricao_normalizada):
                materiais_filtrados.append(material)

        return materiais_filtrados

    def fazer_backup(self):
        try:
            # Gerar nome do arquivo com data e hora
            data_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
            nome_arquivo_sugerido = f"backup_materiais_{data_hora}.csv"

            # Abrir diálogo para escolher onde salvar o arquivo
            arquivo_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar Backup",
                nome_arquivo_sugerido,
                "CSV Files (*.csv);;All Files (*)"
            )

            if arquivo_path:
                with session_scope() as session:
                    # Buscar todos os materiais
                    materiais = session.query(Material).order_by(Material.id).all()

                    # Criar o arquivo CSV
                    with open(arquivo_path, 'w', newline='', encoding='utf-8') as arquivo_csv:
                        writer = csv.writer(arquivo_csv)

                        # Escrever cabeçalho
                        writer.writerow(['ID', 'Nome', 'Descrição/Localização', 'Tipo', 'Unidade de Medida', 'Status'])

                        # Escrever dados
                        for material in materiais:
                            writer.writerow([
                                material.id,
                                material.nome,
                                material.descricao,
                                material.tipo,
                                material.unidade_medida,
                                "Ativo" if material.ativo else "Inativo"
                            ])

                    QMessageBox.information(
                        self,
                        'Sucesso',
                        f'Backup realizado com sucesso!\nSalvo em: {arquivo_path}'
                    )

        except Exception as e:
            QMessageBox.critical(
                self,
                'Erro',
                f'Erro ao fazer backup: {str(e)}'
            )

    def atualizar_tabela(self):
        """Atualiza a tabela recarregando dados do banco"""
        try:
            with session_scope() as session:
                # Primeiro, vamos contar quantos registros existem
                total_records = session.query(Material).filter(Material.ativo == True).count()
                print(f"Total de registros ativos: {total_records}")  # Debug

                # Buscar todos os materiais ativos
                self.materials = session.query(Material) \
                    .filter(Material.ativo == True) \
                    .order_by(Material.id) \
                    .all()

                print(f"Registros carregados: {len(self.materials)}")  # Debug

                self.material_data = [
                    {
                        'id': m.id,
                        'nome': m.nome,
                        'descricao': m.descricao,
                        'tipo': m.tipo,
                        'unidade_medida': m.unidade_medida,
                        'ativo': m.ativo
                    } for m in self.materials
                ]

                print(f"Dados processados: {len(self.material_data)}")  # Debug

                self.model.update_data(self.material_data)

                # Atualizar a view
                self.table_view.reset()
                self.table_view.resizeColumnsToContents()

                # Atualizar cache
                self.carregar_cache_materiais()

        except Exception as e:
            print(f"Erro ao atualizar tabela: {str(e)}")
            QMessageBox.critical(self, 'Erro', f'Erro ao atualizar a tabela: {str(e)}')

    def excluir_material(self):
        if not (SessaoUsuario.is_admin() or SessaoUsuario.is_supervisor()):
            QMessageBox.warning(self, 'Acesso Negado', 'Apenas administradores e supervisores podem excluir materiais.')
            return

        index = self.table_view.currentIndex()
        if index.isValid():
            material_dict = self.model.materials[index.row()]
            material_id = material_dict['id']

            with session_scope() as session:
                material = session.query(Material).get(material_id)
                if material:
                    reply = QMessageBox.question(self, 'Confirmação de Exclusão',
                                                 f'Tem certeza de que deseja excluir o material "{material_dict["nome"]}"?',
                                                 QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                    if reply == QMessageBox.Yes:
                        try:
                            material.ativo = False
                            session.commit()
                            QMessageBox.information(self, 'Sucesso', 'Material marcado como inativo com sucesso!')
                            self.atualizar_tabela()  # Atualiza a tabela e o cache
                        except Exception as e:
                            session.rollback()
                            QMessageBox.critical(self, 'Erro', f'Erro ao marcar o material como inativo: {str(e)}')
                else:
                    QMessageBox.warning(self, 'Erro', 'Material não encontrado!')
        else:
            QMessageBox.warning(self, 'Acesso Negado',
                                'Apenas administradores e supervisores podem ver materiais inativos.')

    def verificar_total_registros(self):
        with session_scope() as session:
            total = session.query(Material).filter(Material.ativo == True).count()
            QMessageBox.information(self, 'Total de Registros',
                                    f'Total de materiais ativos no banco: {total}')(self, 'Erro', 'Nenhum material selecionado!')

    def pesquisar_material(self):
        """Pesquisa materiais usando filtro local (mais rápido)"""
        termo_pesquisa = self.search_input.text().strip()
        tipo_bem = self.tipo_bem_combo.currentText()

        try:
            # Usar filtro local para pesquisa mais rápida
            materiais_filtrados = self.filtrar_materiais_local(termo_pesquisa, tipo_bem)

            if materiais_filtrados or not termo_pesquisa:
                # Os materiais já estão em formato de dicionário
                self.material_data = materiais_filtrados
                # Verificar se o modelo existe antes de atualizar
                if hasattr(self, 'model') and self.model:
                    self.model.update_data(self.material_data)
                    # Limpar seleção após atualização
                    self.table_view.clearSelection()
            else:
                # Só mostra mensagem se há termo de pesquisa e nenhum resultado
                if termo_pesquisa:
                    QMessageBox.information(self, 'Sem Resultados', 'Nenhum material ativo encontrado.')
                if hasattr(self, 'model') and self.model:
                    self.model.update_data([])

        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Ocorreu um erro durante a busca: {str(e)}')

    def mostrar_inativos(self):
        if SessaoUsuario.is_admin() or SessaoUsuario.is_supervisor():
            self.tela_inativos = TelaMostrarMateriaisInativos()
            self.tela_inativos.material_reativado.connect(self.atualizar_tabela)
            self.tela_inativos.show()
        else:
            QMessageBox.warning