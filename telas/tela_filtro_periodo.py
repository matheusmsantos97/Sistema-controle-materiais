# filtro_periodo.py
from PyQt5.QtWidgets import (QGroupBox, QVBoxLayout, QHBoxLayout, QPushButton,
                             QDateEdit, QLabel, QComboBox, QCheckBox, QSpinBox)
from PyQt5.QtCore import Qt, QDate, pyqtSignal
from datetime import datetime, timedelta


class FiltroPeriodoWidget(QGroupBox):
    """Widget especializado para filtro por período com opções pré-definidas"""

    # Sinal emitido quando o filtro é aplicado
    filtroAplicado = pyqtSignal(object)  # Emite dict com data_inicio e data_fim

    def __init__(self, parent=None):
        super().__init__("Filtro por Período", parent)
        self.setupUI()
        self.aplicar_estilos()

    def setupUI(self):
        layout = QVBoxLayout()

        # ========== Seção 1: Períodos Rápidos ==========
        secao_rapida = QGroupBox("Seleção Rápida")
        layout_rapido = QVBoxLayout()

        # Linha 1: Botões de período comum
        linha1 = QHBoxLayout()

        self.btn_hoje = QPushButton("Hoje")
        self.btn_hoje.clicked.connect(lambda: self.selecionar_periodo_rapido('hoje'))
        linha1.addWidget(self.btn_hoje)

        self.btn_ontem = QPushButton("Ontem")
        self.btn_ontem.clicked.connect(lambda: self.selecionar_periodo_rapido('ontem'))
        linha1.addWidget(self.btn_ontem)

        self.btn_semana = QPushButton("Esta Semana")
        self.btn_semana.clicked.connect(lambda: self.selecionar_periodo_rapido('semana'))
        linha1.addWidget(self.btn_semana)

        layout_rapido.addLayout(linha1)

        # Linha 2: Períodos maiores
        linha2 = QHBoxLayout()

        self.btn_mes = QPushButton("Este Mês")
        self.btn_mes.clicked.connect(lambda: self.selecionar_periodo_rapido('mes'))
        linha2.addWidget(self.btn_mes)

        self.btn_trimestre = QPushButton("Último Trimestre")
        self.btn_trimestre.clicked.connect(lambda: self.selecionar_periodo_rapido('trimestre'))
        linha2.addWidget(self.btn_trimestre)

        self.btn_ano = QPushButton("Este Ano")
        self.btn_ano.clicked.connect(lambda: self.selecionar_periodo_rapido('ano'))
        linha2.addWidget(self.btn_ano)

        layout_rapido.addLayout(linha2)

        # Linha 3: Últimos X dias
        linha3 = QHBoxLayout()
        linha3.addWidget(QLabel("Últimos"))

        self.spin_dias = QSpinBox()
        self.spin_dias.setMinimum(1)
        self.spin_dias.setMaximum(365)
        self.spin_dias.setValue(30)
        self.spin_dias.setSuffix(" dias")
        linha3.addWidget(self.spin_dias)

        self.btn_ultimos_dias = QPushButton("Aplicar")
        self.btn_ultimos_dias.clicked.connect(self.aplicar_ultimos_dias)
        linha3.addWidget(self.btn_ultimos_dias)

        linha3.addStretch()
        layout_rapido.addLayout(linha3)

        secao_rapida.setLayout(layout_rapido)
        layout.addWidget(secao_rapida)

        # ========== Seção 2: Período Personalizado ==========
        secao_personalizada = QGroupBox("Período Personalizado")
        layout_personalizado = QVBoxLayout()

        # Data inicial
        linha_inicio = QHBoxLayout()
        linha_inicio.addWidget(QLabel("Data Inicial:"))

        self.data_inicio = QDateEdit()
        self.data_inicio.setDate(QDate.currentDate().addDays(-30))
        self.data_inicio.setCalendarPopup(True)
        self.data_inicio.setDisplayFormat("dd/MM/yyyy")
        linha_inicio.addWidget(self.data_inicio)

        layout_personalizado.addLayout(linha_inicio)

        # Data final
        linha_fim = QHBoxLayout()
        linha_fim.addWidget(QLabel("Data Final:"))

        self.data_fim = QDateEdit()
        self.data_fim.setDate(QDate.currentDate())
        self.data_fim.setCalendarPopup(True)
        self.data_fim.setDisplayFormat("dd/MM/yyyy")
        linha_fim.addWidget(self.data_fim)

        layout_personalizado.addLayout(linha_fim)

        # Opções adicionais
        self.check_incluir_hoje = QCheckBox("Incluir hoje completo")
        self.check_incluir_hoje.setChecked(True)
        layout_personalizado.addWidget(self.check_incluir_hoje)

        # Botões de ação para período personalizado
        linha_botoes = QHBoxLayout()

        self.btn_aplicar_personalizado = QPushButton("🔍 Aplicar Filtro")
        self.btn_aplicar_personalizado.clicked.connect(self.aplicar_periodo_personalizado)
        linha_botoes.addWidget(self.btn_aplicar_personalizado)

        self.btn_limpar = QPushButton("🔄 Limpar")
        self.btn_limpar.clicked.connect(self.limpar_filtro)
        linha_botoes.addWidget(self.btn_limpar)

        layout_personalizado.addLayout(linha_botoes)

        secao_personalizada.setLayout(layout_personalizado)
        layout.addWidget(secao_personalizada)

        # ========== Seção 3: Comparação de Períodos ==========
        secao_comparacao = QGroupBox("Comparação de Períodos")
        layout_comparacao = QVBoxLayout()

        self.check_comparar = QCheckBox("Ativar comparação com período anterior")
        self.check_comparar.stateChanged.connect(self.toggle_comparacao)
        layout_comparacao.addWidget(self.check_comparar)

        self.combo_comparacao = QComboBox()
        self.combo_comparacao.addItems([
            "Período anterior igual",
            "Mesmo período ano anterior",
            "Mesmo período mês anterior"
        ])
        self.combo_comparacao.setEnabled(False)
        layout_comparacao.addWidget(self.combo_comparacao)

        secao_comparacao.setLayout(layout_comparacao)
        layout.addWidget(secao_comparacao)

        # ========== Seção 4: Informações do Filtro ==========
        self.label_info = QLabel("Nenhum filtro aplicado")
        self.label_info.setAlignment(Qt.AlignCenter)
        self.label_info.setStyleSheet("""
            QLabel {
                background-color: #e8f4f8;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
        """)
        layout.addWidget(self.label_info)

        self.setLayout(layout)

    def aplicar_estilos(self):
        """Aplica estilos CSS ao widget"""
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                margin-top: 1ex;
                padding-top: 10px;
                background-color: white;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #2c3e50;
            }

            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 6px 12px;
                border-radius: 4px;
                font-weight: normal;
                min-height: 24px;
            }

            QPushButton:hover {
                background-color: #2980b9;
            }

            QPushButton:pressed {
                background-color: #21618c;
            }

            QDateEdit {
                padding: 4px;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
            }

            QSpinBox {
                padding: 4px;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
            }
        """)

    def selecionar_periodo_rapido(self, tipo):
        """Seleciona um período pré-definido"""
        hoje = QDate.currentDate()

        if tipo == 'hoje':
            data_inicio = hoje
            data_fim = hoje
        elif tipo == 'ontem':
            data_inicio = hoje.addDays(-1)
            data_fim = hoje.addDays(-1)
        elif tipo == 'semana':
            # Início da semana (segunda-feira)
            dia_semana = hoje.dayOfWeek()
            data_inicio = hoje.addDays(-(dia_semana - 1))
            data_fim = hoje
        elif tipo == 'mes':
            data_inicio = QDate(hoje.year(), hoje.month(), 1)
            data_fim = hoje
        elif tipo == 'trimestre':
            data_inicio = hoje.addMonths(-3)
            data_fim = hoje
        elif tipo == 'ano':
            data_inicio = QDate(hoje.year(), 1, 1)
            data_fim = hoje
        else:
            return

        self.data_inicio.setDate(data_inicio)
        self.data_fim.setDate(data_fim)
        self.aplicar_filtro()

    def aplicar_ultimos_dias(self):
        """Aplica filtro para os últimos X dias"""
        dias = self.spin_dias.value()
        hoje = QDate.currentDate()

        self.data_inicio.setDate(hoje.addDays(-dias))
        self.data_fim.setDate(hoje)
        self.aplicar_filtro()

    def aplicar_periodo_personalizado(self):
        """Aplica o período personalizado selecionado"""
        self.aplicar_filtro()

    def aplicar_filtro(self):
        """Aplica o filtro e emite o sinal"""
        data_inicio = self.data_inicio.date().toPyDate()
        data_fim = self.data_fim.date().toPyDate()

        # Se incluir hoje completo, ajusta a data fim para o final do dia
        if self.check_incluir_hoje.isChecked() and data_fim == datetime.now().date():
            data_fim_completa = datetime.combine(data_fim, datetime.max.time())
        else:
            data_fim_completa = datetime.combine(data_fim, datetime.max.time())

        data_inicio_completa = datetime.combine(data_inicio, datetime.min.time())

        # Atualiza label de informação
        dias_total = (data_fim - data_inicio).days + 1
        self.label_info.setText(
            f"Período: {data_inicio.strftime('%d/%m/%Y')} a "
            f"{data_fim.strftime('%d/%m/%Y')} ({dias_total} dias)"
        )

        # Prepara dados para emissão
        filtro_data = {
            'data_inicio': data_inicio,
            'data_fim': data_fim,
            'data_inicio_completa': data_inicio_completa,
            'data_fim_completa': data_fim_completa,
            'comparar': self.check_comparar.isChecked(),
            'tipo_comparacao': self.combo_comparacao.currentText() if self.check_comparar.isChecked() else None
        }

        # Emite o sinal
        self.filtroAplicado.emit(filtro_data)

    def limpar_filtro(self):
        """Limpa o filtro e restaura valores padrão"""
        self.data_inicio.setDate(QDate.currentDate().addDays(-30))
        self.data_fim.setDate(QDate.currentDate())
        self.check_comparar.setChecked(False)
        self.combo_comparacao.setCurrentIndex(0)
        self.spin_dias.setValue(30)
        self.label_info.setText("Nenhum filtro aplicado")

        # Emite sinal com None para indicar que o filtro foi limpo
        self.filtroAplicado.emit(None)

    def toggle_comparacao(self, state):
        """Habilita/desabilita opções de comparação"""
        self.combo_comparacao.setEnabled(state == Qt.Checked)

    def get_periodo_comparacao(self):
        """Retorna o período de comparação baseado na seleção"""
        if not self.check_comparar.isChecked():
            return None

        data_inicio = self.data_inicio.date().toPyDate()
        data_fim = self.data_fim.date().toPyDate()
        tipo = self.combo_comparacao.currentText()

        if tipo == "Período anterior igual":
            dias = (data_fim - data_inicio).days + 1
            comp_fim = data_inicio - timedelta(days=1)
            comp_inicio = comp_fim - timedelta(days=dias - 1)
        elif tipo == "Mesmo período ano anterior":
            comp_inicio = data_inicio.replace(year=data_inicio.year - 1)
            comp_fim = data_fim.replace(year=data_fim.year - 1)
        elif tipo == "Mesmo período mês anterior":
            # Cuidado com mudança de ano
            if data_inicio.month == 1:
                comp_inicio = data_inicio.replace(year=data_inicio.year - 1, month=12)
            else:
                comp_inicio = data_inicio.replace(month=data_inicio.month - 1)

            if data_fim.month == 1:
                comp_fim = data_fim.replace(year=data_fim.year - 1, month=12)
            else:
                comp_fim = data_fim.replace(month=data_fim.month - 1)
        else:
            return None

        return {
            'data_inicio': comp_inicio,
            'data_fim': comp_fim
        }