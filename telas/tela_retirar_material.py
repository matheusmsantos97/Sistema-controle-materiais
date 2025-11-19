import logging
import os
import tempfile

import fitz
from PyQt5 import QtPrintSupport
from PyQt5.QtCore import QDateTime, Qt, pyqtSignal, QUrl, QTimer
from PyQt5.QtGui import QColor, QDesktopServices
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QLabel, QFrame, QMessageBox,
    QListWidget, QGraphicsDropShadowEffect, QTabWidget, QComboBox
)
from datetime import datetime

from PyQt5.uic.properties import QtWidgets, QtGui, QtCore

from banco_de_dados import Tecnico, Material, Requisicao, Usuario, MovimentacaoEstoque, Estoque, PDFArquivo, Devolucao
from database_config import session_scope
from sessao_usuario import SessaoUsuario
from telas.gerador_pdf import gerar_pdf, PDF, sanitize_filename

def get_safe_user_temp_directory():
        """
        Obtém um diretório temporário seguro no perfil do usuário
        """
        try:
            # Tentar usar o diretório TEMP do usuário atual
            if 'USERPROFILE' in os.environ:
                user_temp = os.path.join(os.environ['USERPROFILE'], 'AppData', 'Local', 'Temp', 'requisicoes_pdf')
            elif 'HOME' in os.environ:  # Para sistemas Unix
                user_temp = os.path.join(os.environ['HOME'], '.cache', 'requisicoes_pdf')
            else:
                # Fallback para diretório temporário do sistema
                user_temp = os.path.join(tempfile.gettempdir(), 'requisicoes_pdf')
            
            # Criar o diretório se não existir
            if not os.path.exists(user_temp):
                os.makedirs(user_temp, exist_ok=True)
            
            # Verificar se consegue escrever no diretório
            test_file = os.path.join(user_temp, 'test_write.tmp')
            try:
                with open(test_file, 'w') as f:
                    f.write('test')
                os.remove(test_file)
                return user_temp
            except:
                # Se não conseguir escrever, usar diretório temporário padrão
                return tempfile.gettempdir()
                
        except Exception as e:
            logging.error(f"Erro ao obter diretório temporário: {e}")
            return tempfile.gettempdir()

class FormularioRequisicao(QDialog):
    # Definir o sinal closed
    closed = pyqtSignal()

    def __init__(self, parent=None, origem=None):
        super().__init__(parent)
        self.parent = parent
        self.origem = origem  # Armazenar a origem
        logging.info(f"Inicializando FormularioRequisicao com origem: {origem}")
        self.requisicoes = []
        self.initUI()
        self.preencher_dados_usuario()
        self.showMaximized()

    def initUI(self):
        self.setWindowTitle('Requisição de Material')
        self.setStyleSheet("""
            QDialog {
                background-color: #f0f0f0;
            }
            QFrame {
                background-color: white;
                border: 1px solid #cccccc;
                border-radius: 5px;
            }
            QLabel {
                color: #2c3e50;
            }
            QLineEdit {
                padding: 5px;
                border: 1px solid #bdc3c7;
                border-radius: 3px;
                background-color: white;
                min-height: 20px;
            }
            QLineEdit:focus {
                border: 1px solid #3498db;
            }
            QPushButton {
                padding: 5px 15px;
                border-radius: 3px;
                font-weight: bold;
            }
        """)

        # Layout principal
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # Tab Widget
        tab_widget = QTabWidget()
        tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #cccccc;
                background: white;
                border-radius: 5px;
            }
            QTabBar::tab {
                background: #f8f9fa;
                border: 1px solid #cccccc;
                padding: 8px 12px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background: white;
                border-bottom: none;
            }
        """)

        # Tab de Requisição
        requisicao_tab = QFrame()
        tab_widget.addTab(requisicao_tab, "Requisição de Material")

        # Layout da tab de requisição
        req_layout = QVBoxLayout(requisicao_tab)
        req_layout.setSpacing(15)

        # Frame superior - Informações básicas
        info_frame = QFrame()
        info_layout = QFormLayout(info_frame)
        info_layout.setSpacing(10)
        info_layout.setContentsMargins(15, 15, 15, 15)

        # Campos de informação
        self.ordem_servico = QLineEdit()
        self.matricula_tecnico = QLineEdit()
        self.nome_tecnico = QLineEdit()
        self.nome_usuario = QLineEdit()
        self.local = QLineEdit()

        info_layout.addRow("Ordem de Serviço:", self.ordem_servico)
        info_layout.addRow("Matrícula do Técnico:", self.matricula_tecnico)
        info_layout.addRow("Nome do Técnico:", self.nome_tecnico)
        info_layout.addRow("Nome do Usuário:", self.nome_usuario)
        info_layout.addRow("Local:", self.local)

        req_layout.addWidget(info_frame)

        # Frame do produto
        produto_frame = QFrame()
        produto_layout = QFormLayout(produto_frame)
        produto_layout.setSpacing(10)
        produto_layout.setContentsMargins(15, 15, 15, 15)

        # Layout para código e combobox
        codigo_combo_layout = QHBoxLayout()

        # Campo código
        codigo_label = QLabel("Código:")
        self.codigo_produto = QLineEdit()
        self.codigo_produto.setMaximumWidth(100)
        self.codigo_produto.textChanged.connect(self.atualizar_info_material)
        codigo_combo_layout.addWidget(codigo_label)
        codigo_combo_layout.addWidget(self.codigo_produto)

        # Combobox para seleção de produtos
        self.combo_materiais = QComboBox()
        self.combo_materiais.setMinimumWidth(300)
        self.combo_materiais.currentIndexChanged.connect(self.material_selecionado)
        codigo_combo_layout.addWidget(self.combo_materiais)

        # Botão buscar
        self.btn_buscar = QPushButton("Buscar")
        self.btn_buscar.clicked.connect(self.buscar_material)
        self.btn_buscar.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        codigo_combo_layout.addWidget(self.btn_buscar)

        # Adicionar o layout de código/combobox ao layout principal
        produto_layout.addRow(codigo_combo_layout)

        # Nome do produto (somente leitura)
        self.nome_produto = QLineEdit()
        self.nome_produto.setReadOnly(True)
        produto_layout.addRow("Descrição:", self.nome_produto)

        # Layout para quantidade e unidade
        qtd_unid_layout = QHBoxLayout()

        # Quantidade
        qtd_layout = QFormLayout()
        self.quantidade = QLineEdit()
        qtd_layout.addRow("Quantidade:", self.quantidade)
        qtd_unid_layout.addLayout(qtd_layout)

        # Unidade de medida (somente leitura)
        unid_layout = QFormLayout()
        self.unidade_medida = QLineEdit()
        self.unidade_medida.setReadOnly(True)
        unid_layout.addRow("Un. Medida:", self.unidade_medida)
        qtd_unid_layout.addLayout(unid_layout)

        produto_layout.addRow(qtd_unid_layout)

        # Patrimônio
        self.patrimonio = QLineEdit()
        produto_layout.addRow("Patrimônio:", self.patrimonio)

        req_layout.addWidget(produto_frame)

        # Carregar materiais no combobox
        self.carregar_materiais()

        # Botões de ação do produto
        btn_layout = QHBoxLayout()

        self.btn_add_produto = QPushButton("Adicionar Produto")
        self.btn_add_produto.clicked.connect(self.adicionar_produto)
        self.btn_add_produto.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
            }
            QPushButton:hover {
                background-color: #27ae60;
            }
        """)

        self.btn_remove_produto = QPushButton("Remover Produto")
        self.btn_remove_produto.clicked.connect(self.remover_produto)
        self.btn_remove_produto.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)

        btn_layout.addWidget(self.btn_add_produto)
        btn_layout.addWidget(self.btn_remove_produto)
        req_layout.addLayout(btn_layout)

        # Lista de produtos
        self.lista_produtos = QListWidget()
        self.lista_produtos.setStyleSheet("""
            QListWidget {
                border: 1px solid #bdc3c7;
                border-radius: 3px;
                padding: 5px;
                background-color: white;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #ecf0f1;
            }
            QListWidget::item:selected {
                background-color: #ecf0f1;
                color: #2c3e50;
            }
        """)
        req_layout.addWidget(self.lista_produtos)

        # Botões finais
        final_btn_layout = QHBoxLayout()

        self.btn_limpar = QPushButton("Limpar")
        self.btn_limpar.clicked.connect(self.limpar_formulario)
        self.btn_limpar.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)

        self.btn_gerar_pdf = QPushButton("Gerar PDF")
        self.btn_gerar_pdf.clicked.connect(self.gerar_pdf)
        self.btn_gerar_pdf.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)

        final_btn_layout.addWidget(self.btn_limpar)
        final_btn_layout.addWidget(self.btn_gerar_pdf)
        req_layout.addLayout(final_btn_layout)

        # Conectar o sinal de mudança de texto da matrícula
        self.matricula_tecnico.textChanged.connect(self.atualizar_nome_tecnico)
        self.nome_tecnico.setReadOnly(True)  # Tornar o campo de nome somente leitura

        main_layout.addWidget(tab_widget)

        # Adicionar sombras
        self.adicionar_sombra(info_frame)
        self.adicionar_sombra(produto_frame)

    def adicionar_sombra(self, widget):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 40))
        shadow.setOffset(0, 5)
        widget.setGraphicsEffect(shadow)

    def adicionar_produto(self):
        try:
            if not self.validar_campos_produto():
                return

            material_id = int(self.codigo_produto.text())
            quantidade = float(self.quantidade.text())
            patrimonio = self.patrimonio.text() if self.patrimonio.text() else None

            # Verificar disponibilidade do estoque
            with session_scope() as session:
                estoque = session.query(Estoque).filter_by(material_id=material_id).first()
                if not estoque:
                    QMessageBox.warning(self, "Erro", "Material não encontrado no estoque!")
                    return

                # Apenas verificar estoque, não subtrair
                if quantidade > estoque.quantidade:
                    QMessageBox.warning(
                        self, "Erro",
                        f"Quantidade insuficiente em estoque!\nDisponível: {estoque.quantidade}"
                    )
                    return

            # Criar novo item sem alterar o estoque
            novo_item = [
                str(material_id),
                self.nome_produto.text(),
                quantidade,
                datetime.now(),
                self.unidade_medida.text(),
                patrimonio if patrimonio else ''
            ]

            # Adicionar à lista
            self.requisicoes.append(novo_item)
            self.atualizar_lista_produtos()
            self.limpar_campos_produto()

        except Exception as e:
            logging.error(f"Erro ao adicionar produto: {str(e)}")
            QMessageBox.critical(self, "Erro", f"Erro ao adicionar produto: {str(e)}")

    def validar_campos_produto(self):
        """Valida os campos do produto antes de adicionar"""
        if not all([
            self.codigo_produto.text().strip(),
            self.nome_produto.text().strip(),
            self.quantidade.text().strip(),
            self.unidade_medida.text().strip()
        ]):
            QMessageBox.warning(self, "Erro", "Preencha todos os campos obrigatórios do produto!")
            return False

        try:
            quantidade = float(self.quantidade.text())
            if quantidade <= 0:
                raise ValueError("A quantidade deve ser maior que zero")
        except ValueError:
            QMessageBox.warning(self, "Erro", "Quantidade inválida!")
            return False

        return True

    # Na classe FormularioRequisicao
    def remover_produto(self):
        """Remove o produto selecionado da lista"""
        try:
            item_atual = self.lista_produtos.currentRow()
            if item_atual >= 0:
                # Verificar se o item está desabilitado (já devolvido)
                item = self.lista_produtos.item(item_atual)
                if not (item.flags() & Qt.ItemIsEnabled):
                    QMessageBox.warning(
                        self,
                        "Aviso",
                        "Não é possível remover este item pois ele já foi parcialmente devolvido."
                    )
                    return

                # Obter os dados do produto
                produto = self.requisicoes[item_atual]
                material_id = int(produto[0])
                quantidade = float(produto[2])
                patrimonio = produto[5] if len(produto) > 5 else None

                reply = QMessageBox.question(
                    self,
                    "Confirmar Remoção",
                    f"Deseja remover este material?\nA quantidade será devolvida ao estoque.",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )

                if reply == QMessageBox.Yes:
                    with session_scope() as session:
                        # Atualizar estoque
                        estoque = session.query(Estoque).filter_by(material_id=material_id).first()
                        if estoque:
                            estoque.quantidade += quantidade

                            # Registrar movimentação
                            movimentacao = MovimentacaoEstoque(
                                material_id=material_id,
                                tipo_movimento='Entrada',
                                quantidade=quantidade,
                                justificativa=f"Material removido da OS: {self.ordem_servico.text()}",
                                data_movimentacao=datetime.now()
                            )
                            session.add(movimentacao)

                            # Atualizar status do estoque
                            if estoque.quantidade <= estoque.valor_minimo:
                                estoque.status = 'Urgente'
                            elif estoque.quantidade <= (1.5 * estoque.valor_minimo):
                                estoque.status = 'Alerta'
                            else:
                                estoque.status = 'Normal'

                            # Remover o item da lista local
                            self.requisicoes.pop(item_atual)
                            session.commit()

                            # Atualizar interface
                            self.atualizar_lista_produtos()

                            # Atualizar interface do parent se existir
                            if hasattr(self.parent, 'atualizar_interface'):
                                self.parent.atualizar_interface()

        except Exception as e:
            logging.error(f"Erro ao remover produto: {str(e)}")
            QMessageBox.critical(self, "Erro", f"Erro ao remover produto: {str(e)}")

    def desabilitar_remocao_devolvidos(self, devolucoes_dict):
        """
        Desabilita a remoção de itens que já foram parcial ou totalmente devolvidos.
        """
        try:
            for row in range(self.lista_produtos.count()):
                item = self.lista_produtos.item(row)
                texto = item.text()
                # Extrair código do produto e patrimônio do texto do item
                partes = texto.split(' - ')
                if len(partes) >= 1:
                    codigo_produto = partes[0]
                    patrimonio = ''
                    if 'Patrimônio:' in texto:
                        patrimonio = texto.split('Patrimônio: ')[1].strip()

                    # Verificar se o item tem devolução
                    key = (int(codigo_produto), patrimonio)
                    if key in devolucoes_dict and devolucoes_dict[key] > 0:
                        # Desabilitar o item na lista
                        item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
                        # Adicionar indicador visual
                        item.setBackground(QColor('#f0f0f0'))  # Cor cinza claro
                        item.setText(f"{texto} [Parcialmente Devolvido]")

        except Exception as e:
            logging.error(f"Erro ao desabilitar itens devolvidos: {str(e)}")

    def atualizar_lista_produtos(self):
        self.lista_produtos.clear()
        for produto in self.requisicoes:
            texto = f"{produto[0]} - {produto[1]} - Qtd: {produto[2]} {produto[4]}"
            if produto[5]:
                texto += f" - Patrimônio: {produto[5]}"
            self.lista_produtos.addItem(texto)

    def salvar_requisicao(self, ordem_servico_original=None, eh_edicao=False):
        try:
            if not self.validar_campos_basicos():
                return False

            with session_scope() as session:
                # Verificar se já existe uma requisição aberta com essa OS, exceto se for edição
                if not eh_edicao:
                    requisicao_existente = session.query(Requisicao).filter_by(
                        ordem_servico=self.ordem_servico.text().strip(),
                        status='Aberta'
                    ).first()

                    if requisicao_existente:
                        QMessageBox.warning(
                            self,
                            "Aviso",
                            f"Já existe uma requisição aberta com a ordem de serviço '{self.ordem_servico.text().strip()}'.\n"
                            "Não é possível criar uma nova requisição com essa OS."
                        )
                        return False

                # Segunda etapa: Criar novas requisições sem mexer no estoque
                for produto in self.requisicoes:
                    material_id = int(produto[0])
                    quantidade = float(produto[2])
                    patrimonio = produto[5] if produto[5] else None

                    # Criar nova requisição
                    nova_requisicao = Requisicao(
                        ordem_servico=self.ordem_servico.text().strip(),
                        produto_id=material_id,
                        produto_nome=produto[1],
                        matricula_tecnico=self.matricula_tecnico.text().strip(),
                        nome_tecnico=self.nome_tecnico.text().strip(),
                        quantidade=quantidade,
                        data_requisicao=datetime.now(),
                        nome_usuario=self.username_logado,
                        local_retirada=self.local.text().strip(),
                        status='Aberta',
                        unidade_medida=produto[4],
                        patrimonio=patrimonio
                    )
                    session.add(nova_requisicao)

                session.commit()
                return True

        except Exception as e:
            logging.error(f"Erro ao salvar requisição: {e}")
            QMessageBox.critical(self, "Erro", f"Erro ao salvar requisição: {str(e)}")
            return False

    def validar_campos_basicos(self):
        """Valida os campos básicos da requisição"""
        if not self.requisicoes:
            QMessageBox.warning(self, "Erro", "Adicione pelo menos um produto!")
            return False

        if not all([
            self.ordem_servico.text().strip(),
            self.matricula_tecnico.text().strip(),
            self.nome_tecnico.text().strip(),
            self.nome_usuario.text().strip(),
            self.local.text().strip()
        ]):
            QMessageBox.warning(self, "Erro", "Preencha todos os campos obrigatórios!")
            return False

        return True

    def _registrar_movimentacao(self, session, material_id, tipo, quantidade, justificativa):
        movimentacao = MovimentacaoEstoque(
            material_id=material_id,
            tipo_movimento=tipo,
            quantidade=quantidade,
            justificativa=justificativa,
            data_movimentacao=datetime.now()
        )
        session.add(movimentacao)

    def _atualizar_status_estoque(self, estoque):
        if estoque.quantidade <= estoque.valor_minimo:
            estoque.status = 'Urgente'
        elif estoque.quantidade <= (1.5 * estoque.valor_minimo):
            estoque.status = 'Alerta'
        else:
            estoque.status = 'Normal'

    def processar_requisicao(self):
        """Processa a requisição: salva no banco e gera o PDF"""
        try:
            # Primeiro salva no banco
            if self.salvar_requisicao():
                # Pegar o nome completo do usuário logado
                nome_completo = SessaoUsuario.get_nome_completo()
                logging.info(f"Nome completo obtido da sessão para processamento: {nome_completo}")

                if not nome_completo:
                    raise ValueError("Não foi possível obter o nome do usuário logado")

                # Depois gera o PDF
                sucesso = gerar_pdf(
                    self.requisicoes,
                    self.ordem_servico.text(),
                    self.nome_tecnico.text(),
                    self.local.text(),
                    nome_completo  # Usando nome da sessão
                )

                if sucesso:
                    self.limpar_formulario()
                    self.close()
                else:
                    QMessageBox.warning(self, "Aviso", "Requisição foi salva, mas houve um erro ao gerar o PDF.")
                    self.close()

        except Exception as e:
            logging.error(f"Erro ao processar requisição: {e}")
            QMessageBox.critical(self, "Erro", f"Erro ao processar requisição: {str(e)}")

    def limpar_campos_produto(self):
        self.codigo_produto.clear()
        self.nome_produto.clear()
        self.quantidade.clear()
        self.unidade_medida.clear()
        self.patrimonio.clear()

    def limpar_formulario(self):
        self.ordem_servico.clear()
        self.matricula_tecnico.clear()
        self.nome_tecnico.clear()
        self.nome_usuario.clear()
        self.local.clear()
        self.limpar_campos_produto()
        self.requisicoes.clear()
        self.lista_produtos.clear()
        self.nome_tecnico.setStyleSheet("")

    def sanitize_filename(filename):
        """
        Sanitiza o nome do arquivo para remover caracteres inválidos
        """
        # Substituir caracteres inválidos por underscore
        invalid_chars = ['\\', '/', ':', '*', '?', '"', '<', '>', '|']
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        return filename
    
    

    def gerar_pdf(self):
        """Gera e salva as informações do PDF no banco"""
        try:
            if not self.requisicoes:
                QMessageBox.warning(self, "Erro", "Adicione pelo menos um produto!")
                return

            if not all([
                self.ordem_servico.text().strip(),
                self.matricula_tecnico.text().strip(),
                self.nome_tecnico.text().strip(),
                self.nome_usuario.text().strip(),
                self.local.text().strip()
            ]):
                QMessageBox.warning(self, "Erro", "Preencha todos os campos obrigatórios!")
                return

            eh_os_nova = True
            with session_scope() as session:
                # Verificar se já existe requisição com esta OS
                requisicao_existente = session.query(Requisicao).filter_by(
                    ordem_servico=self.ordem_servico.text().strip(),
                    status='Aberta'
                ).first()

                if requisicao_existente:
                    eh_os_nova = False

            # Só subtrai do estoque se for uma OS nova
            if eh_os_nova:
                with session_scope() as session:
                    # Retirada do estoque acontece AQUI APENAS PARA OS NOVAS
                    for produto in self.requisicoes:
                        material_id = int(produto[0])
                        quantidade = float(produto[2])

                        # Verificar disponibilidade no estoque
                        estoque = session.query(Estoque).filter_by(material_id=material_id).first()
                        if not estoque:
                            raise ValueError(f"Estoque não encontrado para o material {produto[1]}")

                        if quantidade > estoque.quantidade:
                            raise ValueError(
                                f"Estoque insuficiente para {produto[1]}. Disponível: {estoque.quantidade}")

                        # Subtrair do estoque
                        estoque.quantidade -= quantidade
                        self._registrar_movimentacao(session, material_id, 'Saída', quantidade,
                                                    f'Retirada OS: {self.ordem_servico.text().strip()}')
                        self._atualizar_status_estoque(estoque)

            with session_scope() as session:
                # Se for uma edição de OS existente
                ordem_servico_original = None
                if self.origem == 'edicao_os':
                    ordem_servico_original = self.ordem_servico.text().strip()

                    # Buscar as requisições antigas
                    requisicoes_antigas = session.query(Requisicao).filter_by(
                        ordem_servico=ordem_servico_original,
                        status='Aberta'
                    ).all()

                    # Excluir PDFs antigos associados a esta OS
                    pdfs_antigos = session.query(PDFArquivo).filter_by(
                        ordem_servico=ordem_servico_original
                    ).all()
                    for pdf in pdfs_antigos:
                        session.delete(pdf)

                    # Emitir sinal para atualizar TelaRetornoMaterial
                    if hasattr(self.parent, 'tela_retorno_material'):
                        self.parent.tela_retorno_material.ordem_servico_removida.emit(ordem_servico_original)

                # Primeiro salva a requisição no banco, passando os parâmetros de edição
                if self.salvar_requisicao(ordem_servico_original=ordem_servico_original,
                                        eh_edicao=(self.origem == 'edicao_os')):
                    # Pegar o nome completo do usuário logado
                    nome_completo = SessaoUsuario.get_nome_completo()
                    logging.info(f"Nome completo obtido da sessão para PDF: {nome_completo}")

                    if not nome_completo:
                        raise ValueError("Não foi possível obter o nome do usuário logado")

                    # Gera PDF em memória
                    pdf = PDF()
                    pdf.add_page()

                    # Formata as requisições para o PDF
                    requisicoes_tratadas = []
                    for req in self.requisicoes:
                        produto_id, produto_nome, quantidade, data, unidade_medida, patrimonio = req
                        patrimonio = str(patrimonio) if patrimonio else ''
                        requisicoes_tratadas.append([
                            produto_id,
                            produto_nome,
                            quantidade,
                            data,
                            unidade_medida,
                            patrimonio
                        ])

                    # Gera o conteúdo do PDF usando o nome completo da sessão
                    pdf.chapter_body(
                        requisicoes_tratadas,
                        self.ordem_servico.text().strip(),
                        self.nome_tecnico.text().strip(),
                        self.local.text().strip(),
                        nome_completo  # Usando nome da sessão ao invés do campo da interface
                    )

                    # Obter o PDF em bytes
                    pdf_output = pdf.output(dest='S')
                    if isinstance(pdf_output, str):
                        pdf_bytes = pdf_output.encode('latin1')
                    else:
                        # Se já for bytes ou bytearray
                        pdf_bytes = bytes(pdf_output)

                    # Salvar o PDF no banco de dados
                    with session_scope() as session:
                        # Sanitizar o nome do arquivo
                        ordem_servico_safe = sanitize_filename(self.ordem_servico.text().strip())
                        nome_arquivo = f"OS_{ordem_servico_safe}.pdf"

                        # Criar novo registro de PDF
                        novo_pdf = PDFArquivo(
                            nome_arquivo=nome_arquivo,
                            conteudo=pdf_bytes,
                            ordem_servico=self.ordem_servico.text().strip(),
                            data_criacao=datetime.now()
                        )
                        session.add(novo_pdf)
                        session.commit()

                        try:
                            # CORREÇÃO: Usar diretório temporário seguro
                            temp_dir = get_safe_user_temp_directory()
                            
                            # Criar caminho completo do arquivo
                            temp_pdf_path = os.path.join(temp_dir, nome_arquivo)
                            
                            # Garantir que o diretório existe
                            os.makedirs(temp_dir, exist_ok=True)

                            # Salvar o PDF em arquivo temporário
                            with open(temp_pdf_path, 'wb') as file:
                                file.write(pdf_bytes)
                            
                            # Verificar se o arquivo foi criado
                            if not os.path.exists(temp_pdf_path):
                                raise FileNotFoundError(f"Arquivo PDF não foi criado: {temp_pdf_path}")
                            
                            logging.info(f"PDF salvo com sucesso em: {temp_pdf_path}")
                            logging.info(f"Tamanho do arquivo: {os.path.getsize(temp_pdf_path)} bytes")

                            # Abrir o PDF para visualização - método mais robusto
                            try:
                                import sys
                                if sys.platform.startswith('win'):
                                    # No Windows, usar os.startfile que é mais confiável
                                    os.startfile(temp_pdf_path)
                                else:
                                    # Em outros sistemas, usar QDesktopServices
                                    QDesktopServices.openUrl(QUrl.fromLocalFile(temp_pdf_path))
                            except Exception as e:
                                logging.warning(f"Erro ao abrir PDF automaticamente: {e}")
                                # Mostrar mensagem com localização do arquivo
                                QMessageBox.information(
                                    self, 
                                    "PDF Gerado", 
                                    f"PDF foi criado com sucesso!\n\n"
                                    f"Local: {temp_pdf_path}\n\n"
                                    f"Clique duas vezes no arquivo para abrir."
                                )

                        except Exception as e:
                            logging.error(f"Erro ao salvar/abrir arquivo temporário: {e}")
                            QMessageBox.warning(
                                self,
                                "Aviso",
                                f"PDF foi salvo no banco de dados, mas houve erro ao criar arquivo temporário.\n\n"
                                f"Erro: {str(e)}\n\n"
                                f"Você pode visualizar o PDF através das opções do sistema."
                            )

                    QMessageBox.information(self, "Sucesso", "Requisição salva com sucesso!")
                    self.limpar_formulario()
                    self.close()

        except Exception as e:
            logging.error(f"Erro ao gerar PDF: {e}")
            QMessageBox.critical(self, "Erro", f"Erro ao gerar PDF: {str(e)}")

    def preencher_dados_usuario(self):
        try:
            # Obter tanto o username quanto o nome completo
            username = SessaoUsuario.get_usuario()
            nome_completo = SessaoUsuario.get_nome_completo()

            if username and nome_completo:
                # Mostrar o nome completo na interface
                self.nome_usuario.setText(nome_completo)
                self.nome_usuario.setReadOnly(True)

                # Armazenar o username para usar ao salvar no banco
                self.username_logado = username.lower()  # Garantir que está em lowercase

                # Verificar se o usuário existe no banco
                with session_scope() as session:
                    usuario = session.query(Usuario).filter_by(username=self.username_logado).first()
                    if not usuario:
                        raise ValueError(f"Usuário com username '{self.username_logado}' não encontrado no sistema!")
            else:
                logging.warning("Nenhum usuário logado.")
        except Exception as e:
            logging.error(f"Erro ao preencher dados do usuário: {e}")
            QMessageBox.critical(self, "Erro", f"Erro ao carregar dados do usuário: {str(e)}")

    def atualizar_nome_tecnico(self, matricula):
        """Atualiza o nome do técnico quando a matrícula é digitada"""
        try:
            matricula = matricula.strip()
            if not matricula:
                self.nome_tecnico.clear()
                return

            with session_scope() as session:
                tecnico = session.query(Tecnico).filter_by(matricula=matricula).first()
                if tecnico:
                    self.nome_tecnico.setText(tecnico.nome)
                else:
                    self.nome_tecnico.setText("Técnico não encontrado")

        except Exception as e:
            logging.error(f"Erro ao buscar nome do técnico: {str(e)}")
            self.nome_tecnico.setText("Erro ao buscar técnico")

    def carregar_requisicao(self, ordem_servico):
        try:
            self.origem = 'edicao_os'  # Marca que estamos em modo de edição
            with session_scope() as session:
                # Buscar todas as requisições com a mesma ordem de serviço
                requisicoes = session.query(Requisicao) \
                    .filter_by(ordem_servico=ordem_servico, status='Aberta') \
                    .all()

                if not requisicoes:
                    QMessageBox.warning(self, "Aviso", "Nenhuma requisição encontrada!")
                    return

                # Limpar lista atual de requisições
                self.requisicoes.clear()

                # Carregar dados básicos da primeira requisição
                primeira_req = requisicoes[0]
                self.ordem_servico.setText(primeira_req.ordem_servico)
                self.matricula_tecnico.setText(primeira_req.matricula_tecnico)
                self.nome_tecnico.setText(primeira_req.nome_tecnico)
                self.nome_usuario.setText(primeira_req.nome_usuario)
                self.local.setText(primeira_req.local_retirada)

                # Carregar todos os itens em memória sem alterar o estoque
                for req in requisicoes:
                    novo_produto = [
                        str(req.produto_id),
                        req.produto_nome,
                        float(req.quantidade),
                        req.data_requisicao,
                        req.unidade_medida,
                        req.patrimonio if req.patrimonio else ''
                    ]
                    # Adiciona diretamente à lista sem atualizar o estoque
                    self.requisicoes.append(novo_produto)

                # Atualizar a lista de produtos na interface
                self.atualizar_lista_produtos()

                # Guarda as quantidades originais para referência posterior
                self._quantidades_originais = {
                    (req.produto_id, req.patrimonio if req.patrimonio else None): float(req.quantidade)
                    for req in requisicoes
                }

        except Exception as e:
            logging.error(f"Erro ao carregar requisição: {str(e)}")
            QMessageBox.critical(self, "Erro", f"Erro ao carregar requisição: {str(e)}")
            self.close()

    def atualizar_requisicao(self, ordem_servico):
        try:
            if not hasattr(self, 'username_logado'):
                raise ValueError("Usuário não está logado corretamente!")

            with session_scope() as session:
                # Verificar se o usuário existe
                usuario = session.query(Usuario).filter_by(username=self.username_logado).first()
                if not usuario:
                    raise ValueError(f"Usuário com username '{self.username_logado}' não encontrado no sistema!")

                # Primeira tentativa de salvar, passando a OS original e indicando que é uma edição
                if self.salvar_requisicao(ordem_servico_original=ordem_servico, eh_edicao=True):
                    # Restante do código permanece igual
                    with session_scope() as session:
                        # Primeiro, marcar todas as requisições antigas como "Cancelada"
                        requisicoes_antigas = session.query(Requisicao).filter_by(
                            ordem_servico=ordem_servico,
                            status='Aberta'
                        ).all()

                        for req in requisicoes_antigas:
                            req.status = 'Cancelada'
                            req.data_fechamento = datetime.now()
                            req.usuario_fechou = usuario.nome

                        # Criar novas requisições...
                        for produto in self.requisicoes:
                            nova_requisicao = Requisicao(
                                ordem_servico=self.ordem_servico.text().strip(),
                                produto_id=int(produto[0]),
                                produto_nome=produto[1],
                                matricula_tecnico=self.matricula_tecnico.text().strip(),
                                nome_tecnico=self.nome_tecnico.text().strip(),
                                quantidade=float(produto[2]),
                                data_requisicao=datetime.now(),
                                nome_usuario=self.username_logado,
                                local_retirada=self.local.text().strip(),
                                status='Aberta',
                                unidade_medida=produto[4],
                                patrimonio=produto[5] if produto[5] else None
                            )
                        session.add(nova_requisicao)

                        session.commit()
                        QMessageBox.information(self, "Sucesso", "Requisição atualizada com sucesso!")
                        self.limpar_formulario()
                        self.close()

        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao atualizar requisição: {str(e)}")
            logging.error(f"Erro ao atualizar requisição: {e}")

    def carregar_materiais(self):
        """Carrega todos os materiais no combobox"""
        try:
            with session_scope() as session:
                materiais = session.query(Material).order_by(Material.nome).all()
                self.combo_materiais.clear()
                self.combo_materiais.addItem("Selecione um material...", None)
                for material in materiais:
                    self.combo_materiais.addItem(f"{material.id} - {material.nome}", material.id)
        except Exception as e:
            logging.error(f"Erro ao carregar materiais: {str(e)}")

    def material_selecionado(self):
        """Atualiza os campos quando um material é selecionado no combobox"""
        material_id = self.combo_materiais.currentData()
        if material_id:
            self.codigo_produto.setText(str(material_id))
            self.atualizar_info_material()

    def buscar_material(self):
        """Busca material por código ou nome"""
        termo_busca = self.codigo_produto.text().strip()
        if not termo_busca:
            return

        try:
            with session_scope() as session:
                # Tentar buscar por código
                try:
                    id_material = int(termo_busca)
                    material = session.query(Material).filter(Material.id == id_material).first()
                    if material:
                        self.definir_material(material)
                        return
                except ValueError:
                    # Se não for um inteiro, continua com a busca por nome
                    pass

                # Buscar por nome (case insensitive e parcial)
                materiais = session.query(Material).filter(
                    Material.nome.ilike(f"%{termo_busca}%")
                ).all()

                if len(materiais) == 1:
                    self.definir_material(materiais[0])
                elif len(materiais) > 1:
                    # Atualizar combobox com resultados da busca
                    self.combo_materiais.clear()
                    self.combo_materiais.addItem("Selecione um material...", None)
                    for material in materiais:
                        self.combo_materiais.addItem(f"{material.id} - {material.nome}", material.id)
                else:
                    QMessageBox.warning(self, "Aviso", "Material não encontrado.")

        except Exception as e:
            logging.error(f"Erro ao buscar material: {str(e)}")
            QMessageBox.critical(self, "Erro", f"Erro ao buscar material: {str(e)}")

    def atualizar_info_material(self):
        """Atualiza informações do material quando o código é digitado"""
        try:
            codigo = self.codigo_produto.text().strip()
            if not codigo:
                self.nome_produto.clear()
                self.unidade_medida.clear()
                return

            # Verificar se o código é um número inteiro válido
            try:
                codigo_int = int(codigo)
            except ValueError:
                self.nome_produto.setText("Código inválido")
                self.unidade_medida.clear()
                return

            with session_scope() as session:
                material = session.query(Material).filter_by(id=codigo_int).first()
                if material:
                    self.definir_material(material)
                else:
                    self.nome_produto.setText("Material não encontrado")
                    self.unidade_medida.clear()

        except Exception as e:
            logging.error(f"Erro ao atualizar informações do material: {str(e)}")
            self.nome_produto.setText("Erro ao buscar material")
            self.unidade_medida.clear()

    def definir_material(self, material):
        """Define os campos do formulário com base no material selecionado"""
        self.codigo_produto.setText(str(material.id))
        self.nome_produto.setText(material.nome)
        self.unidade_medida.setText(material.unidade_medida)

        # Atualizar combobox se necessário
        index = self.combo_materiais.findData(material.id)
        if index >= 0:
            self.combo_materiais.setCurrentIndex(index)

    def closeEvent(self, event):
        if self.requisicoes:
            reply = QMessageBox.question(
                self,
                'Confirmar',
                'Existem produtos na lista. Tem certeza que deseja sair?\nTodas as informações serão perdidas.',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.No:
                event.ignore()
                return

        # Emitir o sinal antes de fechar
        self.closed.emit()

        # Verificar se há um parent antes de fechar
        if self.parent:
            self.parent.limpar_form_edicao()
        event.accept()