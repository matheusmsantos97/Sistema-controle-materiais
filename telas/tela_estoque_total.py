import csv
from datetime import datetime
from venv import logger

from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtWidgets import QFileDialog
from openpyxl.styles import PatternFill,Font, Alignment, Border, Side
from openpyxl.workbook import Workbook
from sqlalchemy import text
import unicodedata
from PyQt5.QtCore import QTimer

from banco_de_dados import Material, Estoque
from database_config import session_scope
from telas.tela_base import TelaBaseComESC

def normalizar_texto(texto):
    """Remove acentos e converte para minúsculo"""
    if not texto:
        return ""
    texto_sem_acento = unicodedata.normalize('NFD', texto)
    texto_sem_acento = ''.join(char for char in texto_sem_acento if unicodedata.category(char) != 'Mn')
    return texto_sem_acento.lower()


class TelaEstoque(TelaBaseComESC):
    def __init__(self):
        super().__init__()
        # Timer para pesquisa dinâmica
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.filtrar_dados)
        self.setWindowTitle('Estoque Total')
        self.setGeometry(100, 100, 800, 600)
        self.showMaximized()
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
            QTableWidget QLineEdit {
                padding: 2px;
                border-radius: 0px;
                background-color: white;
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
            QTableWidget::item {
                padding: 4px;
            }
            QTableWidget::indicator {
                width: 18px;
                height: 18px;
                background-color: white;
                border: 2px solid #546e7a;
                border-radius: 3px;
            }
            QTableWidget::indicator:checked {
                background-color: #546e7a;
                border: 2px solid #546e7a;
                image: url(data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIiIGhlaWdodD0iMTIiIHZpZXdCb3g9IjAgMCAxMiAxMiIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cGF0aCBkPSJNMTAgMkw0LjUgOC41TDIgNiIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBmaWxsPSJub25lIi8+PC9zdmc+);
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
            QComboBox::down-arrow {
                image: url(down_arrow.png);
            }
        """)
        self.init_ui()

    def init_ui(self):
        layout = QtWidgets.QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)


        title_label = QtWidgets.QLabel("Estoque Total")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        title_label.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            color: #0D47A1;
            background-color: transparent;
            padding: 10px;
        """)
        layout.addWidget(title_label)



        self.campo_pesquisa = QtWidgets.QLineEdit()
        self.campo_pesquisa.setPlaceholderText("Pesquisar por Nome ou ID...")
        self.campo_pesquisa.textChanged.connect(self.iniciar_pesquisa_dinamica)
        layout.addWidget(self.campo_pesquisa)

        self.combo_status = QtWidgets.QComboBox()
        self.combo_status.addItems(["Todos", "Normal", "Alerta", "Urgente"])
        self.combo_status.currentTextChanged.connect(self.filtrar_dados)
        layout.addWidget(self.combo_status)



        self.tabela_estoque = QtWidgets.QTableWidget()
        self.tabela_estoque.setColumnCount(8)

        self.tabela_estoque.setColumnWidth(0, 80)  # ID
        self.tabela_estoque.setColumnWidth(1, 200)  # Nome do Produto
        self.tabela_estoque.setColumnWidth(2, 100)  # Quantidade
        self.tabela_estoque.setColumnWidth(3, 100)  # Unidade de Medida
        self.tabela_estoque.setColumnWidth(4, 140)  # Quantidade Mínima
        self.tabela_estoque.setColumnWidth(5, 100)  # Status
        self.tabela_estoque.setColumnWidth(6, 350)  # Observação - largura aumentada
        self.tabela_estoque.setColumnWidth(7, 80)  # Monitorar
        
        # Permite que a coluna de Observação seja redimensionável pelo usuário
        self.tabela_estoque.horizontalHeader().setSectionResizeMode(6, QtWidgets.QHeaderView.Interactive)

        self.tabela_estoque.setHorizontalHeaderLabels([
            'ID', 'Nome do Produto', 'Quantidade', 'Unidade de Medida',
            'Quantidade Mínima', 'Status', 'Observação', 'Monitorar'
        ])
        
        # Configurações adicionais para melhorar a edição
        self.tabela_estoque.setWordWrap(False)  # Desativa quebra de linha
        self.tabela_estoque.verticalHeader().setDefaultSectionSize(30)  # Altura mínima das linhas

        self.tabela_estoque.itemChanged.connect(self.on_item_changed)

        self.tabela_estoque.setEditTriggers(QtWidgets.QAbstractItemView.DoubleClicked)

        # Criar layout horizontal para os botões
        botoes_layout = QtWidgets.QHBoxLayout()

        # Botão existente de atualizar
        atualizar_button = QtWidgets.QPushButton('Atualizar Estoque')
        atualizar_button.setFixedSize(200, 50)
        atualizar_button.clicked.connect(self.carregar_dados)

        # Novo botão de backup
        backup_button = QtWidgets.QPushButton('Backup CSV')
        backup_button.setFixedSize(200, 50)
        backup_button.clicked.connect(self.fazer_backup)

        backup_excel_button = QtWidgets.QPushButton('Backup Excel')
        backup_excel_button.setFixedSize(200, 50)
        backup_excel_button.clicked.connect(self.fazer_backup_excel)

        # Adicionar botões ao layout horizontal
        botoes_layout.addWidget(atualizar_button)
        botoes_layout.addWidget(backup_button)
        botoes_layout.addWidget(backup_excel_button)
        botoes_layout.addStretch()

        # Adicionar o layout horizontal ao layout principal
        layout.addLayout(botoes_layout)

        # Adicionar a tabela ao layout
        layout.addWidget(self.tabela_estoque)

        # Configurar o layout da janela
        self.setLayout(layout)

        # Carregar dados iniciais
        self.carregar_dados()

    def on_item_changed(self, item):
        if item.column() == 6:  # Se a alteração foi na coluna Observação
            row = item.row()
            material_id = int(self.tabela_estoque.item(row, 0).text())
            nova_observacao = item.text().strip()

            try:
                with session_scope() as session:
                    estoque = session.query(Estoque).filter_by(material_id=material_id).first()
                    if estoque:
                        estoque.observacao = nova_observacao
                        session.commit()
                        logger.info(f"Observação atualizada para material ID {material_id}: {nova_observacao}")
                    else:
                        raise Exception(f"Estoque não encontrado para o material ID {material_id}")

            except Exception as e:
                logger.error(f"Erro ao atualizar observação: {str(e)}")
                QtWidgets.QMessageBox.critical(self, 'Erro',
                                               f'Erro ao atualizar observação: {str(e)}')
        
        elif item.column() == 7:  # Se a alteração foi na coluna Monitorar
            row = item.row()
            material_id = int(self.tabela_estoque.item(row, 0).text())
            monitorar = item.checkState() == QtCore.Qt.Checked

            try:
                with session_scope() as session:
                    estoque = session.query(Estoque).filter_by(material_id=material_id).first()
                    if estoque:
                        estoque.monitorar = monitorar
                        session.commit()
                        logger.info(f"Estado de monitoramento atualizado para material ID {material_id}: {monitorar}")

                        # Atualiza o status após salvar
                        self.atualizar_status(row)
                    else:
                        raise Exception(f"Estoque não encontrado para o material ID {material_id}")

            except Exception as e:
                logger.error(f"Erro ao atualizar estado de monitoramento: {str(e)}")
                QtWidgets.QMessageBox.critical(self, 'Erro',
                                               f'Erro ao atualizar estado de monitoramento: {str(e)}')
        
        elif item.column() == 4:  # Se a alteração foi na coluna de valor mínimo
            self.atualizar_valor_minimo(item)

    def fazer_backup_excel(self):
        try:
            # Gerar nome do arquivo com data e hora
            data_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
            nome_arquivo_sugerido = f"backup_estoque_{data_hora}.xlsx"

            # Abrir diálogo para escolher onde salvar o arquivo
            arquivo_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar Backup do Estoque em Excel",
                nome_arquivo_sugerido,
                "Excel Files (*.xlsx);;All Files (*)"
            )

            if arquivo_path:
                # Criar novo workbook e selecionar a planilha ativa
                wb = Workbook()
                ws = wb.active
                ws.title = "Estoque"

                # Definir estilos
                header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
                header_font = Font(color="FFFFFF", bold=True)
                cell_border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )

                # Definir cabeçalhos
                headers = ['ID', 'Nome do Produto', 'Quantidade', 'Unidade de Medida',
                           'Quantidade Mínima', 'Status', 'Observação']

                # Adicionar cabeçalhos com formatação
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.border = cell_border
                    cell.alignment = Alignment(horizontal='center', vertical='center')

                # Adicionar dados
                for row in range(self.tabela_estoque.rowCount()):
                    if not self.tabela_estoque.isRowHidden(row):
                        for col in range(7):  # Apenas as 7 primeiras colunas
                            item = self.tabela_estoque.item(row, col)
                            valor = item.text() if item else ''
                            cell = ws.cell(row=row + 2, column=col + 1, value=valor)
                            cell.border = cell_border
                            cell.alignment = Alignment(horizontal='center', vertical='center')

                            # Adicionar formatação condicional para status
                            if col == 5:  # Coluna de Status
                                if valor == 'Urgente':
                                    cell.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
                                    cell.font = Font(color="FFFFFF")
                                elif valor == 'Alerta':
                                    cell.fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")

                # Ajustar largura das colunas
                for col in ws.columns:
                    max_length = 0
                    column = col[0].column_letter
                    for cell in col:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = (max_length + 2)
                    ws.column_dimensions[column].width = adjusted_width

                # Adicionar informações do relatório
                ws.insert_rows(1, 2)
                titulo = ws.cell(row=1, column=1, value="Relatório de Estoque")
                titulo.font = Font(size=14, bold=True)
                ws.merge_cells('A1:G1')
                titulo.alignment = Alignment(horizontal='center')

                data_geracao = ws.cell(row=2, column=1,
                                       value=f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
                ws.merge_cells('A2:G2')
                data_geracao.alignment = Alignment(horizontal='center')

                # Salvar o arquivo
                wb.save(arquivo_path)

                QtWidgets.QMessageBox.information(
                    self,
                    'Sucesso',
                    f'Backup do estoque em Excel realizado com sucesso!\nSalvo em: {arquivo_path}'
                )

        except Exception as e:
            logger.error(f"Erro ao fazer backup do estoque em Excel: {str(e)}")
            QtWidgets.QMessageBox.critical(
                self,
                'Erro',
                f'Erro ao fazer backup do estoque em Excel: {str(e)}'
            )
            
    def fazer_backup(self):
        try:
            # Gerar nome do arquivo com data e hora
            data_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
            nome_arquivo_sugerido = f"backup_estoque_{data_hora}.csv"

            # Abrir diálogo para escolher onde salvar o arquivo
            arquivo_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salvar Backup do Estoque",
                nome_arquivo_sugerido,
                "CSV Files (*.csv);;All Files (*)"
            )

            if arquivo_path:
                with open(arquivo_path, 'w', newline='', encoding='utf-8') as arquivo_csv:
                    writer = csv.writer(arquivo_csv)

                    # Escrever cabeçalho
                    headers = ['ID', 'Nome do Produto', 'Quantidade', 'Unidade de Medida',
                               'Quantidade Mínima', 'Status', 'Observação']
                    writer.writerow(headers)

                    # Escrever dados
                    for row in range(self.tabela_estoque.rowCount()):
                        if not self.tabela_estoque.isRowHidden(row):
                            row_data = []
                            for col in range(7):  # Apenas as 7 primeiras colunas
                                item = self.tabela_estoque.item(row, col)
                                row_data.append(item.text() if item else '')
                            writer.writerow(row_data)

                    QtWidgets.QMessageBox.information(
                        self,
                        'Sucesso',
                        f'Backup do estoque realizado com sucesso!\nSalvo em: {arquivo_path}'
                    )

        except Exception as e:
            logger.error(f"Erro ao fazer backup do estoque: {str(e)}")
            QtWidgets.QMessageBox.critical(
                self,
                'Erro',
                f'Erro ao fazer backup do estoque: {str(e)}'
            )

    def carregar_dados(self):
        try:
            self.tabela_estoque.itemChanged.disconnect()
        except:
            pass

        try:
            with session_scope() as session:
                try:
                    session.execute(text("ROLLBACK"))
                    session.commit()

                    self.tabela_estoque.setRowCount(0)

                    # Atualiza a consulta para incluir o campo monitorar
                    # Adiciona ordenação por ID para manter a ordem consistente
                    estoques = session.query(
                        Material.id,
                        Material.nome,
                        Estoque.quantidade,
                        Estoque.valor_minimo,
                        Estoque.status,
                        Estoque.unidade_medida,
                        Estoque.observacao,
                        Estoque.monitorar
                    ).join(Estoque).order_by(Material.id).all()

                    logger.debug(f"Número de itens recuperados: {len(estoques)}")

                    for estoque in estoques:
                        try:
                            row_position = self.tabela_estoque.rowCount()
                            self.tabela_estoque.insertRow(row_position)

                            # Adiciona os itens existentes
                            self.tabela_estoque.setItem(row_position, 0,
                                                        QtWidgets.QTableWidgetItem(str(estoque.id or '')))
                            self.tabela_estoque.setItem(row_position, 1,
                                                        QtWidgets.QTableWidgetItem(str(estoque.nome or '')))
                            self.tabela_estoque.setItem(row_position, 2,
                                                        QtWidgets.QTableWidgetItem(str(estoque.quantidade or '0')))
                            self.tabela_estoque.setItem(row_position, 3,
                                                        QtWidgets.QTableWidgetItem(
                                                            str(estoque.unidade_medida or 'Unidade')))
                            self.tabela_estoque.setItem(row_position, 4,
                                                        QtWidgets.QTableWidgetItem(str(estoque.valor_minimo or '0')))
                            self.tabela_estoque.setItem(row_position, 5,
                                                        QtWidgets.QTableWidgetItem(str(estoque.status or 'Normal')))
                            self.tabela_estoque.setItem(row_position, 6,
                                                        QtWidgets.QTableWidgetItem(str(estoque.observacao or '')))

                            # Adiciona o checkbox com o estado salvo
                            monitorar_item = QtWidgets.QTableWidgetItem()
                            monitorar_item.setFlags(QtCore.Qt.ItemIsUserCheckable | QtCore.Qt.ItemIsEnabled)
                            monitorar_item.setCheckState(
                                QtCore.Qt.Checked if estoque.monitorar else QtCore.Qt.Unchecked)
                            self.tabela_estoque.setItem(row_position, 7, monitorar_item)

                            self.atualizar_status(row_position)
                        except Exception as row_error:
                            logger.error(f"Erro ao processar linha {row_position}: {str(row_error)}")
                            continue

                except Exception as query_error:
                    logger.error(f"Erro na consulta ao banco de dados: {str(query_error)}")
                    QtWidgets.QMessageBox.critical(self, 'Erro',
                                                   f'Erro ao consultar o banco de dados: {str(query_error)}')
                    return

        except Exception as e:
            logger.error(f"Erro ao carregar dados: {str(e)}")
            QtWidgets.QMessageBox.critical(self, 'Erro',
                                           f'Erro ao carregar dados: {str(e)}')
            return
        finally:
            try:
                self.tabela_estoque.itemChanged.connect(self.on_item_changed)
            except:
                pass

    def atualizar_status(self, row):
        try:
            # Verifica se o item deve ser monitorado
            monitorar_item = self.tabela_estoque.item(row, 7)
            if monitorar_item is None:
                monitorar_item = QtWidgets.QTableWidgetItem()
                monitorar_item.setCheckState(QtCore.Qt.Unchecked)
                self.tabela_estoque.setItem(row, 7, monitorar_item)

            # Se não estiver marcado para monitorar, mantém status normal
            if monitorar_item.checkState() != QtCore.Qt.Checked:
                status_item = self.tabela_estoque.item(row, 5)
                if status_item is None:
                    status_item = QtWidgets.QTableWidgetItem()
                    self.tabela_estoque.setItem(row, 5, status_item)
                status_item.setBackground(QtGui.QColor('white'))
                status_item.setText('Normal')
                return

            valor_minimo_item = self.tabela_estoque.item(row, 4)
            quantidade_item = self.tabela_estoque.item(row, 2)

            if valor_minimo_item is None or not valor_minimo_item.text() or quantidade_item is None or not quantidade_item.text():
                return

            try:
                valor_minimo = float(valor_minimo_item.text().replace(',', '.'))
                quantidade = float(quantidade_item.text().replace(',', '.'))
            except ValueError:
                logger.warning(f"Valores inválidos na linha {row}")
                return

            status_item = self.tabela_estoque.item(row, 5)
            if status_item is None:
                status_item = QtWidgets.QTableWidgetItem()
                self.tabela_estoque.setItem(row, 5, status_item)

            if quantidade <= valor_minimo:
                status_item.setBackground(QtGui.QColor('red'))
                status_item.setText('Urgente')
            elif quantidade <= 1.5 * valor_minimo:
                status_item.setBackground(QtGui.QColor('yellow'))
                status_item.setText('Alerta')
            else:
                status_item.setBackground(QtGui.QColor('white'))
                status_item.setText('Normal')

        except Exception as e:
            logger.error(f"Erro ao atualizar status da linha {row}: {str(e)}")

    def atualizar_valor_minimo(self, item):
        try:
            if item.column() == 4:  # Coluna do valor mínimo
                row = item.row()
                material_id = int(self.tabela_estoque.item(row, 0).text())

                # Verifica se o campo está vazio
                novo_valor_minimo_str = item.text().strip().replace(',', '.')
                if not novo_valor_minimo_str:
                    QtWidgets.QMessageBox.warning(self, 'Erro de Entrada',
                                                  'O valor mínimo não pode estar vazio.')
                    self.carregar_dados()
                    return

                try:
                    novo_valor_minimo = float(novo_valor_minimo_str)
                    if novo_valor_minimo < 0:
                        raise ValueError("O valor mínimo não pode ser negativo")
                except ValueError as e:
                    QtWidgets.QMessageBox.warning(self, 'Erro de Entrada',
                                                  'Por favor, insira um número válido e positivo para o valor mínimo.')
                    self.carregar_dados()
                    return

                try:
                    # Atualiza no banco de dados
                    with session_scope() as session:
                        # Primeiro, encontra o registro de estoque
                        estoque = session.query(Estoque).filter_by(material_id=material_id).first()
                        if estoque:
                            # Atualiza o valor mínimo
                            estoque.valor_minimo = novo_valor_minimo
                            # Atualiza o status baseado no novo valor mínimo
                            if estoque.quantidade <= novo_valor_minimo:
                                estoque.status = 'Urgente'
                            elif estoque.quantidade <= (1.5 * novo_valor_minimo):
                                estoque.status = 'Alerta'
                            else:
                                estoque.status = 'Normal'

                            session.commit()
                            logger.info(f"Valor mínimo atualizado para material ID {material_id}: {novo_valor_minimo}")

                            # Atualiza a interface
                            self.atualizar_status(row)

                        else:
                            raise Exception(f"Estoque não encontrado para o material ID {material_id}")

                except Exception as e:
                    logger.error(f"Erro ao atualizar banco de dados: {str(e)}")
                    QtWidgets.QMessageBox.critical(self, 'Erro',
                                                   f'Erro ao atualizar o banco de dados: {str(e)}')
                    self.carregar_dados()

        except Exception as e:
            logger.error(f"Erro ao atualizar valor mínimo: {str(e)}")
            QtWidgets.QMessageBox.critical(self, 'Erro',
                                           f'Erro ao atualizar valor mínimo: {str(e)}')
            self.carregar_dados()

    def iniciar_pesquisa_dinamica(self):
        """Inicia o timer para pesquisa dinâmica"""
        self.search_timer.stop()
        self.search_timer.start(300)  # 300ms de delay

    def filtrar_dados(self):
        texto_pesquisa = normalizar_texto(self.campo_pesquisa.text())
        status_filtro = self.combo_status.currentText()

        for row in range(self.tabela_estoque.rowCount()):
            item_id = self.tabela_estoque.item(row, 0)
            item_nome = self.tabela_estoque.item(row, 1)
            item_status = self.tabela_estoque.item(row, 5)
            item_observacao = self.tabela_estoque.item(row, 6)

            id_text = normalizar_texto(item_id.text()) if item_id else ''
            nome_text = normalizar_texto(item_nome.text()) if item_nome else ''
            status_text = item_status.text() if item_status else ''
            observacao_text = normalizar_texto(item_observacao.text()) if item_observacao else ''

            match_texto = texto_pesquisa in id_text or texto_pesquisa in nome_text or texto_pesquisa in observacao_text
            match_status = status_filtro == "Todos" or status_text == status_filtro

            self.tabela_estoque.setRowHidden(row, not (match_texto and match_status))