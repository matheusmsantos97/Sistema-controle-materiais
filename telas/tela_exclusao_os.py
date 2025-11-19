import logging
import os

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QMessageBox, QLabel, QLineEdit
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5 import QtWidgets

from sqlalchemy import func
from datetime import datetime

from database_config import session_scope
from banco_de_dados import Requisicao, Estoque, MovimentacaoEstoque, PDFArquivo, Devolucao
from telas.tela_procurar_pdf import TelaProcurarPDF
from utils import get_pdf_directory


class TelaExclusaoOS(QDialog):

    ordem_servico_removida = pyqtSignal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Exclusão de Ordens de Serviço')
        self.setWindowModality(Qt.ApplicationModal)
        self.setMinimumSize(1000, 600)
        self.initUI()
        self.carregar_requisicoes()

    def initUI(self):
        layout = QVBoxLayout(self)

        # Área de busca
        busca_layout = QHBoxLayout()
        self.busca_os = QLineEdit()
        self.busca_tecnico = QLineEdit()
        self.busca_os.setPlaceholderText("Buscar por OS...")
        self.busca_tecnico.setPlaceholderText("Buscar por Técnico...")

        busca_layout.addWidget(QLabel("OS:"))
        busca_layout.addWidget(self.busca_os)
        busca_layout.addWidget(QLabel("Técnico:"))
        busca_layout.addWidget(self.busca_tecnico)
        layout.addLayout(busca_layout)

        # Tabela de requisições
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(6)
        self.tabela.setHorizontalHeaderLabels([
            'OS', 'Técnico', 'Local', 'Data', 'Materiais', 'Status'
        ])
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela.setSelectionMode(QTableWidget.SingleSelection)
        layout.addWidget(self.tabela)

        # Botões
        btn_layout = QHBoxLayout()
        self.btn_excluir = QPushButton('Excluir OS')
        self.btn_fechar = QPushButton('Fechar')

        self.btn_excluir.clicked.connect(self.excluir_ordem_servico)
        self.btn_fechar.clicked.connect(self.close)

        btn_layout.addWidget(self.btn_excluir)
        btn_layout.addWidget(self.btn_fechar)
        layout.addLayout(btn_layout)

        # Conectar eventos de busca
        self.busca_os.textChanged.connect(self.filtrar_requisicoes)
        self.busca_tecnico.textChanged.connect(self.filtrar_requisicoes)

    def carregar_requisicoes(self):
        try:
            with session_scope() as session:
                requisicoes = session.query(
                    Requisicao.ordem_servico,
                    Requisicao.nome_tecnico,
                    Requisicao.local_retirada,
                    func.min(Requisicao.data_requisicao).label('data'),
                    func.string_agg(Requisicao.produto_nome, ', ').label('materiais'),
                    Requisicao.status
                ).filter(Requisicao.status == 'Aberta').group_by(
                    Requisicao.ordem_servico,
                    Requisicao.nome_tecnico,
                    Requisicao.local_retirada,
                    Requisicao.status
                ).order_by(func.min(Requisicao.data_requisicao).desc()).all()

                self.tabela.setRowCount(len(requisicoes))
                for i, req in enumerate(requisicoes):
                    self.tabela.setItem(i, 0, QTableWidgetItem(str(req.ordem_servico)))
                    self.tabela.setItem(i, 1, QTableWidgetItem(req.nome_tecnico))
                    self.tabela.setItem(i, 2, QTableWidgetItem(req.local_retirada))
                    self.tabela.setItem(i, 3, QTableWidgetItem(req.data.strftime("%d/%m/%Y %H:%M")))
                    self.tabela.setItem(i, 4, QTableWidgetItem(req.materiais))
                    self.tabela.setItem(i, 5, QTableWidgetItem(req.status))

        except Exception as e:
            logging.error(f"Erro ao carregar requisições: {str(e)}")
            QMessageBox.critical(self, "Erro", f"Erro ao carregar requisições: {str(e)}")

    def excluir_ordem_servico(self):
        row = self.tabela.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Aviso", "Selecione uma Ordem de Serviço para excluir!")
            return

        ordem_servico = self.tabela.item(row, 0).text()

        # Adicionar caixa de diálogo de confirmação
        resposta = QMessageBox.question(
            self,
            "Confirmar Exclusão",
            f"Tem certeza que deseja excluir a OS {ordem_servico}?\nEsta ação não pode ser desfeita!",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if resposta != QMessageBox.Yes:
            return  # Usuário cancelou a exclusão

        try:
            with session_scope() as session:
                # Fechar visualizador de PDF se estiver aberto
                for widget in QtWidgets.QApplication.topLevelWidgets():
                    if isinstance(widget, TelaProcurarPDF):
                        if widget.current_doc is not None:
                            widget.current_doc.close()
                            widget.current_doc = None
                        widget.image_label.clear()
                        widget.lista_pdfs.clear()

                # Deletar requisições e atualizar estoque
                requisicoes = session.query(Requisicao).filter_by(ordem_servico=ordem_servico).all()
                for req in requisicoes:
                    estoque = session.query(Estoque).filter_by(material_id=req.produto_id).first()
                    if estoque:
                        estoque.quantidade += req.quantidade
                        movimentacao = MovimentacaoEstoque(
                            material_id=req.produto_id,
                            tipo_movimento='Entrada',
                            quantidade=req.quantidade,
                            justificativa=f"Exclusão da OS {ordem_servico}",
                            data_movimentacao=datetime.now()
                        )
                        session.add(movimentacao)
                    session.delete(req)

                # Deletar devoluções
                devolucoes = session.query(Devolucao).filter_by(ordem_servico=ordem_servico).all()
                for dev in devolucoes:
                    session.delete(dev)

                # Deletar PDFs com tratamento para arquivos em uso
                pdfs = session.query(PDFArquivo).filter_by(ordem_servico=ordem_servico).all()
                for pdf in pdfs:
                    pdf_path = os.path.join(get_pdf_directory(), f"{pdf.id}_{pdf.nome_arquivo}")
                    if os.path.exists(pdf_path):
                        max_attempts = 3
                        attempt = 0
                        while attempt < max_attempts:
                            try:
                                os.remove(pdf_path)
                                break
                            except PermissionError:
                                attempt += 1
                                if attempt < max_attempts:
                                    import time
                                    time.sleep(1)  # Aguarda 1 segundo antes de tentar novamente
                                else:
                                    raise
                    session.delete(pdf)

                session.commit()
                self.ordem_servico_removida.emit(ordem_servico)
                self.carregar_requisicoes()

                QMessageBox.information(self, "Sucesso", f"OS {ordem_servico} completamente excluída do sistema.")

        except Exception as e:
            logging.error(f"Erro ao excluir OS: {str(e)}")
            QMessageBox.critical(self, "Erro", f"Erro ao excluir OS: {str(e)}")

    def filtrar_requisicoes(self):
        texto_os = self.busca_os.text().lower()
        texto_tecnico = self.busca_tecnico.text().lower()

        for row in range(self.tabela.rowCount()):
            os_item = self.tabela.item(row, 0).text().lower()
            tecnico_item = self.tabela.item(row, 1).text().lower()

            mostrar = (not texto_os or texto_os in os_item) and \
                      (not texto_tecnico or texto_tecnico in tecnico_item)

            self.tabela.setRowHidden(row, not mostrar)