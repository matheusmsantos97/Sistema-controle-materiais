from datetime import datetime
from PyQt5.QtWidgets import QFileDialog, QMessageBox
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


class PDFGeneratorRelatorios:
    """Gerador de PDF específico para a tela de relatórios/movimentações"""
    
    def __init__(self):
        # Configurar estilos
        self.styles = getSampleStyleSheet()
        self._setup_styles()
    
    def _setup_styles(self):
        """Configura os estilos personalizados para o PDF"""
        self.title_style = ParagraphStyle(
            'CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=1,  # Centralizado
            textColor=colors.darkblue,
            fontName='Helvetica-Bold'
        )
        
        self.heading_style = ParagraphStyle(
            'CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceAfter=15,
            textColor=colors.darkblue,
            fontName='Helvetica-Bold'
        )
        
        self.normal_style = ParagraphStyle(
            'CustomNormal',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6,
            fontName='Helvetica'
        )
        
        self.small_style = ParagraphStyle(
            'CustomSmall',
            parent=self.styles['Normal'],
            fontSize=8,
            spaceAfter=4,
            fontName='Helvetica'
        )
    
    def gerar_pdf_movimentacoes(self, dados_relatorio, parent_widget):
        """Gera o relatório PDF de movimentações gerais"""
        try:
            # Definir nome do arquivo
            periodo = dados_relatorio.get('termo_pesquisa', 'movimentacoes')
            # Limpar caracteres especiais do nome do arquivo
            import re
            periodo_limpo = re.sub(r'[<>:"/\\|?*]', '_', periodo)
            filename = f"relatorio_movimentacoes_{periodo_limpo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            # Abrir diálogo para salvar
            filepath, _ = QFileDialog.getSaveFileName(
                parent_widget,
                "Salvar Relatório PDF",
                filename,
                "PDF Files (*.pdf);;All Files (*)"
            )
            
            if not filepath:
                return
            
            # Usar orientação paisagem para melhor aproveitamento do espaço
            doc = SimpleDocTemplate(
                filepath, 
                pagesize=landscape(A4),
                leftMargin=0.5*inch, 
                rightMargin=0.5*inch,
                topMargin=0.5*inch, 
                bottomMargin=0.5*inch
            )
            
            # Construir conteúdo
            story = []
            
            # Adicionar título
            self._add_title(story)
            
            # Adicionar resumo
            self._add_resumo_section(story, dados_relatorio)
            
            # Adicionar histórico de movimentações
            self._add_historico_section(story, dados_relatorio)
            
            # Adicionar rodapé
            self._add_footer(story)
            
            # Construir PDF
            doc.build(story)
            
            QMessageBox.information(
                parent_widget,
                'Sucesso',
                f'Relatório PDF gerado com sucesso!\nSalvo em: {filepath}'
            )
            
        except Exception as e:
            QMessageBox.critical(parent_widget, 'Erro', f'Erro ao gerar PDF: {str(e)}')
    
    def _add_title(self, story):
        """Adiciona o título do relatório"""
        story.append(Paragraph("RELATÓRIO DE MOVIMENTAÇÕES GERAIS", self.title_style))
        story.append(Spacer(1, 20))
    
    def _add_resumo_section(self, story, dados):
        """Adiciona a seção de resumo estatístico"""
        # Adicionar informações básicas do filtro
        termo_pesquisa = dados.get('termo_pesquisa', '')
        if termo_pesquisa:
            story.append(Paragraph(f"Filtro aplicado: {termo_pesquisa}", self.normal_style))
        else:
            story.append(Paragraph("Relatório: Todas as movimentações", self.normal_style))
        
        story.append(Paragraph(f"Data do relatório: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", self.normal_style))
        story.append(Spacer(1, 10))
        
        story.append(Paragraph("Resumo Estatístico", self.heading_style))
        
        # Processar resumo (remover emojis se houver)
        resumo_texto = dados.get('resumo', '')
        # Remover emojis comuns
        resumo_texto = resumo_texto.replace('📊', '').replace('•', '-')
        
        for linha in resumo_texto.split('\n'):
            if linha.strip():
                story.append(Paragraph(linha.strip(), self.normal_style))
        
        story.append(Spacer(1, 15))
    
    def _add_historico_section(self, story, dados):
        """Adiciona a seção de histórico de movimentações adaptada para relatórios gerais"""
        story.append(Paragraph("Histórico de Movimentações", self.heading_style))
        
        movimentacoes = dados.get('movimentacoes', [])
        
        if not movimentacoes:
            story.append(Paragraph("Nenhuma movimentação encontrada.", self.normal_style))
            return
        
        # Preparar dados da tabela - adaptado para estrutura da tela de relatórios
        table_data = []
        
        # Cabeçalho adaptado para tela de relatórios
        table_data.append([
            'OS', 'Tipo', 'Material', 'Qtd', 'Data/Hora', 'Usuário', 'Local'
        ])
        
        # Dados das movimentações
        for mov in movimentacoes:
            # Adaptar dados para o formato esperado
            os_value = mov.get('os', 'N/A')
            tipo_value = mov.get('tipo', 'N/A')
            material_value = mov.get('material', 'N/A')
            quantidade_value = str(mov.get('quantidade', mov.get('observacoes', 'N/A')))  # Usar observacoes se não tiver quantidade
            usuario_value = mov.get('usuario', mov.get('tecnico', 'N/A'))
            local_value = mov.get('local', 'N/A')
            
            # Usar Paragraph para permitir quebra de linha em textos longos
            material = Paragraph(material_value, self.small_style)
            usuario = Paragraph(usuario_value, self.small_style)
            local = Paragraph(local_value, self.small_style)
            tipo_paragraph = Paragraph(tipo_value, self.small_style)
            
            # Extrair quantidade das observações se disponível
            if quantidade_value.startswith('Qtd: '):
                quantidade_value = quantidade_value.replace('Qtd: ', '')
            
            table_data.append([
                os_value,
                tipo_paragraph,
                material,
                quantidade_value,
                mov['data'].strftime('%d/%m/%Y %H:%M'),
                usuario,
                local
            ])
        
        # Larguras das colunas otimizadas para relatórios gerais
        col_widths = [
            1.0*inch,   # OS
            1.2*inch,   # Tipo
            2.5*inch,   # Material
            0.8*inch,   # Quantidade
            1.2*inch,   # Data/Hora
            1.5*inch,   # Usuário
            1.8*inch    # Local
        ]
        
        # Criar tabela
        historico_table = Table(table_data, colWidths=col_widths, repeatRows=1)
        
        # Aplicar estilos à tabela
        table_style = [
            # Cabeçalho
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            
            # Conteúdo
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.25, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),  # Alinhamento superior para quebras de linha
            
            # Cores alternadas nas linhas
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
            
            # Permitir quebra de linha nas células
            ('WORDWRAP', (0, 0), (-1, -1), True),
            
            # Alinhamento específico para colunas
            ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # OS centralizada
            ('ALIGN', (1, 1), (1, -1), 'CENTER'),  # Tipo centralizada
            ('ALIGN', (2, 1), (2, -1), 'LEFT'),    # Material alinhado à esquerda
            ('ALIGN', (3, 1), (3, -1), 'CENTER'),  # Quantidade centralizada
            ('ALIGN', (4, 1), (4, -1), 'CENTER'),  # Data centralizada
            ('ALIGN', (5, 1), (5, -1), 'LEFT'),    # Usuário alinhado à esquerda
            ('ALIGN', (6, 1), (6, -1), 'LEFT'),    # Local alinhado à esquerda
        ]
        
        # Colorir coluna de tipo baseado no conteúdo
        for i, mov in enumerate(movimentacoes, 1):
            tipo = mov.get('tipo', '')
            if 'Requisição' in tipo or 'RETIRADA' in tipo:
                table_style.append(('BACKGROUND', (1, i), (1, i), colors.mistyrose))
            elif 'Entrada' in tipo:
                table_style.append(('BACKGROUND', (1, i), (1, i), colors.lightgreen))
            elif 'Retorno' in tipo or 'DEVOLUÇÃO' in tipo:
                table_style.append(('BACKGROUND', (1, i), (1, i), colors.lightyellow))
        
        historico_table.setStyle(TableStyle(table_style))
        story.append(historico_table)
    
    def _add_footer(self, story):
        """Adiciona o rodapé do relatório"""
        story.append(Spacer(1, 20))
        footer_text = f"Relatório gerado automaticamente em {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}"
        footer_style = ParagraphStyle(
            'Footer', 
            parent=self.styles['Normal'], 
            fontSize=8, 
            alignment=1, 
            textColor=colors.grey
        )
        story.append(Paragraph(footer_text, footer_style))