import os
import traceback
import winreg
from datetime import datetime

from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import QMessageBox, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTableWidget, \
    QTableWidgetItem, QGroupBox
from PyQt5.QtCore import Qt
from banco_de_dados import Requisicao, Material, Estoque, PDFArquivo, Usuario
from database_config import session_scope
from telas.tela_base import TelaBaseComESC
import logging
from sessao_usuario import SessaoUsuario
from telas.tela_procurar_pdf import TelaProcurarPDF
from telas.gerador_pdf import PDF

def get_pdf_directory():
    try:
        user_pdf_dir = os.path.join(os.path.expanduser('~'), 'SistemaDeEstoque', 'pdfs')
        try:
            os.makedirs(user_pdf_dir, exist_ok=True)
        except Exception as e:
            logging.error(f"Erro ao criar diretório de PDFs: {str(e)}")
            user_pdf_dir = os.path.join(os.environ.get('TEMP', os.path.expanduser('~')), 'SistemaDeEstoque', 'pdfs')
            os.makedirs(user_pdf_dir, exist_ok=True)

        test_file = os.path.join(user_pdf_dir, 'test_write.tmp')
        try:
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            return user_pdf_dir
        except Exception as e:
            logging.error(f"Erro ao testar permissões de escrita: {str(e)}")
            raise

    except Exception as e:
        logging.error(f"Erro ao configurar diretório de PDFs: {str(e)}")
        raise

class TelaAdicionarMaterialOS(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Adicionar Material a OS Aberta')
        self.novos_materiais = []
        self.init_ui()
        self.showMaximized()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Cabeçalho
        header_frame = QtWidgets.QFrame()
        header_frame.setStyleSheet("background-color: #2c3e50; color: white; border-radius: 10px; padding: 10px;")
        header_layout = QHBoxLayout(header_frame)
        title_label = QLabel("Adicionar Material a OS Aberta")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        header_layout.addWidget(title_label)
        layout.addWidget(header_frame)

        # Grupo de Informações da OS
        os_group = QGroupBox("Informações da Ordem de Serviço")
        os_layout = QVBoxLayout()

        os_input_layout = QHBoxLayout()
        self.os_input = QLineEdit()
        self.os_input.setPlaceholderText("Digite o número da OS")
        self.os_input.textChanged.connect(self.buscar_os)
        os_input_layout.addWidget(QLabel("Número da OS:"))
        os_input_layout.addWidget(self.os_input)

        self.info_os_label = QLabel()
        self.info_os_label.setStyleSheet("font-weight: bold;")

        os_layout.addLayout(os_input_layout)
        os_layout.addWidget(self.info_os_label)
        os_group.setLayout(os_layout)
        layout.addWidget(os_group)

        # Grupo de Adição de Material
        material_group = QGroupBox("Adicionar Material")
        material_layout = QVBoxLayout()

        codigo_layout = QHBoxLayout()
        self.codigo_material_input = QLineEdit()
        self.codigo_material_input.setPlaceholderText("Código do Material")
        self.codigo_material_input.textChanged.connect(self.atualizar_info_material)
        codigo_layout.addWidget(QLabel("Código:"))
        codigo_layout.addWidget(self.codigo_material_input)

        self.info_material_label = QLabel()
        self.info_material_label.setStyleSheet("font-weight: bold;")

        quantidade_layout = QHBoxLayout()
        self.quantidade_input = QLineEdit()
        self.quantidade_input.setPlaceholderText("Quantidade")
        quantidade_layout.addWidget(QLabel("Quantidade:"))
        quantidade_layout.addWidget(self.quantidade_input)

        patrimonio_layout = QHBoxLayout()
        self.patrimonio_input = QLineEdit()
        self.patrimonio_input.setPlaceholderText("Número do Patrimônio")
        patrimonio_layout.addWidget(QLabel("Patrimônio:"))
        patrimonio_layout.addWidget(self.patrimonio_input)

        add_button = QPushButton("Adicionar Material")
        add_button.clicked.connect(self.adicionar_material)

        material_layout.addLayout(codigo_layout)
        material_layout.addWidget(self.info_material_label)
        material_layout.addLayout(quantidade_layout)
        material_layout.addLayout(patrimonio_layout)
        material_layout.addWidget(add_button)
        material_group.setLayout(material_layout)
        layout.addWidget(material_group)

        # Botão para remover material
        remover_button = QPushButton("Remover Material Selecionado")
        remover_button.clicked.connect(self.remover_material)
        layout.addWidget(remover_button)

        # Tabela de materiais adicionados
        self.tabela_materiais = QTableWidget()
        self.tabela_materiais.setColumnCount(5)
        self.tabela_materiais.setHorizontalHeaderLabels(['Código', 'Material', 'Quantidade', 'Unidade', 'Patrimônio'])
        layout.addWidget(self.tabela_materiais)

        # Botão para confirmar adição
        confirmar_button = QPushButton("Confirmar Adição de Materiais")
        confirmar_button.clicked.connect(self.confirmar_adicao)
        layout.addWidget(confirmar_button)

    def buscar_os(self):
        numero_os = self.os_input.text()
        if not numero_os:
            self.info_os_label.setText("")
            return

        try:
            with session_scope() as session:
                self.usuario_atual = SessaoUsuario.get_usuario()
                requisicao = session.query(Requisicao).filter_by(ordem_servico=numero_os).first()
                if requisicao and requisicao.status != 'Fechada':
                    self.info_os_label.setText(
                        f"OS: {requisicao.ordem_servico} - Técnico: {requisicao.nome_tecnico} - Usuário Atual: {self.usuario_atual} - Status: {requisicao.status}")
                    self.os_atual = numero_os
                else:
                    self.info_os_label.setText("OS não encontrada ou já fechada.")
                    self.os_atual = None
        except Exception as e:
            logging.error(f"Erro ao buscar OS: {str(e)}")
            self.info_os_label.setText("Erro ao buscar OS.")

    def atualizar_info_material(self):
        codigo = self.codigo_material_input.text().strip()
        if not codigo:
            self.info_material_label.setText("")
            return

        try:
            if not codigo.isdigit():
                self.info_material_label.setText("Por favor, insira apenas números para o código do material")
                return

            codigo_int = int(codigo)
            with session_scope() as session:
                material = session.query(Material).filter_by(id=codigo_int).first()
                if material:
                    self.info_material_label.setText(f"Nome: {material.nome} - Unidade: {material.unidade_medida}")
                else:
                    self.info_material_label.setText("Material não encontrado")
        except ValueError:
            self.info_material_label.setText("Código inválido - Digite apenas números")
        except Exception as e:
            logging.error(f"Erro ao buscar informações do material: {str(e)}")
            self.info_material_label.setText("Erro ao buscar material")

    def adicionar_material(self):
        if not hasattr(self, 'os_atual') or not self.os_atual:
            QMessageBox.warning(self, 'Aviso', 'Por favor, busque uma OS válida primeiro.')
            return

        codigo_material = self.codigo_material_input.text()
        quantidade_text = self.quantidade_input.text()
        patrimonio = self.patrimonio_input.text()

        if not codigo_material or not quantidade_text:
            QMessageBox.warning(self, 'Aviso', 'Por favor, insira o código do material e a quantidade.')
            return

        try:
            quantidade = float(quantidade_text)
            if quantidade <= 0:
                raise ValueError("A quantidade deve ser maior que zero.")

            with session_scope() as session:
                username = SessaoUsuario.get_usuario()
                nome_completo = SessaoUsuario.get_nome_completo()

                if not username or not nome_completo:
                    QMessageBox.warning(self, 'Aviso', 'Sessão de usuário inválida.')
                    return

                usuario = session.query(Usuario).filter_by(username=username).first()
                if not usuario:
                    QMessageBox.warning(self, 'Aviso', f'Usuário {username} não encontrado no sistema.')
                    return

                material = session.query(Material).filter_by(id=codigo_material).first()
                estoque = session.query(Estoque).filter_by(material_id=codigo_material).first()
                requisicao_original = session.query(Requisicao).filter_by(ordem_servico=self.os_atual).first()

                if not material or not estoque:
                    QMessageBox.warning(self, 'Aviso', 'Material não encontrado no estoque.')
                    return

                if estoque.quantidade < quantidade:
                    QMessageBox.warning(self, 'Aviso',
                                     f'Quantidade insuficiente no estoque. Disponível: {estoque.quantidade}')
                    return

                nova_requisicao = Requisicao(
                    ordem_servico=self.os_atual,
                    produto_id=material.id,
                    produto_nome=material.nome,
                    matricula_tecnico=requisicao_original.matricula_tecnico,
                    nome_tecnico=requisicao_original.nome_tecnico,
                    quantidade=quantidade,
                    data_requisicao=datetime.now(),
                    nome_usuario=username,
                    local_retirada=requisicao_original.local_retirada,
                    status='Aberta',
                    unidade_medida=material.unidade_medida,
                    patrimonio=patrimonio if patrimonio else None
                )
                session.add(nova_requisicao)

                estoque.quantidade -= quantidade

                self.novos_materiais.append((
                    material.id,
                    material.nome,
                    quantidade,
                    datetime.now(),
                    material.unidade_medida,
                    patrimonio,
                    nome_completo
                ))

                row_position = self.tabela_materiais.rowCount()
                self.tabela_materiais.insertRow(row_position)
                self.tabela_materiais.setItem(row_position, 0, QTableWidgetItem(str(material.id)))
                self.tabela_materiais.setItem(row_position, 1, QTableWidgetItem(material.nome))
                self.tabela_materiais.setItem(row_position, 2, QTableWidgetItem(str(quantidade)))
                self.tabela_materiais.setItem(row_position, 3, QTableWidgetItem(material.unidade_medida))
                self.tabela_materiais.setItem(row_position, 4, QTableWidgetItem(patrimonio if patrimonio else 'N/A'))

                session.commit()

                self.codigo_material_input.clear()
                self.quantidade_input.clear()
                self.patrimonio_input.clear()
                self.info_material_label.clear()

                QMessageBox.information(self, 'Sucesso', 'Material adicionado e estoque atualizado com sucesso!')

        except ValueError as ve:
            QMessageBox.warning(self, 'Aviso', str(ve))
        except Exception as e:
            logging.error(f"Erro ao adicionar material: {str(e)}")
            QMessageBox.critical(self, 'Erro', f'Erro ao adicionar material: {str(e)}')

    def remover_material(self):
        if not hasattr(self, 'os_atual') or not self.os_atual:
            QMessageBox.warning(self, 'Aviso', 'Por favor, selecione uma OS válida primeiro.')
            return

        linha_selecionada = self.tabela_materiais.currentRow()
        if linha_selecionada < 0:
            QMessageBox.warning(self, 'Aviso', 'Por favor, selecione um material para remover.')
            return

        try:
            with session_scope() as session:
                codigo_material = self.tabela_materiais.item(linha_selecionada, 0).text()
                quantidade = float(self.tabela_materiais.item(linha_selecionada, 2).text())
                patrimonio = self.tabela_materiais.item(linha_selecionada, 4).text()
                if patrimonio == 'N/A':
                    patrimonio = None

                confirmacao = QMessageBox.question(
                    self,
                    'Confirmar Remoção',
                    f'Tem certeza que deseja remover este material da OS?\nCódigo: {codigo_material}\nQuantidade: {quantidade}',
                    QMessageBox.Yes | QMessageBox.No
                )

                if confirmacao == QMessageBox.Yes:
                    requisicao = session.query(Requisicao).filter_by(
                        ordem_servico=self.os_atual,
                        produto_id=codigo_material,
                        quantidade=quantidade,
                        patrimonio=patrimonio
                    ).first()

                    if requisicao:
                        estoque = session.query(Estoque).filter_by(material_id=codigo_material).first()
                        if estoque:
                            estoque.quantidade += quantidade

                        session.delete(requisicao)
                        session.commit()

                        self.tabela_materiais.removeRow(linha_selecionada)
                        self.novos_materiais = [(m[0], m[1], m[2], m[3], m[4], m[5], m[6])
                                              for m in self.novos_materiais
                                              if m[0] != codigo_material or m[5] != patrimonio]

                        QMessageBox.information(self, 'Sucesso', 'Material removido com sucesso!')
                    else:
                        QMessageBox.warning(self, 'Aviso', 'Material não encontrado na OS.')

        except Exception as e:
            logging.error(f"Erro ao remover material: {str(e)}")
            QMessageBox.critical(self, 'Erro', f'Erro ao remover material: {str(e)}')

    def confirmar_adicao(self):
        if not self.novos_materiais:
            QMessageBox.warning(self, 'Aviso', 'Nenhum novo material adicionado.')
            return

        try:
            caminho_pdf = self.atualizar_pdf_os(self.os_atual, self.novos_materiais)
            if caminho_pdf:
                # Atualizar a tela de procurar PDF se estiver aberta
                for widget in QtWidgets.QApplication.topLevelWidgets():
                    if isinstance(widget, TelaProcurarPDF):
                        widget.procurar_pdfs()  # Atualiza a lista inicial
                        widget.atualizar_lista_pdfs()  # Força uma atualização completa

                # Abrir o PDF com o visualizador padrão do sistema
                try:
                    os.startfile(caminho_pdf)
                except AttributeError:
                    # Para sistemas que não são Windows
                    import subprocess
                    try:
                        subprocess.run(['xdg-open', caminho_pdf])  # Linux
                    except FileNotFoundError:
                        try:
                            subprocess.run(['open', caminho_pdf])  # MacOS
                        except FileNotFoundError:
                            QMessageBox.warning(self, 'Aviso', 'Não foi possível abrir o PDF automaticamente.')

                QMessageBox.information(self, 'Sucesso', 'Materiais adicionados com sucesso à OS e PDF gerado.')

                self.tabela_materiais.setRowCount(0)
                self.info_os_label.clear()
                self.os_atual = None
                self.novos_materiais.clear()
        except Exception as e:
            logging.error(f"Erro ao confirmar adição de materiais: {str(e)}")
            QMessageBox.critical(self, 'Erro', f'Erro ao adicionar materiais à OS: {str(e)}')

    def atualizar_pdf_os(self, ordem_servico, novos_materiais):
        try:
            with session_scope() as session:
                # Verificar se a OS não está cancelada
                requisicoes = session.query(Requisicao).filter_by(
                    ordem_servico=ordem_servico,
                    status='Aberta'
                ).all()

                if not requisicoes:
                    raise ValueError(f"OS {ordem_servico} não encontrada ou está cancelada")

                os_info = requisicoes[0]
                materiais_consolidados = {}

                nome_completo_usuario = SessaoUsuario.get_nome_completo()

                # Consolidar requisições existentes
                for req in requisicoes:
                    key = (req.produto_id, req.produto_nome, req.unidade_medida, req.patrimonio)
                    if key in materiais_consolidados:
                        materiais_consolidados[key]['quantidade'] += req.quantidade
                    else:
                        materiais_consolidados[key] = {
                            'quantidade': req.quantidade,
                            'data': req.data_requisicao
                        }

                # Preparar dados para o PDF
                materiais_pdf = [
                    (id, nome, info['quantidade'], info['data'], unidade, patrimonio)
                    for (id, nome, unidade, patrimonio), info in materiais_consolidados.items()
                ]

                # Limpar PDFs antigos antes de criar o novo
                pdfs_antigos = session.query(PDFArquivo).filter_by(ordem_servico=ordem_servico).all()
                for pdf in pdfs_antigos:
                    pdf_path = os.path.join(get_pdf_directory(), f"{pdf.id}_{pdf.nome_arquivo}")
                    try:
                        if os.path.exists(pdf_path):
                            os.remove(pdf_path)
                    except Exception as e:
                        logging.error(f"Erro ao excluir arquivo físico do PDF antigo: {str(e)}")
                    session.delete(pdf)

                # Criar o novo PDF
                pdf = PDF()
                pdf.add_page()
                pdf.chapter_body(materiais_pdf, ordem_servico, os_info.nome_tecnico,
                               os_info.local_retirada, nome_completo_usuario)

                os_limpa = ordem_servico.replace("/", "_").replace("\\", "_")
                nome_arquivo = f'requisicao_{os_limpa}.pdf'
                caminho_pdf = os.path.join(get_pdf_directory(), nome_arquivo)

                os.makedirs(os.path.dirname(caminho_pdf), exist_ok=True)
                pdf.output(caminho_pdf)

                with open(caminho_pdf, 'rb') as pdf_file:
                    conteudo_pdf = pdf_file.read()

                # Criar novo registro de PDF
                novo_pdf = PDFArquivo(
                    nome_arquivo=nome_arquivo,
                    ordem_servico=ordem_servico,
                    data_criacao=datetime.now(),
                    conteudo=conteudo_pdf
                )
                session.add(novo_pdf)
                session.commit()

                return caminho_pdf

        except Exception as e:
            logging.error(f"Erro ao atualizar PDF da OS: {str(e)}")
            logging.error(traceback.format_exc())
            raise

    def showEvent(self, event):
        super().showEvent(event)
        self.showMaximized()