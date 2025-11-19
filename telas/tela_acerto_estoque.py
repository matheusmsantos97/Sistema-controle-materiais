from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QComboBox, QTableWidget, QTableWidgetItem,
                             QHeaderView, QMessageBox, QFrame, QFormLayout, QSizePolicy, QApplication)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QDoubleValidator
from PyQt5.QtWidgets import QGraphicsDropShadowEffect
from banco_de_dados import Material, Estoque, MovimentacaoEstoque
from database_config import session_scope
from sessao_usuario import SessaoUsuario
from telas.tela_base import TelaBaseComESC


class TelaAcertoEstoque(TelaBaseComESC):
    def __init__(self, parent=None):
        super().__init__(parent)

        # Configurar a janela como modal e independente
        self.setWindowModality(Qt.ApplicationModal)
        self.setWindowFlags(Qt.Window | Qt.WindowCloseButtonHint | Qt.WindowTitleHint)

        if not self.verificar_permissoes():
            return

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.buscar_material_por_codigo)
        self.init_ui()

        # Centralizar a janela na tela
        self.center_on_screen()

    def center_on_screen(self):
        # Obter a geometria da tela
        screen = QApplication.primaryScreen().geometry()
        # Obter a geometria da janela
        size = self.geometry()
        # Calcular o ponto central
        x = (screen.width() - size.width()) // 2
        y = (screen.height() - size.height()) // 2
        # Mover a janela
        self.move(x, y)

    def init_ui(self):
        self.setWindowTitle('Acerto de Estoque')
        self.resize(1000, 800)
        self.setMinimumSize(600, 400)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # Título
        title_label = QLabel("Acerto de Estoque")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #0D47A1; background-color: transparent;")
        main_layout.addWidget(title_label)

        # Frame para o formulário
        form_frame = QFrame()
        form_frame.setObjectName("formFrame")
        form_layout = QFormLayout(form_frame)
        form_layout.setLabelAlignment(Qt.AlignRight)
        form_layout.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        form_layout.setHorizontalSpacing(20)
        form_layout.setVerticalSpacing(15)

        # Campos do formulário com tamanhos ajustados
        self.codigo_input = QLineEdit()
        self.codigo_input.setMinimumWidth(400)  # Aumentar largura mínima
        self.codigo_input.setMinimumHeight(30)  # Aumentar altura mínima
        self.codigo_input.setPlaceholderText("Digite o código do material")
        self.codigo_input.textChanged.connect(self.iniciar_timer_busca)

        # Nome do material
        self.nome_material_label = QLabel('')
        self.nome_material_label.setMinimumWidth(400)
        self.nome_material_label.setMinimumHeight(30)

        # Quantidade atual
        self.quantidade_atual_label = QLabel('0')
        self.quantidade_atual_label.setMinimumWidth(400)
        self.quantidade_atual_label.setMinimumHeight(30)

        # Unidade de medida
        self.unidade_medida_label = QLabel('')
        self.unidade_medida_label.setMinimumWidth(400)
        self.unidade_medida_label.setMinimumHeight(30)

        # Quantidade a ajustar
        self.quantidade_input = QLineEdit()
        self.quantidade_input.setMinimumWidth(400)
        self.quantidade_input.setMinimumHeight(30)
        self.quantidade_input.setPlaceholderText("Quantidade a ajustar")
        self.quantidade_input.setValidator(QDoubleValidator())

        # Tipo de movimento
        self.tipo_movimento_combo = QComboBox()
        self.tipo_movimento_combo.setMinimumWidth(400)
        self.tipo_movimento_combo.setMinimumHeight(30)
        self.tipo_movimento_combo.addItems(['Adicionar', 'Remover'])

        # Justificativa
        self.justificativa_input = QLineEdit()
        self.justificativa_input.setMinimumWidth(400)
        self.justificativa_input.setMinimumHeight(30)
        self.justificativa_input.setPlaceholderText("Justificativa para o acerto")

        # Adicionar campos ao form layout
        form_layout.addRow('Código:', self.codigo_input)
        form_layout.addRow('Nome do Material:', self.nome_material_label)
        form_layout.addRow('Quantidade Atual:', self.quantidade_atual_label)
        form_layout.addRow('Unidade de Medida:', self.unidade_medida_label)
        form_layout.addRow('Quantidade:', self.quantidade_input)
        form_layout.addRow('Tipo de Movimento:', self.tipo_movimento_combo)
        form_layout.addRow('Justificativa:', self.justificativa_input)

        main_layout.addWidget(form_frame)

        # Botão de adicionar movimento
        add_button_layout = QHBoxLayout()
        add_button_layout.addStretch()
        self.add_movimento_button = QPushButton('Adicionar Movimento')
        self.add_movimento_button.setFixedSize(200, 40)
        self.add_movimento_button.clicked.connect(self.adicionar_movimento)
        add_button_layout.addWidget(self.add_movimento_button)
        add_button_layout.addStretch()
        main_layout.addLayout(add_button_layout)

        # Tabela de movimentos
        self.tabela_movimentos = QTableWidget()
        self.tabela_movimentos.setColumnCount(5)
        self.tabela_movimentos.setHorizontalHeaderLabels(['Código', 'Produto', 'Quantidade', 'Tipo', 'Justificativa'])
        self.tabela_movimentos.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela_movimentos.verticalHeader().setVisible(False)
        self.tabela_movimentos.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela_movimentos.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela_movimentos.setAlternatingRowColors(True)
        main_layout.addWidget(self.tabela_movimentos)

        # Botão de salvar
        save_button_layout = QHBoxLayout()
        save_button_layout.addStretch()
        self.save_button = QPushButton('Salvar Acertos')
        self.save_button.setFixedSize(200, 40)
        self.save_button.clicked.connect(self.salvar_acertos)
        save_button_layout.addWidget(self.save_button)
        save_button_layout.addStretch()
        main_layout.addLayout(save_button_layout)

        self.aplicar_estilo()

        self.movimentos = []

    def verificar_permissoes(self):
        if not SessaoUsuario.is_supervisor():
            QMessageBox.warning(
                self,
                "Acesso Negado",
                "Apenas supervisores podem acessar esta tela.",
                QMessageBox.Ok
            )
            # Fecha a tela e indica que a verificação falhou
            self.close()
            return False
        return True

    def iniciar_timer_busca(self):
        self.timer.start(300)  # Espera 300ms antes de iniciar a busca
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
                padding: 0;
                margin: 0;
                font-size: 14px;
                font-weight: bold;
                color: #37474f;
            }
            QLineEdit, QComboBox {
                background-color: rgba(255, 255, 255, 0.8);
                border: 1px solid #78909c;
                border-radius: 6px;
                padding: 8px;
                font-size: 13px;
                color: #37474f;
            }
            QLineEdit:focus, QComboBox:focus {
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
                color: #37474f;
                font-size: 13px;
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #90a4ae;
                color: white;
            }
            QFrame#formFrame {
                background: rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                padding: 10px;
            }
        """)

        form_frame = self.findChild(QFrame, "formFrame")
        if form_frame:
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(15)
            shadow.setColor(QColor(0, 0, 0, 40))
            shadow.setOffset(0, 5)
            form_frame.setGraphicsEffect(shadow)

    def buscar_material_por_codigo(self):
        codigo = self.codigo_input.text().strip()
        if codigo:
            with session_scope() as session:
                material = session.query(Material).filter(Material.id == codigo).first()
                if material:
                    self.nome_material_label.setText(material.nome)
                    self.unidade_medida_label.setText(material.unidade_medida)
                    self.atualizar_quantidade_atual(material.id)
                else:
                    self.nome_material_label.setText('Material não encontrado')
                    self.unidade_medida_label.setText('')
                    self.quantidade_atual_label.setText('0')
        else:
            self.nome_material_label.setText('')
            self.unidade_medida_label.setText('')
            self.quantidade_atual_label.setText('0')

    # Continue fazendo isso para todos os métodos que usam 'session'

    def atualizar_quantidade_atual(self, material_id):
        with session_scope() as session:
            estoque = session.query(Estoque).filter_by(material_id=material_id).first()
            if estoque:
                self.quantidade_atual_label.setText(str(estoque.quantidade))
            else:
                self.quantidade_atual_label.setText('0')

    def adicionar_movimento(self):
        material_id = self.codigo_input.text().strip()
        quantidade = self.quantidade_input.text().strip()
        tipo_movimento = self.tipo_movimento_combo.currentText()
        justificativa = self.justificativa_input.text().strip()
        unidade_medida = self.unidade_medida_label.text()

        if not material_id or not quantidade or not justificativa or not unidade_medida:
            QMessageBox.warning(self, "Aviso", "Preencha todos os campos corretamente.")
            return

        try:
            material_id = int(material_id)
            quantidade = float(quantidade)
            if quantidade <= 0:
                QMessageBox.warning(self, "Aviso", "A quantidade deve ser maior que zero.")
                return

            with session_scope() as session:
                material = session.query(Material).get(material_id)
                if not material:
                    QMessageBox.warning(self, "Aviso", "Material não encontrado.")
                    return

                movimento = {
                    'codigo': material.id,
                    'nome': material.nome,
                    'quantidade': quantidade,
                    'tipo': tipo_movimento,
                    'justificativa': justificativa,
                    'unidade_medida': unidade_medida
                }

            self.movimentos.append(movimento)
            self.atualizar_tabela()
            self.limpar_campos()

        except ValueError:
            QMessageBox.warning(self, "Aviso", "ID do material ou quantidade inválida. Verifique os dados inseridos.")
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao adicionar o movimento: {str(e)}")



    def atualizar_tabela(self):
        self.tabela_movimentos.setRowCount(0)
        self.tabela_movimentos.setColumnCount(6)
        self.tabela_movimentos.setHorizontalHeaderLabels(['Código', 'Nome', 'Quantidade', 'Tipo', 'Justificativa', 'Unidade de Medida'])
        for idx, movimento in enumerate(self.movimentos):
            self.tabela_movimentos.insertRow(idx)
            self.tabela_movimentos.setItem(idx, 0, QTableWidgetItem(str(movimento['codigo'])))
            self.tabela_movimentos.setItem(idx, 1, QTableWidgetItem(movimento['nome']))
            self.tabela_movimentos.setItem(idx, 2, QTableWidgetItem(str(movimento['quantidade'])))
            self.tabela_movimentos.setItem(idx, 3, QTableWidgetItem(movimento['tipo']))
            self.tabela_movimentos.setItem(idx, 4, QTableWidgetItem(movimento['justificativa']))
            self.tabela_movimentos.setItem(idx, 5, QTableWidgetItem(movimento['unidade_medida']))


    def limpar_campos(self):
        self.codigo_input.clear()
        self.nome_material_label.setText('')
        self.quantidade_input.clear()
        self.justificativa_input.clear()
        self.quantidade_atual_label.setText('0')
        self.unidade_medida_label.setText('')

    def salvar_acertos(self):
        if not SessaoUsuario.is_supervisor():
            QMessageBox.warning(self, "Acesso Negado", "Apenas supervisores podem salvar acertos de estoque.")
            return

        try:
            with session_scope() as session:
                for movimento in self.movimentos:
                    material_id = movimento['codigo']
                    quantidade = movimento['quantidade']
                    tipo_movimento = movimento['tipo']
                    justificativa = movimento['justificativa']
                    unidade_medida = movimento['unidade_medida']

                    estoque = session.query(Estoque).filter_by(material_id=material_id).first()
                    if not estoque:
                        estoque = Estoque(
                            material_id=material_id,
                            quantidade=0,
                            valor_minimo=0,
                            status='Normal',
                            unidade_medida=unidade_medida
                        )
                        session.add(estoque)
                    elif estoque.unidade_medida != unidade_medida:
                        raise ValueError(f"A unidade de medida '{unidade_medida}' não corresponde à unidade de medida existente '{estoque.unidade_medida}' para o material {movimento['nome']}")

                    if tipo_movimento == 'Adicionar':
                        estoque.quantidade += quantidade
                    else:  # Remover
                        if estoque.quantidade < quantidade:
                            raise ValueError(f"Quantidade insuficiente para o material {movimento['nome']}")
                        estoque.quantidade -= quantidade

                    movimentacao = MovimentacaoEstoque(
                        material_id=material_id,
                        tipo_movimento=tipo_movimento,
                        quantidade=quantidade,
                        justificativa=justificativa,
                        data_movimentacao=datetime.now()
                    )
                    session.add(movimentacao)

                session.commit()
            QMessageBox.information(self, "Sucesso", "Acertos de estoque salvos com sucesso!")
            self.limpar_todos_campos()
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao salvar acertos: {str(e)}")
    def limpar_todos_campos(self):
        self.limpar_campos()
        self.movimentos.clear()
        self.atualizar_tabela()