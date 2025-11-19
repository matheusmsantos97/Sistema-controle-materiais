import logging
import os
import smtplib
import sys
import tempfile
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from PyQt5 import QtWidgets, QtGui, QtCore, QtPrintSupport
import fitz  # PyMuPDF
from PyQt5.QtWidgets import QMessageBox

from banco_de_dados import PDFArquivo
from telas.tela_base import TelaBaseComESC
from utils import get_pdf_directory


class TelaProcurarPDF(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Procurar PDFs Gerados')
        self.setGeometry(100, 100, 800, 600)
        self.scale_factor = 1.0
        self.current_page = 0
        self.current_doc = None
        self.total_pages = 0
        self.pdf_map = {}

        # Add database session
        from database_config import engine, Session
        from sqlalchemy.orm import sessionmaker
        self.engine = engine
        self.Session = Session
        self.init_ui()
        self.showMaximized()

    def init_ui(self):
        layout = QtWidgets.QHBoxLayout()

        # Layout esquerdo (lista e controles)
        lista_layout = QtWidgets.QVBoxLayout()

        # Widgets existentes
        self.pesquisa_input = QtWidgets.QLineEdit()
        self.pesquisa_input.setPlaceholderText('Digite o nome do PDF para buscar')
        self.lista_pdfs = QtWidgets.QListWidget()

        # Criar botões
        procurar_button = QtWidgets.QPushButton('Procurar PDFs')
        pesquisar_button = QtWidgets.QPushButton('Pesquisar')
        imprimir_button = QtWidgets.QPushButton('Imprimir')
        aumentar_escala_button = QtWidgets.QPushButton('Aumentar Escala')
        diminuir_escala_button = QtWidgets.QPushButton('Diminuir Escala')
        enviar_email_button = QtWidgets.QPushButton('Enviar por Email')
        excluir_button = QtWidgets.QPushButton('Excluir PDF')
        atualizar_button = QtWidgets.QPushButton('Atualizar Lista')  # Novo botão

        # Estilizar o botão de atualizar
        atualizar_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)

        # Adicionar layout para navegação de páginas
        paginas_layout = QtWidgets.QHBoxLayout()
        self.pagina_anterior_button = QtWidgets.QPushButton('Página Anterior')
        self.pagina_label = QtWidgets.QLabel('Página: 0/0')
        self.proxima_pagina_button = QtWidgets.QPushButton('Próxima Página')

        paginas_layout.addWidget(self.pagina_anterior_button)
        paginas_layout.addWidget(self.pagina_label)
        paginas_layout.addWidget(self.proxima_pagina_button)

        # Conectar botões
        procurar_button.clicked.connect(self.procurar_pdfs)
        pesquisar_button.clicked.connect(self.pesquisar_pdf)
        imprimir_button.clicked.connect(self.imprimir_pdf)
        aumentar_escala_button.clicked.connect(self.aumentar_escala)
        diminuir_escala_button.clicked.connect(self.diminuir_escala)
        enviar_email_button.clicked.connect(self.enviar_por_email)
        excluir_button.clicked.connect(self.excluir_pdf)
        atualizar_button.clicked.connect(self.atualizar_lista_pdfs)  # Conectar novo botão
        self.pagina_anterior_button.clicked.connect(self.pagina_anterior)
        self.proxima_pagina_button.clicked.connect(self.proxima_pagina)

        # Adicionar widgets ao layout
        lista_layout.addWidget(atualizar_button)  # Adicionar botão de atualizar no topo
        lista_layout.addWidget(enviar_email_button)
        lista_layout.addWidget(self.pesquisa_input)
        lista_layout.addWidget(pesquisar_button)
        lista_layout.addWidget(self.lista_pdfs)
        lista_layout.addWidget(procurar_button)
        lista_layout.addWidget(imprimir_button)
        lista_layout.addWidget(aumentar_escala_button)
        lista_layout.addWidget(diminuir_escala_button)
        lista_layout.addWidget(excluir_button)
        lista_layout.addLayout(paginas_layout)

        self.lista_pdfs.itemDoubleClicked.connect(self.abrir_pdf_selecionado)

        # Configurar QScrollArea para visualização
        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)

        self.image_label = QtWidgets.QLabel()
        self.image_label.setAlignment(QtCore.Qt.AlignCenter)
        scroll_area.setWidget(self.image_label)

        # Adicionar os layouts principais
        layout.addLayout(lista_layout, 1)
        layout.addWidget(scroll_area, 2)

        self.setLayout(layout)

        # Inicializar a pasta de PDFs
        self.pasta_pdfs = get_pdf_directory()
        if not os.path.exists(self.pasta_pdfs):
            try:
                os.makedirs(self.pasta_pdfs)
            except OSError as e:
                QtWidgets.QMessageBox.warning(self, 'Erro', f'Não foi possível criar a pasta "pdfs": {str(e)}')
                return

        self.pasta_selecionada = self.pasta_pdfs
        self.procurar_pdfs()


    def is_directory_writable(self, directory):
        try:
            testfile = tempfile.TemporaryFile(dir=directory)
            testfile.close()
        except (OSError, IOError) as e:
            print(f"Diretório não tem permissão de escrita: {directory}")
            return False
        return True

    def procurar_pdfs(self):
        self.lista_pdfs.clear()
        self.pdf_map = {}

        try:
            session = self.Session()
            pdfs = session.query(PDFArquivo).order_by(PDFArquivo.data_criacao.desc()).all()

            # Criar diretório temporário se não existir
            pdf_dir = get_pdf_directory()
            os.makedirs(pdf_dir, exist_ok=True)

            for pdf in pdfs:
                # Sanitizar o nome do arquivo substituindo / por _
                nome_arquivo_safe = pdf.nome_arquivo.replace('/', '_')
                nome_display = f"{pdf.nome_arquivo} (OS: {pdf.ordem_servico}) - ID: {pdf.id}"
                self.lista_pdfs.addItem(nome_display)

                # Usar nome sanitizado para o arquivo temporário
                temp_path = os.path.join(pdf_dir, f"{pdf.id}_{nome_arquivo_safe}")

                try:
                    with open(temp_path, 'wb') as f:
                        f.write(pdf.conteudo)

                    self.pdf_map[nome_display] = {
                        'path': temp_path,
                        'id': pdf.id,
                        'ordem_servico': pdf.ordem_servico,
                        'nome_arquivo': pdf.nome_arquivo
                    }
                except Exception as e:
                    print(f"Erro ao salvar arquivo temporário {nome_display}: {str(e)}")
                    logging.error(f"Erro ao salvar arquivo temporário: {str(e)}")
                    continue

        except Exception as e:
            QtWidgets.QMessageBox.warning(self, 'Erro', f'Erro ao buscar PDFs: {str(e)}')
        finally:
            session.close()

    def pesquisar_pdf(self):
        """Busca PDFs no banco de dados com filtro"""
        filtro = self.pesquisa_input.text().lower()
        self.lista_pdfs.clear()

        try:
            session = self.Session()
            query = session.query(PDFArquivo)

            if filtro:
                query = query.filter(
                    PDFArquivo.nome_arquivo.ilike(f'%{filtro}%') |
                    PDFArquivo.ordem_servico.ilike(f'%{filtro}%')
                )

            pdfs = query.order_by(PDFArquivo.data_criacao.desc()).all()

            # Criar diretório temporário se não existir
            pdf_dir = get_pdf_directory()
            os.makedirs(pdf_dir, exist_ok=True)

            self.pdf_map.clear()
            for pdf in pdfs:
                nome_display = f"{pdf.nome_arquivo} (OS: {pdf.ordem_servico}) - ID: {pdf.id}"
                self.lista_pdfs.addItem(nome_display)

                # Salvar temporariamente para visualização
                temp_path = os.path.join(pdf_dir, f"{pdf.id}_{pdf.nome_arquivo}")

                try:
                    with open(temp_path, 'wb') as f:
                        f.write(pdf.conteudo)

                    self.pdf_map[nome_display] = {
                        'path': temp_path,
                        'id': pdf.id,
                        'ordem_servico': pdf.ordem_servico,
                        'nome_arquivo': pdf.nome_arquivo
                    }
                except Exception as e:
                    print(f"Erro ao salvar arquivo temporário {nome_display}: {str(e)}")
                    continue

        except Exception as e:
            print(f"Erro ao pesquisar PDFs: {str(e)}")
            QtWidgets.QMessageBox.warning(self, 'Erro', f'Erro ao pesquisar PDFs: {str(e)}')
        finally:
            session.close()

    def abrir_pdf_selecionado(self):
        item_selecionado = self.lista_pdfs.currentItem()
        if item_selecionado:
            pdf_nome = item_selecionado.text()
            if pdf_nome in self.pdf_map:
                pdf_info = self.pdf_map[pdf_nome]
                self.exibir_pdf(pdf_info['path'])
        else:
            QtWidgets.QMessageBox.warning(self, 'Erro', 'Nenhum PDF selecionado.')

    def exibir_pdf(self, pdf_filename):
        """Exibe uma página específica do PDF"""
        try:
            if not os.path.exists(pdf_filename):
                QtWidgets.QMessageBox.warning(self, 'Erro', 'O arquivo PDF não existe.')
                return

            # Fecha o documento atual se existir
            if self.current_doc is not None:
                self.current_doc.close()

            # Abre o novo documento
            self.current_doc = fitz.open(pdf_filename)

            # Verifica se o documento tem páginas
            if self.current_doc.page_count == 0:
                QtWidgets.QMessageBox.warning(self, 'Erro', 'O PDF está vazio.')
                return

            # Atualiza o total de páginas
            self.total_pages = self.current_doc.page_count

            # Verifica se a página atual é válida
            if self.current_page >= self.total_pages:
                self.current_page = 0

            # Atualiza o label de páginas
            self.pagina_label.setText(f'Página: {self.current_page + 1}/{self.total_pages}')

            # Habilita/desabilita botões de navegação
            self.pagina_anterior_button.setEnabled(self.current_page > 0)
            self.proxima_pagina_button.setEnabled(self.current_page < self.total_pages - 1)

            try:
                # Carrega a página atual
                pagina = self.current_doc[self.current_page]  # Usando indexação direta
                pix = pagina.get_pixmap(matrix=fitz.Matrix(self.scale_factor, self.scale_factor))

                # Converte para QImage
                img = QtGui.QImage(pix.samples, pix.width, pix.height, pix.stride, QtGui.QImage.Format_RGB888)

                # Exibe a imagem
                pixmap = QtGui.QPixmap.fromImage(img)
                self.image_label.setPixmap(pixmap)
                self.image_label.adjustSize()

            except Exception as e:
                QtWidgets.QMessageBox.warning(self, 'Erro',
                                              f'Erro ao carregar a página {self.current_page + 1}: {str(e)}')

        except Exception as e:
            QtWidgets.QMessageBox.warning(self, 'Erro', f'Erro ao abrir o PDF: {str(e)}')
            if self.current_doc:
                self.current_doc.close()
                self.current_doc = None

    def atualizar_lista_pdfs(self):
        """Método para atualizar a lista de PDFs"""
        try:
            # Limpar a visualização atual
            self.image_label.clear()
            self.pagina_label.setText('Página: 0/0')
            self.current_page = 0
            if self.current_doc:
                self.current_doc.close()
                self.current_doc = None

            # Limpar mapa de PDFs antigo
            for pdf_info in self.pdf_map.values():
                try:
                    # Remover arquivos temporários
                    if os.path.exists(pdf_info['path']):
                        os.remove(pdf_info['path'])
                except Exception as e:
                    logging.error(f"Erro ao remover arquivo temporário: {str(e)}")

            self.pdf_map.clear()
            self.lista_pdfs.clear()

            # Recarregar PDFs do banco de dados
            session = self.Session()
            try:
                pdfs = session.query(PDFArquivo).order_by(PDFArquivo.data_criacao.desc()).all()

                # Criar diretório temporário se não existir
                pdf_dir = get_pdf_directory()
                os.makedirs(pdf_dir, exist_ok=True)

                for pdf in pdfs:
                    # Sanitizar o nome do arquivo
                    nome_arquivo_safe = pdf.nome_arquivo.replace('/', '_')
                    nome_display = f"{pdf.nome_arquivo} (OS: {pdf.ordem_servico}) - ID: {pdf.id}"
                    self.lista_pdfs.addItem(nome_display)

                    # Usar nome sanitizado para o arquivo temporário
                    temp_path = os.path.join(pdf_dir, f"{pdf.id}_{nome_arquivo_safe}")

                    try:
                        with open(temp_path, 'wb') as f:
                            f.write(pdf.conteudo)

                        self.pdf_map[nome_display] = {
                            'path': temp_path,
                            'id': pdf.id,
                            'ordem_servico': pdf.ordem_servico,
                            'nome_arquivo': pdf.nome_arquivo
                        }
                    except Exception as e:
                        logging.error(f"Erro ao salvar arquivo temporário {nome_display}: {str(e)}")
                        continue

            except Exception as e:
                logging.error(f"Erro ao buscar PDFs do banco de dados: {str(e)}")
                raise
            finally:
                session.close()

        except Exception as e:
            logging.error(f"Erro ao atualizar lista de PDFs: {str(e)}")
            QMessageBox.warning(self, 'Erro', f'Erro ao atualizar a lista de PDFs: {str(e)}')
        else:
            self.pesquisa_input.clear()  # Limpa o campo de pesquisa
    def pagina_anterior(self):
        """Navega para a página anterior do PDF"""
        if self.current_doc and self.current_page > 0:
            self.current_page -= 1
            self.atualizar_exibicao_pdf()

    def proxima_pagina(self):
        """Navega para a próxima página do PDF"""
        if self.current_doc and self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.atualizar_exibicao_pdf()
    def aumentar_escala(self):
        self.scale_factor *= 1.2  # Aumenta a escala em 20%
        self.atualizar_exibicao_pdf()

    def diminuir_escala(self):
        self.scale_factor *= 0.8  # Diminui a escala em 20%
        self.atualizar_exibicao_pdf()

    def atualizar_exibicao_pdf(self):
        """Atualiza a exibição do PDF atual"""
        item_selecionado = self.lista_pdfs.currentItem()
        if item_selecionado:
            pdf_nome = item_selecionado.text()
            if pdf_nome in self.pdf_map:
                pdf_info = self.pdf_map[pdf_nome]
                self.exibir_pdf(pdf_info['path'])

    def imprimir_pdf(self):
        try:
            item_selecionado = self.lista_pdfs.currentItem()
            if item_selecionado:
                pdf_nome = item_selecionado.text()
                if pdf_nome in self.pdf_map:
                    pdf_info = self.pdf_map[pdf_nome]
                    pdf_filename = pdf_info['path']  # Pega apenas o caminho do arquivo

                    doc = fitz.open(pdf_filename)
                    pagina = doc.load_page(0)
                    pix = pagina.get_pixmap(matrix=fitz.Matrix(self.scale_factor, self.scale_factor))

                    img = QtGui.QImage(pix.samples, pix.width, pix.height, pix.stride, QtGui.QImage.Format_RGB888)

                    printer = QtPrintSupport.QPrinter()
                    dialog = QtPrintSupport.QPrintDialog(printer, self)
                    if dialog.exec_() == QtWidgets.QDialog.Accepted:
                        painter = QtGui.QPainter(printer)
                        painter.drawImage(0, 0, img)
                        painter.end()
                        QtWidgets.QMessageBox.information(self, 'Sucesso', 'PDF enviado para a impressora.')
                    doc.close()
                else:
                    QtWidgets.QMessageBox.warning(self, 'Erro', 'Nenhum PDF selecionado.')
            else:
                QtWidgets.QMessageBox.warning(self, 'Erro', 'Nenhum PDF selecionado.')
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, 'Erro', f'Não foi possível imprimir o PDF: {str(e)}')

    def enviar_por_email(self):
        item_selecionado = self.lista_pdfs.currentItem()
        if item_selecionado:
            pdf_nome = item_selecionado.text()
            if pdf_nome in self.pdf_map:
                pdf_info = self.pdf_map[pdf_nome]
                pdf_filename = pdf_info['path']

                # Abre um diálogo para pedir o email do destinatário
                email_destino, ok = QtWidgets.QInputDialog.getText(self, 'Enviar PDF por Email',
                                                                   'Digite o email do destinatário:')
                if not ok or not email_destino:
                    return

                try:
                    # Configurações de email
                    email_remetente = "controledemateriais275@gmail.com"
                    senha_remetente = "ottdxsmzsuspjojd"

                    # Criar a mensagem do email
                    msg = MIMEMultipart()
                    msg['From'] = email_remetente
                    msg['To'] = email_destino
                    msg['Subject'] = 'Envio de PDF'

                    # Corpo do email
                    corpo_email = 'Segue em anexo o PDF solicitado.'
                    msg.attach(MIMEText(corpo_email, 'plain'))

                    # Anexar o PDF
                    attachment = open(pdf_filename, "rb")
                    part = MIMEBase('application', 'pdf')  # Mudado para 'application/pdf'
                    part.set_payload(attachment.read())
                    encoders.encode_base64(part)

                    # Pega o nome original do arquivo
                    nome_arquivo = pdf_info['nome_arquivo']
                    # Garante que o arquivo tenha a extensão .pdf
                    if not nome_arquivo.lower().endswith('.pdf'):
                        nome_arquivo += '.pdf'

                    # Define o tipo de conteúdo como PDF
                    part.add_header('Content-Type', 'application/pdf')
                    part.add_header('Content-Disposition', f'attachment; filename="{nome_arquivo}"')

                    msg.attach(part)
                    attachment.close()  # Fecha o arquivo após uso

                    # Configura o servidor SMTP (este exemplo usa Gmail)
                    servidor = smtplib.SMTP('smtp.gmail.com', 587)
                    servidor.starttls()  # Segurança TLS
                    servidor.login(email_remetente, senha_remetente)

                    # Enviar o email
                    texto = msg.as_string()
                    servidor.sendmail(email_remetente, email_destino, texto)
                    servidor.quit()

                    QtWidgets.QMessageBox.information(self, 'Sucesso', 'Email enviado com sucesso.')
                except Exception as e:
                    QtWidgets.QMessageBox.warning(self, 'Erro', f'Erro ao enviar email: {str(e)}')
                    if 'attachment' in locals():
                        attachment.close()  # Garante que o arquivo seja fechado mesmo em caso de erro
            else:
                QtWidgets.QMessageBox.warning(self, 'Erro', 'Nenhum PDF selecionado.')
        else:
            QtWidgets.QMessageBox.warning(self, 'Erro', 'Nenhum PDF selecionado.')

    def exibir_pdf(self, pdf_filename):
        """Exibe uma página específica do PDF"""
        try:
            if not os.path.exists(pdf_filename):
                QtWidgets.QMessageBox.warning(self, 'Erro', 'O arquivo PDF não existe.')
                return

            # Fecha o documento atual se existir
            if self.current_doc is not None:
                self.current_doc.close()

            # Abre o novo documento
            self.current_doc = fitz.open(pdf_filename)

            # Verifica se o documento tem páginas
            if self.current_doc.page_count == 0:
                QtWidgets.QMessageBox.warning(self, 'Erro', 'O PDF está vazio.')
                return

            # Atualiza o total de páginas
            self.total_pages = self.current_doc.page_count

            # Verifica se a página atual é válida
            if self.current_page >= self.total_pages:
                self.current_page = 0

            # Atualiza o label de páginas
            self.pagina_label.setText(f'Página: {self.current_page + 1}/{self.total_pages}')

            # Habilita/desabilita botões de navegação
            self.pagina_anterior_button.setEnabled(self.current_page > 0)
            self.proxima_pagina_button.setEnabled(self.current_page < self.total_pages - 1)

            # Carrega a página atual
            pagina = self.current_doc[self.current_page]
            pix = pagina.get_pixmap(matrix=fitz.Matrix(self.scale_factor, self.scale_factor))
            img = QtGui.QImage(pix.samples, pix.width, pix.height, pix.stride, QtGui.QImage.Format_RGB888)

            # Exibe a imagem
            pixmap = QtGui.QPixmap.fromImage(img)
            self.image_label.setPixmap(pixmap)
            self.image_label.adjustSize()

        except Exception as e:
            QtWidgets.QMessageBox.warning(self, 'Erro', f'Erro ao abrir o PDF: {str(e)}')
            if self.current_doc:
                self.current_doc.close()
                self.current_doc = None

    def excluir_pdf(self):
        """Função para excluir o PDF selecionado do banco de dados"""
        item_selecionado = self.lista_pdfs.currentItem()
        if not item_selecionado:
            QtWidgets.QMessageBox.warning(self, 'Erro', 'Nenhum PDF selecionado.')
            return

        nome_display = item_selecionado.text()
        if nome_display not in self.pdf_map:
            QtWidgets.QMessageBox.warning(self, 'Erro', 'PDF não encontrado.')
            return

        # Confirmar a exclusão
        resposta = QtWidgets.QMessageBox.question(
            self,
            'Confirmar Exclusão',
            f'Tem certeza que deseja excluir o PDF:\n{nome_display}?\nEsta ação não pode ser desfeita.',
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )

        if resposta == QtWidgets.QMessageBox.Yes:
            try:
                # Fecha o documento atual se for o que está sendo excluído
                if self.current_doc is not None:
                    self.current_doc.close()
                    self.current_doc = None

                # Excluir do banco de dados usando o ID específico
                session = self.Session()
                pdf_id = self.pdf_map[nome_display]['id']
                pdf_arquivo = session.query(PDFArquivo).get(pdf_id)

                if pdf_arquivo:
                    session.delete(pdf_arquivo)
                    session.commit()

                    # Excluir arquivo físico
                    pdf_path = self.pdf_map[nome_display]['path']
                    if os.path.exists(pdf_path):
                        os.remove(pdf_path)

                    # Remover da interface
                    self.lista_pdfs.takeItem(self.lista_pdfs.row(item_selecionado))
                    del self.pdf_map[nome_display]

                    # Limpar a visualização
                    self.image_label.clear()
                    self.pagina_label.setText('Página: 0/0')
                    self.current_page = 0

                    QtWidgets.QMessageBox.information(self, 'Sucesso', 'PDF excluído do banco de dados com sucesso.')
                else:
                    QtWidgets.QMessageBox.warning(self, 'Erro', 'PDF não encontrado no banco de dados.')

            except Exception as e:
                QtWidgets.QMessageBox.critical(self, 'Erro', f'Erro ao excluir PDF do banco de dados: {str(e)}')
                session.rollback()
            finally:
                session.close()

    # Adicionar este método na classe TelaProcurarPDF
    def excluir_pdfs_por_os(self, ordem_servico):
        """
        Exclui todos os PDFs associados a uma ordem de serviço específica.

        Args:
            ordem_servico: Número da OS cujos PDFs devem ser excluídos

        Returns:
            bool: True se a exclusão foi bem sucedida, False caso contrário
        """
        try:
            session = self.Session()
            # Buscar todos os PDFs vinculados à OS informada
            pdfs_para_excluir = session.query(PDFArquivo).filter_by(ordem_servico=ordem_servico).all()

            for pdf in pdfs_para_excluir:
                # Montar o caminho do arquivo físico
                pdf_path = os.path.join(get_pdf_directory(), f"{pdf.id}_{pdf.nome_arquivo}")

                # Excluir o arquivo físico se ele existir
                if os.path.exists(pdf_path):
                    try:
                        os.remove(pdf_path)
                    except Exception as e:
                        logging.error(f"Erro ao excluir arquivo físico {pdf_path}: {str(e)}")

                # Excluir o registro do banco de dados
                session.delete(pdf)

            session.commit()
            logging.info(f"PDFs da OS {ordem_servico} excluídos com sucesso")
            return True

        except Exception as e:
            logging.error(f"Erro ao excluir PDFs da OS {ordem_servico}: {str(e)}")
            session.rollback()
            return False
        finally:
            session.close()