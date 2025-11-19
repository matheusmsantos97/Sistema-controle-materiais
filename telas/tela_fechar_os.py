import logging
import math
from collections import defaultdict
from datetime import datetime

import bcrypt
from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, \
    QMessageBox, QFrame, QLineEdit, QDialog, QListWidget, QListWidgetItem, QHeaderView
from PyQt5.QtCore import Qt
from sqlalchemy import func

from banco_de_dados import Requisicao, Devolucao, Usuario
from database_config import session_scope
from sqlalchemy.exc import SQLAlchemyError
from sessao_usuario import SessaoUsuario

class TelaFecharOS(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Fechar Ordem de Serviço')
        self.os_selecionada = None
        self.init_ui()
        self.load_open_os()
        self.showMaximized()

        # Conectar o evento de redimensionamento
        self.resizeEvent = self.on_resize

    def on_resize(self, event):
        self.adjust_header_height()
        super().resizeEvent(event)

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(20, 20, 20, 20)
        self.resizeEvent = lambda event: self.adjust_header_height()

        # Cabeçalho
        header_frame = QFrame(self)
        header_frame.setStyleSheet("background-color: #2c3e50; color: white; border-radius: 10px;")
        header_layout = QHBoxLayout(header_frame)

        logo_label = QLabel("🔧")
        logo_label.setStyleSheet("font-size: 40px;")
        header_layout.addWidget(logo_label)

        title_label = QLabel("Fechar Ordem de Serviço")
        title_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        main_layout.addWidget(header_frame)

        # Área de Resumo
        summary_frame = QFrame(self)
        summary_frame.setStyleSheet("background-color: #ecf0f1; border-radius: 10px;")
        summary_layout = QHBoxLayout(summary_frame)

        self.total_os_label = QLabel("Total de OS Abertas: 0")
        summary_layout.addWidget(self.total_os_label)

        summary_layout.addStretch()

        main_layout.addWidget(summary_frame)

        # Barra de Pesquisa
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Pesquisar por OS...")
        self.search_input.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 5px;")
        search_layout.addWidget(self.search_input)

        search_button = QPushButton("Buscar")
        search_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 8px 15px;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        search_button.clicked.connect(self.search_items)
        search_layout.addWidget(search_button)

        main_layout.addLayout(search_layout)

        # Lista de OS
        self.os_list = QListWidget()
        self.os_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                background-color: white;
            }
            QListWidget::item {
                padding: 5px;
            }
            QListWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        self.os_list.itemClicked.connect(self.show_os_details)
        main_layout.addWidget(self.os_list)

        # Detalhes da OS
        # Detalhes da OS
        self.details_frame = QFrame()
        self.details_frame.setStyleSheet("background-color: #ecf0f1; border-radius: 10px; padding: 10px;")
        self.details_frame.setVisible(False)
        details_layout = QVBoxLayout(self.details_frame)

        self.details_label = QLabel("Detalhes da OS:")
        details_layout.addWidget(self.details_label)

        self.materials_table = QTableWidget()
        self.materials_table.setColumnCount(4)
        self.materials_table.setHorizontalHeaderLabels(['Material', 'Qtd Utilizada', 'Qtd Devolvida', 'Status'])
        self.materials_table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                background-color: white;
            }
            QHeaderView::section {
                background-color: #34495e;
                color: white;
                padding: 10px;
                border: 1px solid #2c3e50;
                font-weight: bold;
                font-size: 14px;  /* Aumentado o tamanho da fonte */
            }
        """)

        # Configurar o cabeçalho da tabela
        header = self.materials_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setStretchLastSection(True)
        header.setDefaultAlignment(Qt.AlignCenter)
        header.setDefaultSectionSize(250)  # Aumentado para dar mais espaço

        # Configurar os itens do cabeçalho
        for column, label in enumerate(['Material', 'Qtd Utilizada', 'Qtd Devolvida', 'Status']):
            item = QTableWidgetItem(label)
            item.setTextAlignment(Qt.AlignCenter)
            item.setFlags(item.flags() | Qt.TextWordWrap)
            self.materials_table.setHorizontalHeaderItem(column, item)

        # Ajustar a altura do cabeçalho
        self.adjust_header_height()

        # Ajustar a altura do cabeçalho
        font_metrics = QtGui.QFontMetrics(header.font())
        text_height = font_metrics.height()
        screen_height = QtWidgets.QApplication.desktop().screenGeometry().height()
        header_height = max(text_height * 2, min(text_height * 3, screen_height * 0.05))
        header.setFixedHeight(int(header_height))

        details_layout.addWidget(self.materials_table)

        main_layout.addWidget(self.details_frame)

        # Botão para fechar OS
        self.btn_fechar_os = QPushButton("Fechar OS Selecionada")
        self.btn_fechar_os.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.btn_fechar_os.clicked.connect(self.fechar_os)
        self.btn_fechar_os.setVisible(False)
        main_layout.addWidget(self.btn_fechar_os, alignment=Qt.AlignCenter)

        # Rodapé
        footer_label = QLabel("© 2024 Sua Empresa. Todos os direitos reservados.")
        footer_label.setAlignment(Qt.AlignCenter)
        footer_label.setStyleSheet("color: #7f8c8d;")
        main_layout.addWidget(footer_label)

    def adjust_header_height(self):
        header = self.materials_table.horizontalHeader()

        # Obter as métricas da fonte
        font_metrics = QtGui.QFontMetrics(header.font())

        # Calcular a altura necessária para cada coluna
        max_height = 0
        for column in range(self.materials_table.columnCount()):
            content = self.materials_table.horizontalHeaderItem(column).text()
            width = header.sectionSize(column)
            rect = font_metrics.boundingRect(
                0, 0, width, 1000,
                Qt.AlignCenter | Qt.TextWordWrap,
                content
            )
            max_height = max(max_height, rect.height())

        # Adicionar padding e garantir uma altura mínima
        padding = 30  # Aumentado o padding
        min_height = font_metrics.height() * 3  # Garante pelo menos três linhas de texto
        header_height = max(max_height + padding, min_height)

        # Limitar a altura máxima a uma porcentagem da altura da tela
        screen_height = QtWidgets.QApplication.desktop().screenGeometry().height()
        max_allowed_height = int(screen_height * 0.2)  # 20% da altura da tela
        header_height = min(header_height, max_allowed_height)

        # Definir a altura do cabeçalho
        header.setFixedHeight(int(header_height))

        # Forçar a atualização visual
        self.materials_table.update()

    def load_open_os(self):
        try:
            with session_scope() as session:
                # Consulta modificada para agrupar por ordem_servico e selecionar a data mais recente
                open_os = session.query(
                    Requisicao.ordem_servico,
                    Requisicao.nome_tecnico,
                    func.max(Requisicao.data_requisicao).label('data_mais_recente')
                ).filter(
                    Requisicao.status != 'Fechada'
                ).group_by(
                    Requisicao.ordem_servico,
                    Requisicao.nome_tecnico
                ).order_by('data_mais_recente').all()  # Adiciona ordenação por data

            self.os_list.clear()
            for os, tecnico, data in open_os:
                item = QListWidgetItem(f"OS: {os} - Técnico: {tecnico} - Data: {data.strftime('%Y-%m-%d %H:%M:%S')}")
                item.setData(Qt.UserRole, os)
                self.os_list.addItem(item)

            self.total_os_label.setText(f"Total de OS Abertas: {len(open_os)}")

        except SQLAlchemyError as e:
            QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao carregar as OS abertas: {str(e)}')

    def show_os_details(self, item):
        os_number = item.data(Qt.UserRole)
        self.os_selecionada = os_number
        try:
            with session_scope() as session:
                # Buscar todas as requisições para esta OS
                requisicoes = session.query(Requisicao).filter_by(ordem_servico=os_number).all()

                # Criar um dicionário para armazenar as informações agregadas de cada material
                materiais_agregados = defaultdict(lambda: {"quantidade": 0, "devolvido": 0, "status": set()})

                for req in requisicoes:
                    material_key = (req.produto_id, req.produto_nome)
                    materiais_agregados[material_key]["quantidade"] += req.quantidade
                    materiais_agregados[material_key]["status"].add(req.status)

                    # Buscar devolução correspondente
                    devolucao = session.query(Devolucao).filter_by(
                        ordem_servico=req.ordem_servico,
                        produto_id=req.produto_id
                    ).first()

                    if devolucao:
                        materiais_agregados[material_key]["devolvido"] += devolucao.quantidade

                # Preencher a tabela com os dados agregados
                self.materials_table.setRowCount(len(materiais_agregados))
                for row, ((produto_id, produto_nome), info) in enumerate(materiais_agregados.items()):
                    self.materials_table.setItem(row, 0, QTableWidgetItem(produto_nome))
                    self.materials_table.setItem(row, 1, QTableWidgetItem(str(info["quantidade"])))
                    self.materials_table.setItem(row, 2, QTableWidgetItem(str(info["devolvido"])))
                    self.materials_table.setItem(row, 3, QTableWidgetItem(", ".join(info["status"])))

            self.materials_table.resizeColumnsToContents()
            self.details_frame.setVisible(True)
            self.btn_fechar_os.setVisible(True)
            self.details_label.setText(f"Detalhes da OS: {os_number}")

        except SQLAlchemyError as e:
            QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao carregar os detalhes da OS: {str(e)}')
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Ocorreu um erro inesperado: {str(e)}')

    def fechar_os(self):
        if not self.os_selecionada:
            QMessageBox.warning(self, 'Aviso', 'Por favor, selecione uma OS para fechar.')
            return

        reply = QMessageBox.question(self, 'Confirmar', f'Deseja realmente fechar a OS {self.os_selecionada}?',
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            senha, ok = QtWidgets.QInputDialog.getText(self, 'Senha', 'Digite a senha para confirmar:',
                                                       QtWidgets.QLineEdit.Password)
            if ok:
                if self.verificar_senha(senha):
                    try:
                        usuario_atual = SessaoUsuario.get_usuario()
                        data_fechamento = datetime.now()
                        logging.info(
                            f"Usuário {usuario_atual} fechando a OS: {self.os_selecionada} em {data_fechamento}")

                        with session_scope() as session:
                            # Atualizar todas as requisições associadas a esta OS
                            requisicoes = session.query(Requisicao).filter_by(ordem_servico=self.os_selecionada).all()
                            for req in requisicoes:
                                req.status = 'Fechada'
                                req.usuario_fechou = usuario_atual
                                req.data_fechamento = data_fechamento
                                req.observacao = f'Fechada por {usuario_atual} em {data_fechamento.strftime("%Y-%m-%d %H:%M:%S")}'

                            # Atualizar todas as devoluções associadas a esta OS
                            devolucoes = session.query(Devolucao).filter_by(ordem_servico=self.os_selecionada).all()
                            for dev in devolucoes:
                                dev.usuario_fechou = usuario_atual

                            session.commit()

                        QMessageBox.information(self, 'Sucesso',
                                                f'OS {self.os_selecionada} fechada com sucesso pelo usuário {usuario_atual} em {data_fechamento.strftime("%Y-%m-%d %H:%M:%S")}!')
                        self.load_open_os()
                        self.details_frame.setVisible(False)
                        self.btn_fechar_os.setVisible(False)
                        self.os_selecionada = None
                        self.notificar_atualizacao()
                    except SQLAlchemyError as e:
                        logging.error(f"Erro ao fechar a OS: {str(e)}")
                        QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao fechar a OS: {str(e)}')
                else:
                    QMessageBox.warning(self, 'Senha incorreta',
                                        'A senha fornecida está incorreta. A OS não foi fechada.')

    def verificar_senha(self, senha):
        try:
            # Pegar o username do usuário atual
            username = SessaoUsuario.get_usuario()
            if not username:
                logging.error("Nenhum usuário logado encontrado")
                return False

            with session_scope() as session:
                # Buscar o usuário pelo username
                usuario_db = session.query(Usuario).filter_by(username=username).first()
                if usuario_db:
                    return bcrypt.checkpw(senha.encode('utf-8'), usuario_db.senha.encode('utf-8'))
                else:
                    logging.error(f"Usuário {username} não encontrado no banco de dados")
                    return False

        except Exception as e:
            logging.error(f"Erro ao verificar senha: {str(e)}")
            return False

    def notificar_atualizacao(self):
        # Exemplo básico de notificação de atualização
        print("Notificação de atualização: A lista de OS foi atualizada.")

    def search_items(self):
        search_text = self.search_input.text().lower()
        for i in range(self.os_list.count()):
            item = self.os_list.item(i)
            if search_text in item.text().lower():
                item.setHidden(False)
            else:
                item.setHidden(True)