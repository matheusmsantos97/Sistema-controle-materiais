import logging
import os
import tempfile
import traceback
from datetime import datetime

from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QDesktopServices
from fpdf import FPDF
from sqlalchemy import distinct, func

from banco_de_dados import Material, Requisicao, Estoque, Devolucao, Usuario
from database_config import session_scope
from sessao_usuario import SessaoUsuario
from telas.gerador_pdf import PDF
from telas.tela_base import TelaBaseComESC


class TelaRetornoMaterial(TelaBaseComESC):
    material_retornado = QtCore.pyqtSignal(str, str, str)

    def __init__(self):
        super().__init__()
        self.tabela_materiais = None
        self.setWindowTitle('Retorno de Material')
        self.resize(800, 600)
        self.init_ui()
        self.showMaximized()
        # Conectar o sinal de exclusão de OS
        if hasattr(self.parent(), 'tela_exclusao_os'):
            self.tela_exclusao_os.ordem_servico_removida.connect(self.ordem_servico_removida)

    def init_ui(self, parent=None):
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QtWidgets.QLabel("Retorno de Material")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        title_label.setStyleSheet("""
               font-size: 26px;
               font-weight: bold;
               color: #0D47A1;
               background-color: transparent;
               padding: 10px;
           """)
        main_layout.addWidget(title_label)

        # Frame para o formulário simplificado
        form_frame = QtWidgets.QFrame()
        form_frame.setObjectName("formFrame")
        form_layout = QtWidgets.QVBoxLayout(form_frame)

        # Layout para o título da lista e contador de OS
        os_header_layout = QtWidgets.QHBoxLayout()
        os_label = QtWidgets.QLabel('Ordens de Serviço Disponíveis:')
        self.os_count_label = QtWidgets.QLabel()
        self.os_count_label.setStyleSheet('color: #1976D2; font-weight: bold;')
        os_header_layout.addWidget(os_label)
        os_header_layout.addWidget(self.os_count_label)
        os_header_layout.addStretch()
        form_layout.addLayout(os_header_layout)

        # Lista de OS disponíveis
        self.os_list = QtWidgets.QListWidget()
        self.os_list.setMaximumHeight(150)
        form_layout.addWidget(self.os_list)

        # Campo de pesquisa de OS
        os_pesquisa_layout = QtWidgets.QHBoxLayout()
        os_pesquisa_label = QtWidgets.QLabel('Filtrar OS:')
        self.os_pesquisa_input = QtWidgets.QLineEdit()
        self.os_pesquisa_input.setPlaceholderText("Digite para filtrar Ordens de Serviço...")
        self.os_pesquisa_input.setMinimumWidth(200)
        self.os_pesquisa_input.setFixedHeight(35)
        os_pesquisa_layout.addWidget(os_pesquisa_label)
        os_pesquisa_layout.addWidget(self.os_pesquisa_input)
        form_layout.addLayout(os_pesquisa_layout)

        main_layout.addWidget(form_frame)

        # Inicializar a tabela de materiais
        self.tabela_materiais = QtWidgets.QTableWidget()
        self.tabela_materiais.setColumnCount(9)  # Agora são 9 colunas (removemos a de motivos)
        self.tabela_materiais.setHorizontalHeaderLabels([
            'Código', 'Nome do Produto', 'Quantidade\nDisponível', 'Patrimônio',
            'Não\nUtilizado', 'Defeito', 'Material com\ndano operacional',
            'Devolução', 'Horário de\nRetorno'
        ])
        # Configurar o cabeçalho da tabela
        header = self.tabela_materiais.horizontalHeader()
        header.setMinimumHeight(50)

        # Configurar o redimensionamento específico para cada coluna
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)  # Código
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)  # Nome do Produto
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)  # Quantidade
        header.setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeToContents)  # Patrimônio
        header.setSectionResizeMode(4, QtWidgets.QHeaderView.ResizeToContents)  # Não Utilizado
        header.setSectionResizeMode(5, QtWidgets.QHeaderView.ResizeToContents)  # Defeito
        header.setSectionResizeMode(6, QtWidgets.QHeaderView.Fixed)  # Dano operacional
        header.setSectionResizeMode(7, QtWidgets.QHeaderView.ResizeToContents)  # Horário

        # Adicionar estilo específico para o cabeçalho
        self.tabela_materiais.setStyleSheet("""
               QHeaderView::section {
                   background-color: #eceff1;
                   color: #37474f;
                   padding: 8px;
                   border: 1px solid #cfd8dc;
                   font-size: 12px;
                   font-weight: bold;
               }
           """)
        main_layout.addWidget(self.tabela_materiais)

        # Botão de retornar
        self.retornar_button = QtWidgets.QPushButton('Retornar')
        self.retornar_button.clicked.connect(self.retornar_material_com_excecao)
        main_layout.addWidget(self.retornar_button, alignment=QtCore.Qt.AlignCenter)

        # Aplicar estilo
        self.aplicar_estilo()

        # Conectar sinais
        self.os_pesquisa_input.textChanged.connect(self.filtrar_ordens_servico)
        self.os_list.itemClicked.connect(self.os_selecionada)

        if parent and hasattr(parent, 'tela_edicao_os'):
            parent.tela_edicao_os.material_removido.connect(self.material_foi_removido)

        # Carregar dados iniciais
        self.carregar_ordens_servico()

    def ordem_servico_removida(self, ordem_servico):
        """
        Remove a OS da lista quando ela é excluída na tela de exclusão
        """
        try:
            # Procurar e remover a OS da lista
            for i in range(self.os_list.count()):
                if self.os_list.item(i).text() == ordem_servico:
                    self.os_list.takeItem(i)
                    break

            # Se a OS removida era a atualmente selecionada, limpar a tabela
            current_item = self.os_list.currentItem()
            if current_item and current_item.text() == ordem_servico:
                self.tabela_materiais.setRowCount(0)

            # Atualizar o contador de OS
            self.os_count_label.setText(f'({self.os_list.count()} OS)')

            # Log da remoção
            logging.info(f"OS {ordem_servico} removida da tela de retorno de material")

        except Exception as e:
            logging.error(f"Erro ao remover OS da lista: {str(e)}")

    def connect_ordem_servico_removida_signal(self, tela_exclusao_os):
        """
        Método para conectar o sinal de remoção de OS externa e manualmente
        """
        try:
            tela_exclusao_os.ordem_servico_removida.connect(self.ordem_servico_removida)
            print("Sinal de remoção de OS conectado com sucesso!")
        except Exception as e:
            logging.error(f"Erro ao conectar sinal de remoção de OS: {str(e)}")
    def connect_exclusao_signal(self, tela_exclusao):
        """
        Conecta o sinal de exclusão de OS da tela de exclusão
        """
        tela_exclusao.ordem_servico_removida.connect(self.ordem_servico_removida)

    def material_foi_removido(self, ordem_servico, produto_id, patrimonio):
        """
        Método que recebe a notificação de que um material foi removido
        e atualiza a lista de Ordens de Serviço disponíveis.
        """
        try:
            self.preencher_materiais_da_ordem(ordem_servico)

            # Verificar se ainda há materiais para mostrar
            if self.tabela_materiais.rowCount() == 0:
                # Se não houver mais materiais, remover a OS da lista
                for i in range(self.os_list.count()):
                    if self.os_list.item(i).text() == ordem_servico:
                        self.os_list.takeItem(i)
                        break

                # Atualizar o contador de OS
                self.os_count_label.setText(f'({self.os_list.count()} OS)')

        except Exception as e:
            logging.error(f"Erro ao atualizar lista de OS: {str(e)}")
    def filtrar_ordens_servico(self):
        termo_busca = self.os_pesquisa_input.text().lower().strip()

        for index in range(self.os_list.count()):
            item = self.os_list.item(index)
            if termo_busca in item.text().lower():
                item.setHidden(False)
            else:
                item.setHidden(True)

        # Atualizar o contador de OS visíveis
        os_visiveis = sum(1 for index in range(self.os_list.count()) if not self.os_list.item(index).isHidden())
        self.os_count_label.setText(f'({os_visiveis} OS)')
    def aplicar_estilo(self):

        # Conectar sinais
        self.ordem_servico_input.currentIndexChanged.connect(self.preencher_materiais_da_ordem)  # Mudança para usar QComboBox

        # Carregar dados iniciais
        self.carregar_ordens_servico()

    def criar_combo(self, placeholder):
        widget = QtWidgets.QComboBox()
        widget.setPlaceholderText(placeholder)
        widget.setMinimumWidth(200)
        widget.setFixedHeight(35)
        return widget
    def criar_combo(self, placeholder):
        widget = QtWidgets.QComboBox()
        widget.setPlaceholderText(placeholder)
        widget.setMinimumWidth(200)
        widget.setFixedHeight(35)
        return widget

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
                font-size: 14px;
                font-weight: bold;
                color: #37474f;
            }
            QLineEdit, QComboBox {
                background-color: white;
                border: 1px solid #78909c;
                border-radius: 4px;
                padding: 5px 10px;
                font-size: 14px;
                color: #37474f;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 2px solid #1976D2;
            }
            QPushButton {
                background-color: #1976D2;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1565C0;
            }
            QTableWidget {
                background-color: white;
                border: 1px solid #78909c;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #eceff1;
                color: #37474f;
                padding: 5px;
                border: 1px solid #cfd8dc;
            }
            QFrame#formFrame {
                background: rgba(255, 255, 255, 0.7);
                border-radius: 8px;
                padding: 20px;
            }
        """)
        # Adicionar sombra aos frames
        for frame in [self.findChild(QtWidgets.QFrame, "formFrame"), self.findChild(QtWidgets.QFrame, "materialFrame")]:
            shadow = QtWidgets.QGraphicsDropShadowEffect()
            shadow.setBlurRadius(15)
            shadow.setColor(QtGui.QColor(0, 0, 0, 50))
            shadow.setOffset(0, 2)
            self.findChild(QtWidgets.QFrame, "formFrame").setGraphicsEffect(shadow)

    def criar_campo(self, label_text):
        widget = QtWidgets.QLineEdit()
        widget.setFixedWidth(300)
        return widget

    def criar_combo(self, label_text):
        widget = QtWidgets.QComboBox()
        widget.setFixedWidth(300)
        return widget

    def carregar_ordens_servico(self):
        try:
            with session_scope() as session:
                # Buscar todas as OS distintas que têm requisições abertas
                ordens_servico = session.query(
                    Requisicao.ordem_servico
                ).filter(
                    Requisicao.status == 'Aberta'
                ).distinct().all()

                self.os_list.clear()
                for os, in ordens_servico:
                    self.os_list.addItem(os)

                self.os_count_label.setText(f'({self.os_list.count()} OS)')

        except Exception as e:
            logging.error(f"Erro ao carregar ordens de serviço: {str(e)}")

    def os_selecionada(self, item):
        ordem_servico = item.text()
        self.preencher_materiais_da_ordem(ordem_servico)

    def preencher_materiais_da_ordem(self, ordem_servico):
        if not ordem_servico:
            return

        try:
            self.tabela_materiais.setRowCount(0)
            with session_scope() as session:
                # Buscar apenas requisições ABERTAS para esta OS
                requisicoes = session.query(Requisicao).filter(
                    Requisicao.ordem_servico == ordem_servico,
                    Requisicao.status == 'Aberta'
                ).all()

                # Dicionário para consolidar materiais usando uma chave composta
                materiais_consolidados = {}

                # Primeiro, somar todas as requisições ativas
                for req in requisicoes:
                    key = (req.produto_id, req.patrimonio)
                    quantidade_inicial = float(req.quantidade)

                    if key in materiais_consolidados:
                        materiais_consolidados[key]['quantidade_requisitada'] += quantidade_inicial
                    else:
                        materiais_consolidados[key] = {
                            'quantidade_requisitada': quantidade_inicial,
                            'nome': req.produto_nome,
                            'unidade_medida': req.unidade_medida,
                            'patrimonio': req.patrimonio,
                            'quantidade_devolvida': 0
                        }

                # Buscar todas as devoluções
                devolucoes = session.query(Devolucao).filter(
                    Devolucao.ordem_servico == ordem_servico
                ).all()

                # Subtrair as devoluções
                for dev in devolucoes:
                    key = (dev.produto_id, dev.patrimonio)
                    if key in materiais_consolidados:
                        materiais_consolidados[key]['quantidade_devolvida'] += float(dev.quantidade)

                # Adicionar à tabela apenas materiais que ainda têm saldo para devolução
                for (produto_id, patrimonio), info in materiais_consolidados.items():
                    quantidade_disponivel = info['quantidade_requisitada'] - info['quantidade_devolvida']

                    if quantidade_disponivel > 0:
                        patrimonio_display = patrimonio if patrimonio else "N/A"

                        # Criar objeto temporário com informações
                        req_temp = type('Requisicao', (), {
                            'produto_id': produto_id,
                            'produto_nome': info['nome'],
                            'quantidade_requisitada': info['quantidade_requisitada'],
                            'quantidade': quantidade_disponivel,
                            'quantidade_devolvida': info['quantidade_devolvida'],
                            'unidade_medida': info['unidade_medida'],
                            'patrimonio': patrimonio_display
                        })

                        self.adicionar_linha_tabela(req_temp, quantidade_disponivel)

        except Exception as e:
            logging.error(f"Erro ao preencher materiais: {str(e)}")
            traceback.print_exc()
            QtWidgets.QMessageBox.warning(self, 'Erro', f'Erro ao preencher materiais: {str(e)}')

    def adicionar_linha_tabela(self, requisicao, quantidade_disponivel):
        row = self.tabela_materiais.rowCount()
        self.tabela_materiais.insertRow(row)

        # Colunas básicas
        self.tabela_materiais.setItem(row, 0, QtWidgets.QTableWidgetItem(str(requisicao.produto_id)))
        self.tabela_materiais.setItem(row, 1, QtWidgets.QTableWidgetItem(requisicao.produto_nome))

        # Quantidade
        quantidade_item = QtWidgets.QTableWidgetItem(
            f"Disponível: {quantidade_disponivel:.2f}\n"
            f"Total Retirado: {requisicao.quantidade_requisitada:.2f}\n"
            f"Já Devolvido: {requisicao.quantidade_devolvida:.2f}"
        )
        quantidade_item.setTextAlignment(QtCore.Qt.AlignCenter)
        self.tabela_materiais.setItem(row, 2, quantidade_item)

        # Patrimônio
        patrimonio_text = requisicao.patrimonio if requisicao.patrimonio else "N/A"
        self.tabela_materiais.setItem(row, 3, QtWidgets.QTableWidgetItem(patrimonio_text))

        # Campos de quantidade para retorno
        for col in range(4, 8):
            quantidade_edit = QtWidgets.QLineEdit()
            quantidade_edit.setPlaceholderText("0")
            quantidade_edit.setValidator(QtGui.QRegExpValidator(QtCore.QRegExp(r'^(\d+(\.\d{1,2})?)?$')))

            # Se não há quantidade disponível para retorno, desabilitar o campo
            if quantidade_disponivel <= 0:
                quantidade_edit.setEnabled(False)
                quantidade_edit.setPlaceholderText("Retornado")

            def criar_validador(current_row, current_col):
                def validador(text):
                    try:
                        quantidade_disponivel_texto = \
                            self.tabela_materiais.item(current_row, 2).text().split('\n')[0].split(': ')[1]
                        quantidade_disponivel = float(quantidade_disponivel_texto)
                        valor = float(text) if text else 0
                        if valor > quantidade_disponivel:
                            widget = self.tabela_materiais.cellWidget(current_row, current_col)
                            widget.setText(f"{quantidade_disponivel:.2f}")
                    except (ValueError, IndexError):
                        widget = self.tabela_materiais.cellWidget(current_row, current_col)
                        widget.clear()

                return validador

            quantidade_edit.textChanged.connect(criar_validador(row, col))
            self.tabela_materiais.setCellWidget(row, col, quantidade_edit)

        # Horário de retorno
        horario_retorno = QtWidgets.QLabel("-")
        horario_retorno.setAlignment(QtCore.Qt.AlignCenter)
        self.tabela_materiais.setCellWidget(row, 8, horario_retorno)

        # Aplicar estilo baseado no status
        if quantidade_disponivel <= 0:
            for col in range(self.tabela_materiais.columnCount()):
                item = self.tabela_materiais.item(row, col)
                if item:
                    item.setBackground(QtGui.QColor(200, 200, 200))  # Cinza claro para itens totalmente devolvidos

    def validar_campo_quantidade(self, row, col, text):
        """Validar e ajustar a quantidade em tempo real"""
        try:
            # Obter a quantidade disponível da linha
            quantidade_disponivel_text = self.tabela_materiais.item(row, 2).text().split('\n')[0].split(': ')[1]
            quantidade_disponivel = float(quantidade_disponivel_text)

            # Converter texto para float, tratando string vazia
            valor = float(text) if text else 0

            # Validar se o valor não ultrapassa a quantidade disponível
            if valor > quantidade_disponivel:
                # Se ultrapassar, truncar para o máximo disponível
                widget = self.tabela_materiais.cellWidget(row, col)
                widget.setText(f"{quantidade_disponivel:.2f}")
        except (ValueError, IndexError):
            # Em caso de entrada inválida, limpar o campo
            widget = self.tabela_materiais.cellWidget(row, col)
            widget.clear()

    def validar_quantidades(self, row):
        try:
            # Parse da quantidade disponível diretamente do texto da célula
            quantidade_disponivel_texto = self.tabela_materiais.item(row, 2).text()
            linhas = quantidade_disponivel_texto.split('\n')
            quantidade_disponivel = float(linhas[0].split(': ')[1])

            logging.info(f"Quantidade disponível para a linha {row}: {quantidade_disponivel}")

            soma = 0

            # Verifica todas as colunas de quantidade (não utilizado, defeito, dano operacional)
            for col in range(5, 9):  # Corrigido o intervalo de colunas
                widget = self.tabela_materiais.cellWidget(row, col)
                logging.info(f"Verificando coluna {col}")

                if isinstance(widget, QtWidgets.QLineEdit) and widget.text():
                    try:
                        valor = float(widget.text().strip())
                        logging.info(f"Valor na coluna {col}: {valor}")

                        if valor < 0:
                            logging.warning(f"Quantidade negativa na coluna {col}")
                            QtWidgets.QMessageBox.warning(self, 'Erro', 'As quantidades não podem ser negativas.')
                            widget.clear()
                            return False

                        soma += valor
                        logging.info(f"Soma acumulada: {soma}")
                    except ValueError:
                        logging.warning(f"Erro ao converter valor na coluna {col}")
                        widget.clear()
                        continue

            # Se tentar retornar mais que o disponível
            if soma > quantidade_disponivel:
                logging.warning(f"Soma ({soma}) excede quantidade disponível ({quantidade_disponivel})")
                QtWidgets.QMessageBox.warning(self, 'Erro',
                                              f'A soma das quantidades de retorno ({soma}) não pode exceder a quantidade disponível ({quantidade_disponivel}).')
                return False

            logging.info("Validação de quantidades concluída com sucesso")
            return True

        except Exception as e:
            logging.error(f"Erro inesperado na validação de quantidades: {str(e)}")
            return False
    def preencher_nome_produto(self):
        """ Preenche o nome do produto com base no código digitado. """
        codigo_produto = self.codigo_produto_input.text()
        if codigo_produto:
            with session_scope() as session:
                material = session.query(Material).filter_by(id=codigo_produto).first()
            if material:
                self.nome_produto_input.setCurrentText(f"{material.nome} ({material.id})")
            else:
                self.nome_produto_input.setCurrentText("Selecione um material")

    def adicionar_produto(self):
        ordem_servico = self.ordem_servico_input.currentText()
        codigo_produto = self.codigo_produto_input.text()
        nome_produto = self.nome_produto_input.currentText()
        quantidade = self.quantidade_input.text()
        motivo_retorno = self.motivo_retorno_input.text()

        if not nome_produto.startswith("Selecione"):
            nome_produto = nome_produto.split(' (')[0]

        if codigo_produto and nome_produto and quantidade and motivo_retorno:
            # Verificar se o produto já existe na tabela
            for row in range(self.tabela_materiais.rowCount()):
                if self.tabela_materiais.item(row, 0).text() == codigo_produto:
                    # Atualizar quantidade e motivo se o produto já existe
                    self.tabela_materiais.setItem(row, 2, QtWidgets.QTableWidgetItem(quantidade))
                    self.tabela_materiais.setItem(row, 3, QtWidgets.QTableWidgetItem(motivo_retorno))
                    break
            else:
                # Adicionar novo produto se não existir
                row = self.tabela_materiais.rowCount()
                self.tabela_materiais.insertRow(row)
                self.tabela_materiais.setItem(row, 0, QtWidgets.QTableWidgetItem(codigo_produto))
                self.tabela_materiais.setItem(row, 1, QtWidgets.QTableWidgetItem(nome_produto))
                self.tabela_materiais.setItem(row, 2, QtWidgets.QTableWidgetItem(quantidade))
                self.tabela_materiais.setItem(row, 3, QtWidgets.QTableWidgetItem(motivo_retorno))

            # Limpar campos após adicionar
            self.codigo_produto_input.clear()
            self.quantidade_input.clear()
            self.nome_produto_input.setCurrentIndex(0)
            self.motivo_retorno_input.clear()
        else:
            QtWidgets.QMessageBox.warning(self, 'Erro', 'Todos os campos são obrigatórios.')

    def retornar_material_com_excecao(self):  # Método corrigido e implementado
        try:
            self.retornar_material()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao retornar o material: {str(e)}')

    def retornar_material(self):
        ordem_servico = self.os_list.currentItem().text() if self.os_list.currentItem() else None
        if not ordem_servico:
            QtWidgets.QMessageBox.warning(self, 'Erro', 'Selecione uma Ordem de Serviço.')
            return

        materiais_retornados = []
        linhas_para_remover = []
        motivos = [
            "Material não utilizado",
            "Defeito no material",
            "Material com dano operacional",
            "Devolução"
        ]

        try:
            with session_scope() as session:
                username = SessaoUsuario.get_usuario()
                if not username:
                    raise ValueError("Usuário não está logado corretamente!")

                # Verificar apenas os materiais que foram modificados
                materiais_modificados = False
                for row in range(self.tabela_materiais.rowCount()):
                    # Verifica se algum campo de quantidade foi preenchido
                    quantidade_total = 0
                    for col in range(4, 8):
                        widget = self.tabela_materiais.cellWidget(row, col)
                        if isinstance(widget, QtWidgets.QLineEdit) and widget.text().strip():
                            quantidade_total += float(widget.text().strip())

                    if quantidade_total > 0:
                        materiais_modificados = True
                        if not self.validar_quantidades(row):
                            return

                        codigo_produto = self.tabela_materiais.item(row, 0).text()
                        nome_produto = self.tabela_materiais.item(row, 1).text()
                        quantidade_disponivel_texto = self.tabela_materiais.item(row, 2).text()
                        linhas = quantidade_disponivel_texto.split('\n')
                        quantidade_disponivel = float(linhas[0].split(': ')[1])
                        total_retirado = float(linhas[1].split(': ')[1])
                        ja_devolvido = float(linhas[2].split(': ')[1])
                        patrimonio = self.tabela_materiais.item(row, 3).text()
                        quantidade_total_retorno = 0
                        retornos = []

                        # Emitir sinal para cada material retornado
                        self.material_retornado.emit(ordem_servico, codigo_produto, patrimonio)

                        # Processar cada tipo de retorno
                        for col in range(4, 8):
                            widget = self.tabela_materiais.cellWidget(row, col)
                            if isinstance(widget, QtWidgets.QLineEdit) and widget.text().strip():
                                try:
                                    quantidade = float(widget.text().strip())
                                    if quantidade > 0:
                                        motivo = motivos[col - 4]
                                        retornos.append((quantidade, motivo))
                                        quantidade_total_retorno += quantidade
                                except ValueError:
                                    continue

                        # Processar os retornos
                        if retornos:
                            for quantidade, motivo in retornos:
                                if self.registrar_retorno(
                                        session,
                                        ordem_servico,
                                        codigo_produto,
                                        nome_produto,
                                        quantidade,
                                        motivo,
                                        patrimonio
                                ):
                                    self.atualizar_estoque(session, codigo_produto, quantidade)
                                    materiais_retornados.append(
                                        f"{nome_produto} ({quantidade:.2f} - {motivo})"
                                    )

                            # Atualizar quantidades na tabela
                            nova_quantidade_devolvida = ja_devolvido + quantidade_total_retorno
                            nova_quantidade_disponivel = total_retirado - nova_quantidade_devolvida

                            # Se ainda houver quantidade disponível, atualizar a linha
                            if nova_quantidade_disponivel > 0:
                                novo_texto_quantidade = (
                                    f"Disponível: {nova_quantidade_disponivel:.2f}\n"
                                    f"Total Retirado: {total_retirado:.2f}\n"
                                    f"Já Devolvido: {nova_quantidade_devolvida:.2f}"
                                )
                                quantidade_item = QtWidgets.QTableWidgetItem(novo_texto_quantidade)
                                quantidade_item.setTextAlignment(QtCore.Qt.AlignCenter)
                                self.tabela_materiais.setItem(row, 2, quantidade_item)
                                self.atualizar_linha_tabela(row)
                            else:
                                linhas_para_remover.append(row)

                if materiais_modificados:
                    session.commit()

                    # Remover apenas as linhas que não têm mais quantidade disponível
                    for row in sorted(linhas_para_remover, reverse=True):
                        self.tabela_materiais.removeRow(row)

                    # Mostrar mensagem de sucesso
                    if materiais_retornados:
                        QtWidgets.QMessageBox.information(
                            self,
                            'Sucesso',
                            'Materiais retornados com sucesso:\n' + '\n'.join(materiais_retornados)
                        )

                    # Atualizar a OS atual se ainda houver linhas na tabela
                    if self.tabela_materiais.rowCount() > 0:
                        current_os = self.os_list.currentItem()
                        if current_os:
                            self.os_selecionada(current_os)

                else:
                    QtWidgets.QMessageBox.warning(self, 'Aviso', 'Nenhuma quantidade foi informada para retorno.')

        except Exception as e:
            logging.error(f"Erro ao retornar material: {str(e)}")
            QtWidgets.QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao retornar o material: {str(e)}')

    def atualizar_linha_tabela(self, row):
        """Atualiza uma linha específica da tabela após um retorno parcial"""
        try:
            quantidade_item = self.tabela_materiais.item(row, 2)
            if quantidade_item:
                texto_atual = quantidade_item.text()
                linhas = texto_atual.split('\n')

                quantidade_disponivel = float(linhas[0].split(': ')[1])
                total_retirado = float(linhas[1].split(': ')[1])
                ja_devolvido = float(linhas[2].split(': ')[1])

                # Limpar os campos de quantidade após o retorno
                for col in range(4, 8):
                    widget = self.tabela_materiais.cellWidget(row, col)
                    if isinstance(widget, QtWidgets.QLineEdit):
                        widget.clear()

                # Atualizar o horário de retorno
                horario_widget = self.tabela_materiais.cellWidget(row, 8)
                if isinstance(horario_widget, QtWidgets.QLabel):
                    horario_widget.setText(datetime.now().strftime('%H:%M:%S'))

        except Exception as e:
            logging.error(f"Erro ao atualizar linha da tabela: {str(e)}")
    def atualizar_estoque(self, session, codigo_produto, quantidade):
        try:
            estoque = session.query(Estoque).join(Material).filter(
                Material.id == codigo_produto).with_for_update().first()
            if estoque:
                estoque.quantidade += quantidade
                logging.info(f"Estoque atualizado. Produto: {codigo_produto}, Quantidade adicionada: {quantidade}")
            else:
                logging.error(f"Estoque não encontrado para o código do produto {codigo_produto}")
                raise ValueError(f"Estoque não encontrado para o código do produto {codigo_produto}")
        except Exception as e:
            logging.error(f"Ocorreu um erro ao atualizar o estoque: {str(e)}")
            raise ValueError(f"Ocorreu um erro ao atualizar o estoque: {str(e)}")

    def registrar_retorno(self, session, ordem_servico, codigo_produto, nome_produto, quantidade, motivo_retorno,
                          patrimonio):
        try:
            # Ajuste do patrimônio para consulta
            patrimonio_consulta = None if patrimonio == "N/A" else patrimonio

            # Log de início do registro de retorno
            logging.info(
                f"Registrando retorno - OS: {ordem_servico}, Produto: {nome_produto}, Quantidade: {quantidade}")

            # Obter o usuário atual que está fazendo o retorno
            username = SessaoUsuario.get_usuario()
            if not username:
                raise ValueError("Usuário não está logado corretamente!")

            # Calcular o total requisitado para este produto específico na OS
            query_requisitado = session.query(func.sum(Requisicao.quantidade)).filter(
                Requisicao.ordem_servico == ordem_servico,
                Requisicao.produto_id == codigo_produto,
                Requisicao.status != 'Fechada'
            )

            # Filtrar por patrimônio, se aplicável
            if patrimonio_consulta is None:
                query_requisitado = query_requisitado.filter(
                    (Requisicao.patrimonio.is_(None) | (Requisicao.patrimonio == ""))
                )
            else:
                query_requisitado = query_requisitado.filter(
                    Requisicao.patrimonio == patrimonio_consulta
                )

            total_requisitado = query_requisitado.scalar() or 0
            logging.info(f"Total requisitado: {total_requisitado}")

            # Calcular o total já devolvido
            query_devolvido = session.query(func.sum(Devolucao.quantidade)).filter(
                Devolucao.ordem_servico == ordem_servico,
                Devolucao.produto_id == codigo_produto
            )

            # Filtrar por patrimônio, se aplicável
            if patrimonio_consulta is None:
                query_devolvido = query_devolvido.filter(
                    (Devolucao.patrimonio.is_(None) | (Devolucao.patrimonio == ""))
                )
            else:
                query_devolvido = query_devolvido.filter(
                    Devolucao.patrimonio == patrimonio_consulta
                )

            total_devolvido = query_devolvido.scalar() or 0
            logging.info(f"Total devolvido: {total_devolvido}")

            # Quantidade disponível para devolução
            quantidade_disponivel = total_requisitado - total_devolvido
            logging.info(f"Quantidade disponível para devolução: {quantidade_disponivel}")

            if quantidade > quantidade_disponivel:
                logging.warning(
                    f"Quantidade de devolução ({quantidade}) excede quantidade disponível ({quantidade_disponivel})")
                raise ValueError(
                    f"A quantidade de devolução solicitada ({quantidade}) não pode exceder "
                    f"a quantidade disponível para devolução ({quantidade_disponivel})"
                )

            # Criar nova devolução usando o usuário atual
            devolucao = Devolucao(
                ordem_servico=ordem_servico,
                produto_id=codigo_produto,
                produto_nome=nome_produto,
                quantidade=quantidade,
                data_devolucao=datetime.now(),
                motivo_retorno=motivo_retorno,
                usuario_fechou=username,
                patrimonio=patrimonio_consulta
            )
            session.add(devolucao)
            logging.info("Devolução registrada com sucesso")

            return True

        except Exception as e:
            logging.error(f"Erro ao registrar devolução: {str(e)}")
            logging.error(f"Detalhes: OS={ordem_servico}, produto={codigo_produto}, patrimonio={patrimonio}")
            raise ValueError(f"Ocorreu um erro ao registrar a devolução: {str(e)}")
    def atualizar_tabela_interface(self, codigo_produto, horario_atual, usuario_fechou):
        for row in range(self.tabela_materiais.rowCount()):
            if self.tabela_materiais.item(row, 0).text() == str(codigo_produto):
                horario_widget = self.tabela_materiais.cellWidget(row, 5)
                usuario_widget = self.tabela_materiais.cellWidget(row, 6)

                if isinstance(horario_widget, QtWidgets.QLabel):
                    horario_widget.setText(horario_atual.strftime("%H:%M:%S"))
                else:
                    novo_horario_widget = QtWidgets.QLabel(horario_atual.strftime("%H:%M:%S"))
                    self.tabela_materiais.setCellWidget(row, 5, novo_horario_widget)

                if isinstance(usuario_widget, QtWidgets.QLabel):
                    usuario_widget.setText(usuario_fechou or "N/A")
                else:
                    novo_usuario_widget = QtWidgets.QLabel(usuario_fechou or "N/A")
                    self.tabela_materiais.setCellWidget(row, 6, novo_usuario_widget)

                break

    def gerar_pdf_comparativo(self, ordem_servico, materiais_retornados):
        """
        Gera um PDF comparativo entre materiais retirados e devolvidos

        Args:
            ordem_servico: número da OS
            materiais_retornados: lista de materiais que foram retornados
        """
        try:
            with session_scope() as session:
                # Buscar todas as requisições da OS
                requisicoes = session.query(Requisicao).filter(
                    Requisicao.ordem_servico == ordem_servico
                ).all()

                # Buscar todas as devoluções da OS
                devolucoes = session.query(Devolucao).filter(
                    Devolucao.ordem_servico == ordem_servico
                ).all()

                # Criar dicionário para consolidar informações por material
                materiais_info = {}

                # Processar requisições
                for req in requisicoes:
                    key = (req.produto_id, req.patrimonio)
                    if key not in materiais_info:
                        materiais_info[key] = {
                            'nome': req.produto_nome,
                            'patrimonio': req.patrimonio or 'N/A',
                            'quantidade_retirada': 0,
                            'quantidade_devolvida': 0,
                            'unidade_medida': req.unidade_medida,
                            'local_retirada': req.local_retirada,
                            'tecnico': req.nome_tecnico
                        }
                    materiais_info[key]['quantidade_retirada'] += req.quantidade

                # Processar devoluções
                for dev in devolucoes:
                    key = (dev.produto_id, dev.patrimonio)
                    if key in materiais_info:
                        materiais_info[key]['quantidade_devolvida'] += dev.quantidade

                # Criar o PDF
                pdf = PDF()
                pdf.add_page()

                # Informações do cabeçalho
                primeira_req = requisicoes[0] if requisicoes else None
                if primeira_req:
                    pdf.set_font('Arial', 'B', 10)
                    pdf.cell(0, 10, f'Ordem de Serviço: {ordem_servico}', 1, 1, 'L')
                    pdf.cell(0, 10, f'Técnico Responsável: {primeira_req.nome_tecnico}', 1, 1, 'L')
                    pdf.cell(0, 10, f'Local de Utilização: {primeira_req.local_retirada}', 1, 1, 'L')
                    pdf.cell(0, 10, f'Data do Retorno: {datetime.now().strftime("%d/%m/%Y %H:%M")}', 1, 1, 'L')
                    pdf.ln(10)

                # Configurar larguras das colunas
                pdf.set_font('Arial', 'B', 8)
                col_widths = {
                    'material': 80,
                    'patrimonio': 25,
                    'retirado': 25,
                    'devolvido': 25,
                    'pendente': 25
                }

                # Cabeçalhos da tabela
                pdf.cell(col_widths['material'], 10, "Material", 1, 0, 'C')
                pdf.cell(col_widths['patrimonio'], 10, "Patrimônio", 1, 0, 'C')
                pdf.cell(col_widths['retirado'], 10, "Retirado", 1, 0, 'C')
                pdf.cell(col_widths['devolvido'], 10, "Devolvido", 1, 0, 'C')
                pdf.cell(col_widths['pendente'], 10, "Pendente", 1, 1, 'C')

                # Dados dos materiais
                pdf.set_font('Arial', '', 8)
                for info in materiais_info.values():
                    pendente = info['quantidade_retirada'] - info['quantidade_devolvida']

                    # Calcular altura necessária para o nome do material
                    texto_width = pdf.get_string_width(info['nome'])
                    linhas_necessarias = max(1, int(texto_width / (col_widths['material'] - 4)) + 1)
                    altura_linha = 5
                    altura_total = max(altura_linha, linhas_necessarias * altura_linha)

                    # Salvar posição inicial
                    x_inicial = pdf.get_x()
                    y_inicial = pdf.get_y()

                    # Desenhar células
                    pdf.multi_cell(col_widths['material'], altura_linha, info['nome'], 1, 'L')
                    pdf.set_xy(x_inicial + col_widths['material'], y_inicial)
                    pdf.cell(col_widths['patrimonio'], altura_total, info['patrimonio'], 1, 0, 'C')
                    pdf.cell(col_widths['retirado'], altura_total, f"{info['quantidade_retirada']:.2f}", 1, 0, 'C')
                    pdf.cell(col_widths['devolvido'], altura_total, f"{info['quantidade_devolvida']:.2f}", 1, 0, 'C')
                    pdf.cell(col_widths['pendente'], altura_total, f"{pendente:.2f}", 1, 1, 'C')

                # Adicionar informações de retorno atual
                pdf.ln(10)
                pdf.set_font('Arial', 'B', 10)
                pdf.cell(0, 10, 'Detalhes do Retorno Atual:', 0, 1, 'L')
                pdf.set_font('Arial', '', 10)
                for material in materiais_retornados:
                    pdf.cell(0, 8, f"• {material}", 0, 1, 'L')

                # Gerar nome do arquivo
                nome_arquivo = f"retorno_os_{ordem_servico}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                caminho_temp = os.path.join(tempfile.gettempdir(), nome_arquivo)

                # Salvar e abrir o PDF
                pdf.output(caminho_temp)
                QDesktopServices.openUrl(QUrl.fromLocalFile(caminho_temp))
                return True

        except Exception as e:
            logging.error(f"Erro ao gerar PDF comparativo: {str(e)}")
            raise ValueError(f"Erro ao gerar PDF comparativo: {str(e)}")

    def limpar_campos(self):
        self.ordem_servico_input.clear()
        self.tabela_materiais.setRowCount(0)
        self.carregar_ordens_servico()  # Recarrega a lista de OS disponíveis


class PDFRetorno(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'Poder Judiciário do Estado do Rio de Janeiro', 0, 1, 'C')
        self.cell(0, 10, 'Departamento de Segurança Eletrônica e de Telecomunicações', 0, 1, 'C')
        self.cell(0, 10, 'Setor de Controle de Materiais', 0, 1, 'C')
        self.ln(10)
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'RETORNO DE MATERIAIS', 0, 1, 'C')

    def footer(self):
        self.set_y(-40)
        self.set_font('Arial', 'B', 10)
        self.cell(0, 10, 'Assinaturas:', 0, 1, 'L')
        self.cell(0, 10, 'Técnico Responsável: ______________________________________', 0, 1, 'L')
        self.cell(0, 10, 'Supervisor Técnico:  _______________________________________', 0, 1, 'L')
        self.cell(0, 10, 'Serviço de Controle de Materiais: ____________________________', 0, 1, 'L')

    def imprimir_retorno(self, ordem_servico, requisicoes, devolucoes, nome_usuario):
        """
        Gera o relatório de retorno com informações da retirada e devolução

        Args:
            ordem_servico: número da OS
            requisicoes: lista de requisições da OS
            devolucoes: lista de devoluções da OS
            nome_usuario: nome completo do usuário que fez o retorno
        """
        self.add_page()

        # Informações básicas da OS
        if requisicoes:
            primeira_req = requisicoes[0]
            self.set_font('Arial', 'B', 10)
            self.cell(0, 10, f'Ordem de Serviço: {ordem_servico}', 1, 1, 'L')
            self.cell(0, 10, f'Técnico Responsável: {primeira_req.nome_tecnico}', 1, 1, 'L')
            self.cell(0, 10, f'Local de Utilização: {primeira_req.local_retirada}', 1, 1, 'L')
            self.cell(0, 10, f'Usuário do Sistema: {nome_usuario}', 1, 1, 'L')  # Nome do usuário adicionado
            self.cell(0, 10, f'Data do Relatório: {datetime.now().strftime("%d/%m/%Y %H:%M")}', 1, 1, 'L')
        self.ln(10)

        # Cabeçalho da tabela
        self.set_font('Arial', 'B', 8)
        self.cell(15, 10, "ID", 1, 0, 'C')
        self.cell(80, 10, "Material", 1, 0, 'C')
        self.cell(20, 10, "Retirado", 1, 0, 'C')
        self.cell(20, 10, "Retornado", 1, 0, 'C')
        self.cell(20, 10, "Pendente", 1, 0, 'C')
        self.cell(25, 10, "Patrimônio", 1, 1, 'C')

        # Dicionário para consolidar informações
        materiais_info = {}

        # Processar requisições
        for req in requisicoes:
            key = (req.produto_id, req.patrimonio)
            if key not in materiais_info:
                materiais_info[key] = {
                    'id': req.produto_id,
                    'nome': req.produto_nome,
                    'patrimonio': req.patrimonio or 'N/A',
                    'retirado': 0,
                    'retornado': 0
                }
            materiais_info[key]['retirado'] += req.quantidade

        # Processar devoluções
        for dev in devolucoes:
            key = (dev.produto_id, dev.patrimonio)
            if key in materiais_info:
                materiais_info[key]['retornado'] += dev.quantidade

        # Imprimir dados
        self.set_font('Arial', '', 8)
        for info in materiais_info.values():
            pendente = info['retirado'] - info['retornado']

            # Calcular altura necessária para o texto
            altura_linha = 6
            self.cell(15, altura_linha, str(info['id']), 1, 0, 'C')
            self.cell(80, altura_linha, info['nome'], 1, 0, 'L')
            self.cell(20, altura_linha, f"{info['retirado']:.2f}", 1, 0, 'C')
            self.cell(20, altura_linha, f"{info['retornado']:.2f}", 1, 0, 'C')
            self.cell(20, altura_linha, f"{pendente:.2f}", 1, 0, 'C')
            self.cell(25, altura_linha, info['patrimonio'], 1, 1, 'C')