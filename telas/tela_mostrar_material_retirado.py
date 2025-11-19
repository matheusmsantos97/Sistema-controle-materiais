import logging
import os
import subprocess
import tempfile
import atexit
from datetime import datetime

from PyQt5.QtGui import QDesktopServices
from fpdf import FPDF
from PyQt5.QtCore import QTimer, QUrl
from PyQt5 import QtWidgets, QtCore, QtGui, QtPrintSupport
from PyQt5.QtCore import Qt, QTimer, QEventLoop
from PyQt5.QtWidgets import (QTableWidgetItem, QLabel, QVBoxLayout, QHBoxLayout,
                             QWidget, QLineEdit, QPushButton, QFrame, QComboBox, QScrollArea, QGridLayout, QMessageBox)
from banco_de_dados import Requisicao, Material, Devolucao, PDFArquivo, Usuario
from sqlalchemy import func, distinct

from telas.tela_base import TelaBaseComESC
from database_config import session_scope
from utils import get_pdf_directory

# Tentar importar win32api apenas no Windows
try:
    from win32api import ShellExecute # type: ignore
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False

# Lista global para rastrear arquivos temporários
_temp_files_to_cleanup = []

def cleanup_temp_files():
    """Função para limpar arquivos temporários na saída do programa"""
    global _temp_files_to_cleanup
    for temp_file in _temp_files_to_cleanup:
        try:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
                logging.info(f"Arquivo temporário removido: {temp_file}")
        except Exception as e:
            logging.warning(f"Não foi possível remover arquivo temporário {temp_file}: {e}")
    _temp_files_to_cleanup.clear()

# Registrar função de limpeza para ser executada na saída
atexit.register(cleanup_temp_files)

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')


class TelaMateriaisRetirados(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Lista de Ordens de Serviço')
        self.last_update_time = None
        self.table = None
        self.timer = None
        self.details_window = None
        self.init_ui()
        self.load_data()
        self.start_auto_update()
        self.showMaximized()

    def closeEvent(self, event):
        """Sobrescrevendo o evento de fechamento para limpar recursos de forma segura"""
        try:
            # Verificar e parar o timer se ele existir e estiver ativo
            if hasattr(self, 'timer') and self.timer is not None:
                if self.timer.isActive():
                    self.timer.stop()
                self.timer = None

            # Fechar a janela de detalhes se estiver aberta
            if hasattr(self, 'details_window') and self.details_window is not None:
                self.details_window.close()
                self.details_window = None

            # Limpar arquivos temporários
            cleanup_temp_files()

        except Exception as e:
            logging.error(f"Erro ao fechar a tela: {str(e)}")
        finally:
            super().closeEvent(event)

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Cabeçalho
        header_frame = QFrame(self)
        header_frame.setStyleSheet("background-color: #2c3e50; color: white; border-radius: 10px;")
        header_layout = QHBoxLayout(header_frame)

        logo_label = QLabel("🏭")
        logo_label.setStyleSheet("font-size: 40px;")
        header_layout.addWidget(logo_label)

        title_label = QLabel("Lista de Ordens de Serviço")
        title_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        main_layout.addWidget(header_frame)

        # Filtro de Status
        filter_layout = QHBoxLayout()
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Todas", "Abertas", "Fechadas"])
        self.status_filter.setStyleSheet("padding: 8px; border: 1px solid #bdc3c7; border-radius: 5px;")
        self.status_filter.currentTextChanged.connect(self.load_data)
        filter_layout.addWidget(QLabel("Filtrar por status:"))
        filter_layout.addWidget(self.status_filter)
        filter_layout.addStretch()

        main_layout.addLayout(filter_layout)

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

        # Tabela de OS
        self.table = QtWidgets.QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(['Ordem de Serviço', 'Status'])
        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                background-color: white;
            }
            QHeaderView::section {
                background-color: #34495e;
                color: white;
                padding: 8px;
                border: 1px solid #2c3e50;
            }
        """)

        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.table.itemClicked.connect(self.on_os_clicked)

        main_layout.addWidget(self.table)

        # Rodapé
        footer_label = QLabel("© 2024 Sua Empresa. Todos os direitos reservados.")
        footer_label.setAlignment(Qt.AlignCenter)
        footer_label.setStyleSheet("color: #7f8c8d;")
        main_layout.addWidget(footer_label)

        # Conectar o sinal de material retornado
        if hasattr(self, 'tela_retorno_material'):
            self.tela_retorno_material.material_retornado.connect(self.atualizar_apos_retorno)

    def atualizar_apos_retorno(self, ordem_servico, produto_id, patrimonio):
        """Atualiza a interface após o retorno de um material"""
        logging.info(f"Atualizando após retorno - OS: {ordem_servico}, Produto: {produto_id}, Patrimônio: {patrimonio}")
        try:
            with session_scope() as session:
                # Verificar se ainda há materiais pendentes para esta OS
                total_requisitado = session.query(
                    func.sum(Requisicao.quantidade)
                ).filter(
                    Requisicao.ordem_servico == ordem_servico,
                    Requisicao.status != 'Fechada'
                ).scalar() or 0

                total_devolvido = session.query(
                    func.sum(Devolucao.quantidade)
                ).filter(
                    Devolucao.ordem_servico == ordem_servico
                ).scalar() or 0

                # Se todos os materiais foram devolvidos, remover a OS da lista
                if total_requisitado <= total_devolvido:
                    for row in range(self.table.rowCount()):
                        if self.table.item(row, 0).text() == ordem_servico:
                            self.table.removeRow(row)
                            break
                else:
                    # Atualizar o status da OS na tabela
                    self.load_data()

                # Se a janela de detalhes estiver aberta, atualizar ela também
                if self.details_window and hasattr(self.details_window, 'os_number') and self.details_window.os_number == ordem_servico:
                    self.details_window.load_os_data()

        except Exception as e:
            logging.error(f"Erro ao atualizar após retorno: {str(e)}")

    def load_data(self):
        try:
            status_filter = self.status_filter.currentText()
            with session_scope() as session:
                # Subquery para pegar a data mais recente de cada OS
                subquery = session.query(
                    Requisicao.ordem_servico,
                    func.max(Requisicao.data_requisicao).label('data_abertura')
                ).group_by(Requisicao.ordem_servico).subquery()
                
                # Query principal com join para ordenar por data
                query = session.query(
                    Requisicao.ordem_servico,
                    Requisicao.status,
                    subquery.c.data_abertura
                ).join(
                    subquery,
                    Requisicao.ordem_servico == subquery.c.ordem_servico
                ).distinct()

                if status_filter == "Abertas":
                    query = query.filter(Requisicao.status != 'Fechada')
                elif status_filter == "Fechadas":
                    query = query.filter(Requisicao.status == 'Fechada')

                # Ordenar por data de abertura (mais recente primeiro)
                query = query.order_by(subquery.c.data_abertura.desc())
                
                ordens_servico = query.all()

                self.table.setRowCount(len(ordens_servico))
                for row, (os, status, data_abertura) in enumerate(ordens_servico):
                    self.table.setItem(row, 0, QTableWidgetItem(os))
                    self.table.setItem(row, 1, QTableWidgetItem(status))

                self.table.resizeColumnsToContents()
                self.last_update_time = session.query(func.max(Requisicao.data_requisicao)).scalar()

            logging.info(f"Carregadas {len(ordens_servico)} ordens de servico")

        except Exception as e:
            logging.error(f"Erro ao carregar dados: {str(e)}")
            QtWidgets.QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao carregar os dados: {str(e)}')

    def start_auto_update(self):
        """Inicializa o timer para atualização automática de forma segura"""
        try:
            if self.timer is None:
                self.timer = QTimer(self)
                self.timer.timeout.connect(self.check_for_updates)
                self.timer.start(5000)
        except Exception as e:
            logging.error(f"Erro ao iniciar timer: {str(e)}")

    def check_for_updates(self):
        """Verifica atualizações apenas se o timer ainda estiver ativo"""
        try:
            if hasattr(self, 'timer') and self.timer is not None and self.timer.isActive():
                with session_scope() as session:
                    latest_update = session.query(func.max(Requisicao.data_requisicao)).scalar()
                if latest_update and (not self.last_update_time or latest_update > self.last_update_time):
                    self.load_data()
        except Exception as e:
            logging.error(f"Erro ao verificar atualizações: {str(e)}")

    def atualizar_tabela(self):
        self.load_data()

    def showEvent(self, event):
        super().showEvent(event)
        self.showMaximized()

    def search_items(self):
        search_text = self.search_input.text().lower()
        for row in range(self.table.rowCount()):
            os_item = self.table.item(row, 0)
            self.table.setRowHidden(row, search_text not in os_item.text().lower())

    def on_os_clicked(self, item):
        if item.column() == 0:  # Clicou na coluna da OS
            os_number = item.text()
            try:
                self.open_os_details(os_number)
            except Exception as e:
                logging.error(f"Erro ao processar clique na OS {os_number}: {str(e)}")
                QtWidgets.QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao processar o clique na OS: {str(e)}')

    def open_os_details(self, os_number):
        try:
            logging.info(f"Abrindo detalhes da OS: {os_number}")

            # Limpar janela anterior se existir
            if self.details_window:
                self.details_window.close()
                self.details_window = None

            self.details_window = TelaDetalhesOS(os_number)
            logging.info("TelaDetalhesOS criada com sucesso")
            self.details_window.show()
            logging.info("TelaDetalhesOS exibida com sucesso")
        except Exception as e:
            logging.error(f"Erro ao abrir detalhes da OS {os_number}: {str(e)}")
            QtWidgets.QMessageBox.critical(self, 'Erro',
                                           f'Ocorreu um erro ao abrir os detalhes da OS: {str(e)}')


class TelaDetalhesOS(QtWidgets.QDialog):
    def __init__(self, os_number):
        try:
            super().__init__()
            logging.info(f"Inicializando TelaDetalhesOS para OS: {os_number}")
            self.os_number = os_number
            self.setWindowTitle(f'Detalhes da OS {os_number}')
            self.setWindowModality(QtCore.Qt.ApplicationModal)
            self.setWindowFlags(QtCore.Qt.Window |
                                QtCore.Qt.WindowCloseButtonHint |
                                QtCore.Qt.WindowMaximizeButtonHint)
            self.init_ui()
            self.load_os_data()
        except Exception as e:
            logging.error(f"Erro ao inicializar TelaDetalhesOS para OS {os_number}: {str(e)}")
            QtWidgets.QMessageBox.critical(None, 'Erro',
                                           f'Ocorreu um erro ao inicializar a tela de detalhes: {str(e)}')

    def closeEvent(self, event):
        """Sobrescrevendo o evento de fechamento para limpar recursos"""
        try:
            if hasattr(self, 'materiais_table'):
                self.materiais_table.clear()
                self.materiais_table.setRowCount(0)
                self.materiais_table.setColumnCount(0)
        except Exception as e:
            logging.error(f"Erro ao limpar recursos: {str(e)}")
        finally:
            super().closeEvent(event)

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Cabeçalho
        header_frame = QFrame(self)
        header_frame.setStyleSheet("background-color: #2c3e50; color: white; border-radius: 10px; padding: 10px;")
        header_layout = QHBoxLayout(header_frame)

        title_label = QLabel(f"Detalhes da Ordem de Serviço: {self.os_number}")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        header_layout.addWidget(title_label)

        main_layout.addWidget(header_frame)

        # Informações gerais da OS
        info_frame = QFrame()
        info_frame.setStyleSheet("background-color: #ecf0f1; border-radius: 10px; padding: 15px;")
        info_layout = QGridLayout(info_frame)

        # Labels para informações da OS
        self.status_label = QLabel()
        self.tecnico_label = QLabel()
        self.data_abertura_label = QLabel()
        self.usuario_abriu_label = QLabel()
        self.usuario_fechou_label = QLabel()

        # Adicionar labels ao layout
        info_layout.addWidget(QLabel("Status:"), 0, 0)
        info_layout.addWidget(self.status_label, 0, 1)
        info_layout.addWidget(QLabel("Técnico Responsável:"), 1, 0)
        info_layout.addWidget(self.tecnico_label, 1, 1)
        info_layout.addWidget(QLabel("Data de Abertura:"), 2, 0)
        info_layout.addWidget(self.data_abertura_label, 2, 1)
        info_layout.addWidget(QLabel("Usuário:"), 3, 0)
        info_layout.addWidget(self.usuario_abriu_label, 3, 1)
        info_layout.addWidget(QLabel("Usuário que Fechou:"), 4, 0)
        info_layout.addWidget(self.usuario_fechou_label, 4, 1)

        main_layout.addWidget(info_frame)

        # Tabela de materiais
        self.materiais_table = QtWidgets.QTableWidget()
        self.materiais_table.setColumnCount(8)
        self.materiais_table.setHorizontalHeaderLabels([
            'Material',
            'Status da Movimentação',
            'Quantidade',
            'Data',
            'Patrimônio',
            'Tipo Movimento',
            'Horário',
            'Usuário'
        ])

        # Configurar aparência da tabela
        self.materiais_table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                background-color: white;
            }
            QHeaderView::section {
                background-color: #34495e;
                color: white;
                padding: 8px;
                border: 1px solid #2c3e50;
            }
        """)
        self.materiais_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        main_layout.addWidget(self.materiais_table)

        # Botões
        button_layout = QHBoxLayout()

        gerar_pdf_button = QPushButton("Gerar PDF")
        gerar_pdf_button.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #27ae60;
            }
        """)
        gerar_pdf_button.clicked.connect(self.gerar_pdf_os)

        fechar_button = QPushButton("Fechar")
        fechar_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        fechar_button.clicked.connect(self.close)

        button_layout.addWidget(gerar_pdf_button)
        button_layout.addWidget(fechar_button)

        main_layout.addLayout(button_layout)

    def add_material_row(self, row, material, status, quantidade, data, patrimonio, tipo_mov, horario, usuario):
        """Adiciona uma linha na tabela de materiais com formatação específica"""

        # Criar itens com fonte menor
        def create_compact_item(text):
            item = QTableWidgetItem(str(text))
            item.setFont(QtGui.QFont('Arial', 9))
            return item

        # Usar os novos itens
        self.materiais_table.setItem(row, 0, create_compact_item(material))
        self.materiais_table.setItem(row, 1, create_compact_item(status))
        self.materiais_table.setItem(row, 2, create_compact_item(f"{quantidade:.2f}"))
        self.materiais_table.setItem(row, 3, create_compact_item(
            data.strftime('%d/%m/%Y') if isinstance(data, datetime) else str(data)))
        self.materiais_table.setItem(row, 4, create_compact_item(str(patrimonio)))
        self.materiais_table.setItem(row, 5, create_compact_item(tipo_mov))
        self.materiais_table.setItem(row, 6, create_compact_item(str(horario)))
        self.materiais_table.setItem(row, 7, create_compact_item(str(usuario)))

        # Aplicar cores de fundo baseadas no status
        cor_fundo = {
        "Retirado": QtGui.QColor(255, 235, 235),  # Vermelho claro
        "Retornado": QtGui.QColor(235, 255, 235),  # Verde claro
        "Utilizado": QtGui.QColor(235, 235, 255),  # Azul claro
        "Não Retornado": QtGui.QColor(255, 255, 200),  # Amarelo claro
        "Sem Devolução": QtGui.QColor(245, 245, 245)  # Cinza claro
        }
        for col in range(8):
            item = self.materiais_table.item(row, col)
            if item:
                item.setBackground(cor_fundo.get(status, QtGui.QColor(255, 255, 255)))
                # Centralizar texto para algumas colunas
                if col in [1, 2, 3, 4, 5, 6]:
                    item.setTextAlignment(QtCore.Qt.AlignCenter)

    def load_os_data(self):
        """Carrega e exibe os dados da Ordem de Serviço"""
        try:
            logging.info(f"Carregando dados da OS: {self.os_number}")
            with session_scope() as session:
                os_info = session.query(Requisicao).filter_by(ordem_servico=self.os_number).first()
                if not os_info:
                    raise ValueError("OS não encontrada")

                # Atualizar informações do cabeçalho
                self.status_label.setText(os_info.status or "Não especificado")
                self.tecnico_label.setText(os_info.nome_tecnico or "Não especificado")
                self.data_abertura_label.setText(
                    os_info.data_requisicao.strftime(
                        '%d/%m/%Y %H:%M:%S') if os_info.data_requisicao else "Não especificado"
                )

                # Buscar nome completo do usuário que abriu
                usuario_abriu = session.query(Usuario).filter_by(username=os_info.nome_usuario).first()
                self.usuario_abriu_label.setText(usuario_abriu.nome if usuario_abriu else os_info.nome_usuario)

                # Processar usuário que fechou
                if os_info.status == 'Fechada' and os_info.usuario_fechou:
                    usuario_fechou_obj = session.query(Usuario).filter_by(username=os_info.usuario_fechou).first()
                    if usuario_fechou_obj and os_info.data_fechamento:
                        nome_usuario_fechou = usuario_fechou_obj.nome
                        data_fechamento = os_info.data_fechamento.strftime('%d/%m/%Y %H:%M:%S')
                        texto_fechamento = f"{nome_usuario_fechou} em {data_fechamento}"
                    else:
                        texto_fechamento = "N/A"
                else:
                    texto_fechamento = "N/A"
                self.usuario_fechou_label.setText(texto_fechamento)

                # Buscar todos os materiais distintos desta OS
                materiais_distintos = session.query(
                    Requisicao.produto_id,
                    Requisicao.produto_nome,
                    Requisicao.patrimonio
                ).filter_by(
                    ordem_servico=self.os_number
                ).distinct().all()

                # Sempre 3 linhas por material (retirado, devolvido, saldo)
                total_rows = len(materiais_distintos) * 3
                self.materiais_table.setRowCount(total_rows)
                current_row = 0

                for material in materiais_distintos:
                    produto_id, nome_produto, patrimonio = material
                    patrimonio_display = patrimonio if patrimonio else "N/A"

                    # 1. Buscar todas as requisições deste material
                    requisicoes = session.query(Requisicao).filter_by(
                        ordem_servico=self.os_number,
                        produto_id=produto_id,
                        patrimonio=patrimonio
                    ).all()

                    quantidade_retirada = sum(req.quantidade for req in requisicoes)
                    data_primeira_retirada = min(req.data_requisicao for req in requisicoes)

                    # Buscar usuário da primeira retirada
                    primeira_req = min(requisicoes, key=lambda x: x.data_requisicao)
                    usuario_retirada = session.query(Usuario).filter_by(username=primeira_req.nome_usuario).first()
                    nome_usuario_retirada = usuario_retirada.nome if usuario_retirada else primeira_req.nome_usuario

                    # Linha 1: Retirada
                    self.add_material_row(
                        current_row,
                        nome_produto,
                        "Retirado",
                        quantidade_retirada,
                        data_primeira_retirada,
                        patrimonio_display,
                        "Retirada",
                        data_primeira_retirada.strftime('%H:%M:%S'),
                        nome_usuario_retirada
                    )
                    current_row += 1

                    # 2. Buscar todas as devoluções deste material
                    devolucoes = session.query(Devolucao).filter_by(
                        ordem_servico=self.os_number,
                        produto_id=produto_id,
                        patrimonio=patrimonio
                    ).all()

                    quantidade_devolvida = sum(dev.quantidade for dev in devolucoes)

                    # Linha 2: Devolução (sempre mostrar, mesmo que seja 0)
                    if quantidade_devolvida > 0:
                        # Pegar a última devolução
                        ultima_devolucao = max(devolucoes, key=lambda x: x.data_devolucao)
                        # Buscar usuário da devolução
                        usuario_devolucao = session.query(Usuario).filter_by(
                            username=ultima_devolucao.usuario_fechou
                        ).first()
                        nome_usuario_dev = usuario_devolucao.nome if usuario_devolucao else ultima_devolucao.usuario_fechou

                        self.add_material_row(
                            current_row,
                            nome_produto,
                            "Retornado",
                            quantidade_devolvida,
                            ultima_devolucao.data_devolucao,
                            patrimonio_display,
                            f"Devolução - {ultima_devolucao.motivo_retorno}",
                            ultima_devolucao.data_devolucao.strftime('%H:%M:%S'),
                            nome_usuario_dev
                        )
                    else:
                        # Sem devolução - mostrar linha zerada
                        self.add_material_row(
                            current_row,
                            nome_produto,
                            "Sem Devolução",
                            0,
                            "N/A",
                            patrimonio_display,
                            "Sem Devolução",
                            "N/A",
                            "N/A"
                        )
                    current_row += 1

                    # Linha 3: Saldo (quantidade utilizada/não retornada)
                    quantidade_utilizada = quantidade_retirada - quantidade_devolvida
                    # Sempre mostrar como "Utilizado" no saldo
                    status_saldo = "Utilizado"

                    self.add_material_row(
                        current_row,
                        nome_produto,
                        status_saldo,
                        quantidade_utilizada,
                        data_primeira_retirada,
                        patrimonio_display,
                        "Saldo",
                        data_primeira_retirada.strftime('%H:%M:%S'),
                        "N/A"
                    )
                    current_row += 1

                # Remover linhas extras se houver
                while self.materiais_table.rowCount() > current_row:
                    self.materiais_table.removeRow(current_row)

        except Exception as e:
            logging.error(f"Erro ao carregar dados da OS: {str(e)}")
            QtWidgets.QMessageBox.critical(self, 'Erro', f'Erro ao carregar dados da OS: {str(e)}')

    def create_safe_temp_file(self, suffix='.pdf'):
        """Cria um arquivo temporário de forma segura"""
        global _temp_files_to_cleanup
        
        try:
            # Tentar usar o diretório de PDFs definido em utils
            try:
                pdf_dir = get_pdf_directory()
                if pdf_dir and os.path.exists(pdf_dir) and os.access(pdf_dir, os.W_OK):
                    # Criar arquivo temporário no diretório de PDFs
                    fd, temp_path = tempfile.mkstemp(suffix=suffix, dir=pdf_dir, prefix='os_report_')
                    os.close(fd)  # Fechar o file descriptor
                    _temp_files_to_cleanup.append(temp_path)
                    return temp_path
            except Exception as e:
                logging.warning(f"Não foi possível usar diretório de PDF: {e}")
                
            # Fallback: usar diretório temporário padrão
            fd, temp_path = tempfile.mkstemp(suffix=suffix, prefix='os_report_')
            os.close(fd)  # Fechar o file descriptor
            _temp_files_to_cleanup.append(temp_path)
            return temp_path
            
        except Exception as e:
            logging.error(f"Erro ao criar arquivo temporário: {e}")
            raise

    def open_pdf_file(self, file_path):
        """Abre um arquivo PDF de forma segura e multiplataforma"""
        try:
            # Verificar se o arquivo existe
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Arquivo não encontrado: {file_path}")
            
            # Tentar abrir com QDesktopServices primeiro (mais seguro)
            success = QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
            
            if success:
                logging.info(f"PDF aberto com QDesktopServices: {file_path}")
                return True
            
            # Se QDesktopServices falhar, tentar métodos específicos do sistema
            import sys
            if sys.platform.startswith('win'):
                if WIN32_AVAILABLE:
                    try:
                        ShellExecute(0, "open", file_path, "", "", 1)
                        logging.info(f"PDF aberto com ShellExecute: {file_path}")
                        return True
                    except Exception as e:
                        logging.warning(f"ShellExecute falhou: {e}")
                
                # Fallback para Windows
                os.startfile(file_path)
                logging.info(f"PDF aberto com os.startfile: {file_path}")
                return True
                
            elif sys.platform.startswith('linux'):
                subprocess.run(['xdg-open', file_path], check=False)
                logging.info(f"PDF aberto com xdg-open: {file_path}")
                return True
                
            elif sys.platform.startswith('darwin'):  # macOS
                subprocess.run(['open', file_path], check=False)
                logging.info(f"PDF aberto com open (macOS): {file_path}")
                return True
            
            return False
            
        except Exception as e:
            logging.error(f"Erro ao abrir PDF: {e}")
            return False

    def gerar_pdf_os(self):
        temp_path = None
        try:
            class OSDetailPDF(FPDF):
                def header(self):
                    self.set_font('Arial', 'B', 12)
                    self.cell(0, 10, 'Poder Judiciario do Estado do Rio de Janeiro', 0, 1, 'C')
                    self.cell(0, 10, 'Departamento de Seguranca Eletronica e de Telecomunicacoes', 0, 1, 'C')
                    self.cell(0, 10, 'Setor de Controle de Materiais', 0, 1, 'C')
                    self.ln(10)
                    self.set_font('Arial', 'B', 12)
                    self.cell(0, 10, 'RELATORIO DE ORDEM DE SERVICO', 0, 1, 'C')

                def footer(self):
                    self.set_y(-40)
                    self.set_font('Arial', 'B', 10)
                    self.cell(0, 10, 'Assinaturas:', 0, 1, 'L')
                    self.cell(0, 10, 'Tecnico Responsavel: ______________________________________', 0, 1, 'L')
                    self.cell(0, 10, 'Supervisor Tecnico:  _______________________________________', 0, 1, 'L')
                    self.cell(0, 10, 'Servico de Controle de Materiais: ____________________________', 0, 1, 'L')

            with session_scope() as session:
                # Buscar informações básicas da OS
                os_info = session.query(Requisicao).filter_by(ordem_servico=self.os_number).first()
                if not os_info:
                    QtWidgets.QMessageBox.warning(self, "Erro", "Nenhuma informacao encontrada para esta OS")
                    return

                # Buscar nome completo do usuário
                usuario = session.query(Usuario).filter_by(username=os_info.nome_usuario).first()
                nome_usuario = usuario.nome if usuario else os_info.nome_usuario or "Nao especificado"

                # Criar o PDF
                pdf = OSDetailPDF()
                pdf.add_page()

                # Informações da OS
                pdf.set_font('Arial', 'B', 10)
                pdf.cell(0, 10, f'Ordem de Servico: {self.os_number}', 1, 1, 'L')
                pdf.cell(0, 10, f'Tecnico Responsavel: {os_info.nome_tecnico or "Nao especificado"}', 1, 1, 'L')
                pdf.cell(0, 10, f'Local de Utilizacao: {os_info.local_retirada or "Nao especificado"}', 1, 1, 'L')
                pdf.cell(0, 10, f'Status: {os_info.status or "Nao especificado"}', 1, 1, 'L')

                # DATAS LADO A LADO
                data_abertura = os_info.data_requisicao.strftime(
                    "%d/%m/%Y %H:%M:%S") if os_info.data_requisicao else "Nao especificada"
                
                # Calcular largura disponível
                largura_total = pdf.w - pdf.l_margin - pdf.r_margin
                largura_coluna = largura_total / 2
                
                # Data de Abertura (metade esquerda)
                pdf.cell(largura_coluna, 10, f'Data de Abertura: {data_abertura}', 1, 0, 'L')
                
                # Data de Fechamento (metade direita)
                if os_info.status == 'Fechada' and os_info.data_fechamento:
                    data_fechamento = os_info.data_fechamento.strftime("%d/%m/%Y %H:%M:%S")
                    pdf.cell(largura_coluna, 10, f'Data de Fechamento: {data_fechamento}', 1, 1, 'L')
                else:
                    pdf.cell(largura_coluna, 10, 'Data de Fechamento: N/A', 1, 1, 'L')
                
                # Fechado por (linha completa)
                if os_info.status == 'Fechada' and os_info.usuario_fechou:
                    usuario_fechou_obj = session.query(Usuario).filter_by(username=os_info.usuario_fechou).first()
                    nome_usuario_fechou = usuario_fechou_obj.nome if usuario_fechou_obj else os_info.usuario_fechou
                    pdf.cell(0, 10, f'Fechado por: {nome_usuario_fechou}', 1, 1, 'L')
                
                pdf.ln(10)

                # Configuração da tabela
                pdf.set_font('Arial', 'B', 9)
                pdf.cell(0, 10, 'HISTORICO DE MOVIMENTACOES', 0, 1, 'C')
                pdf.ln(5)

                # Definir larguras das colunas
                col_material = 85
                col_status = 23
                col_qtd = 18
                col_data = 22
                col_patrimonio = 17
                col_usuario = 25

                # Cabeçalhos da tabela
                pdf.set_font('Arial', 'B', 8)
                pdf.cell(col_material, 10, "Material", 1, 0, 'C')
                pdf.cell(col_status, 10, "Status", 1, 0, 'C')
                pdf.cell(col_qtd, 10, "Quantidade", 1, 0, 'C')
                pdf.cell(col_data, 10, "Data", 1, 0, 'C')
                pdf.cell(col_patrimonio, 10, "Patrimonio", 1, 0, 'C')
                pdf.cell(col_usuario, 10, "Usuario", 1, 1, 'C')

                # Processar materiais e devoluções
                requisicoes = session.query(Requisicao).filter_by(ordem_servico=self.os_number).all()

                pdf.set_font('Arial', '', 8)
                for req in requisicoes:
                    # Verificar quebra de página
                    if pdf.get_y() > pdf.page_break_trigger:
                        pdf.add_page()
                        # Reescrever cabeçalhos
                        pdf.set_font('Arial', 'B', 8)
                        pdf.cell(col_material, 10, "Material", 1, 0, 'C')
                        pdf.cell(col_status, 10, "Status", 1, 0, 'C')
                        pdf.cell(col_qtd, 10, "Quantidade", 1, 0, 'C')
                        pdf.cell(col_data, 10, "Data", 1, 0, 'C')
                        pdf.cell(col_patrimonio, 10, "Patrimonio", 1, 0, 'C')
                        pdf.cell(col_usuario, 10, "Usuario", 1, 1, 'C')
                        pdf.set_font('Arial', '', 8)

                    # Buscar nome do usuário que retirou
                    usuario_req = session.query(Usuario).filter_by(username=req.nome_usuario).first()
                    nome_usuario_req = usuario_req.nome if usuario_req else (req.nome_usuario or "Nao especificado")

                    data_req = req.data_requisicao.strftime("%d/%m/%Y") if req.data_requisicao else "N/A"
                    patrimonio = str(req.patrimonio) if req.patrimonio else "N/A"

                    # Linha de retirada
                    pdf.cell(col_material, 6, req.produto_nome or "Nao especificado", 1, 0, 'L')
                    pdf.cell(col_status, 6, "Retirado", 1, 0, 'C')
                    pdf.cell(col_qtd, 6, f"{req.quantidade:.2f}", 1, 0, 'C')
                    pdf.cell(col_data, 6, data_req, 1, 0, 'C')
                    pdf.cell(col_patrimonio, 6, patrimonio, 1, 0, 'C')
                    pdf.cell(col_usuario, 6, nome_usuario_req, 1, 1, 'L')

                    # Buscar devoluções
                    devolucoes = session.query(Devolucao).filter(
                        Devolucao.ordem_servico == self.os_number,
                        Devolucao.produto_id == req.produto_id,
                        Devolucao.patrimonio == req.patrimonio
                    ).all()

                    quantidade_devolvida = sum(dev.quantidade for dev in devolucoes)
                    if quantidade_devolvida > 0:
                        ultima_devolucao = max(devolucoes, key=lambda x: x.data_devolucao)

                        # Buscar nome do usuário que fez o retorno
                        usuario_devolucao = session.query(Usuario).filter_by(
                            username=ultima_devolucao.usuario_fechou
                        ).first()
                        nome_usuario_dev = usuario_devolucao.nome if usuario_devolucao else ultima_devolucao.usuario_fechou

                        data_dev = ultima_devolucao.data_devolucao.strftime(
                            "%d/%m/%Y") if ultima_devolucao.data_devolucao else "N/A"

                        # Linha de devolução
                        pdf.cell(col_material, 6, req.produto_nome or "Nao especificado", 1, 0, 'L')
                        pdf.cell(col_status, 6, "Retornado", 1, 0, 'C')
                        pdf.cell(col_qtd, 6, f"{quantidade_devolvida:.2f}", 1, 0, 'C')
                        pdf.cell(col_data, 6, data_dev, 1, 0, 'C')
                        pdf.cell(col_patrimonio, 6, patrimonio, 1, 0, 'C')
                        pdf.cell(col_usuario, 6, nome_usuario_dev or "Nao especificado", 1, 1, 'L')
                    else:
                        # Se não houver devolução, mostrar linha indicando que não foi retornado
                        pdf.cell(col_material, 6, req.produto_nome or "Nao especificado", 1, 0, 'L')
                        pdf.cell(col_status, 6, "Nao retornado", 1, 0, 'C')
                        pdf.cell(col_qtd, 6, "0.00", 1, 0, 'C')
                        pdf.cell(col_data, 6, "N/A", 1, 0, 'C')
                        pdf.cell(col_patrimonio, 6, patrimonio, 1, 0, 'C')
                        pdf.cell(col_usuario, 6, "N/A", 1, 1, 'L')

                    # Quantidade utilizada
                    quantidade_utilizada = req.quantidade - quantidade_devolvida
                    if quantidade_utilizada > 0:
                        pdf.cell(col_material, 6, req.produto_nome or "Nao especificado", 1, 0, 'L')
                        pdf.cell(col_status, 6, "Utilizado", 1, 0, 'C')
                        pdf.cell(col_qtd, 6, f"{quantidade_utilizada:.2f}", 1, 0, 'C')
                        pdf.cell(col_data, 6, data_req, 1, 0, 'C')
                        pdf.cell(col_patrimonio, 6, patrimonio, 1, 0, 'C')
                        pdf.cell(col_usuario, 6, "N/A", 1, 1, 'L')

                pdf.set_auto_page_break(auto=True, margin=40)

                # Criar arquivo temporário seguro
                temp_path = self.create_safe_temp_file('.pdf')
                
                # Gerar o PDF
                pdf.output(temp_path)
                
                # Verificar se o arquivo foi criado com sucesso
                if not os.path.exists(temp_path):
                    raise Exception("Falha ao criar arquivo PDF")
                
                # Tentar abrir o arquivo
                if not self.open_pdf_file(temp_path):
                    # Se não conseguir abrir, mostrar mensagem com caminho do arquivo
                    QtWidgets.QMessageBox.information(
                        self, 
                        "PDF Gerado", 
                        f"PDF gerado com sucesso!\nLocalizacao: {temp_path}\n\nO arquivo sera removido automaticamente quando o programa for fechado."
                    )
                
                logging.info(f"PDF gerado com sucesso: {temp_path}")

        except Exception as e:
            logging.error(f"Erro ao gerar PDF: {str(e)}")
            QtWidgets.QMessageBox.critical(self, "Erro", f"Erro ao gerar PDF: {str(e)}")
            
            # Limpar arquivo temporário em caso de erro
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                    if temp_path in _temp_files_to_cleanup:
                        _temp_files_to_cleanup.remove(temp_path)
                except Exception as cleanup_error:
                    logging.warning(f"Erro ao limpar arquivo temporario apos falha: {cleanup_error}")




    def showEvent(self, event):
        super().showEvent(event)
        self.showMaximized()

    def keyPressEvent(self, event):
        # Adicionar suporte para fechar com ESC
        if event.key() == QtCore.Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def exec_(self):
        """Sobrescrevendo exec_ para garantir limpeza adequada"""
        try:
            self.showMaximized()
            result = super().exec_()
            return result
        finally:
            # Garantir que os recursos sejam limpos
            self.close()