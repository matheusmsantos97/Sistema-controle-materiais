from datetime import datetime
from PyQt5.QtWidgets import QFileDialog, QMessageBox
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


class PDFGenerator:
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
    
    def gerar_pdf_patrimonio(self, dados_relatorio, parent_widget):
        """Gera o relatório PDF de patrimônio com layout otimizado"""
        try:
            # Definir nome do arquivo
            termo_pesquisa = dados_relatorio.get('termo_pesquisa', '')
            if termo_pesquisa:
                filename = f"relatorio_patrimonio_{termo_pesquisa}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            else:
                filename = f"relatorio_todos_patrimonios_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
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
            
            # Adicionar resumo (sem informações gerais redundantes)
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
        story.append(Paragraph("RELATÓRIO DE MOVIMENTAÇÕES - PATRIMÔNIO/DIS", self.title_style))
        story.append(Spacer(1, 20))
    
    def _add_resumo_section(self, story, dados):
        """Adiciona a seção de resumo estatístico com informações essenciais"""
        # Adicionar informações básicas do filtro no início do resumo
        termo_pesquisa = dados.get('termo_pesquisa', '')
        if termo_pesquisa:
            story.append(Paragraph(f"Filtro aplicado: {termo_pesquisa}", self.normal_style))
        else:
            story.append(Paragraph("Relatório: Todas as movimentações", self.normal_style))
        
        story.append(Paragraph(f"Data do relatório: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", self.normal_style))
        story.append(Spacer(1, 10))
        
        story.append(Paragraph("Resumo Estatístico", self.heading_style))
        
        resumo_texto = dados.get('resumo', '').replace('📊 ', '')
        for linha in resumo_texto.split('\n'):
            if linha.strip():
                story.append(Paragraph(linha.strip(), self.normal_style))
        
        story.append(Spacer(1, 15))
    
    def _add_historico_section(self, story, dados):
        """Adiciona a seção de histórico de movimentações"""
        story.append(Paragraph("Histórico de Movimentações", self.heading_style))
        
        movimentacoes = dados.get('movimentacoes', [])
        
        if not movimentacoes:
            story.append(Paragraph("Nenhuma movimentação encontrada.", self.normal_style))
            return
        
        # Preparar dados da tabela
        table_data = []
        
        # Cabeçalho com nomes mais curtos
        table_data.append([
            'Patrimônio', 'Data/Hora', 'Tipo', 'OS', 'Material', 
            'Técnico', 'Local', 'Usuário', 'Status', 'Observações'
        ])
        
        # Dados das movimentações
        for mov in movimentacoes:
            # Usar Paragraph para permitir quebra de linha em textos longos
            material = Paragraph(mov['material'] or "N/A", self.small_style)
            tecnico = Paragraph(mov['tecnico'] or "N/A", self.small_style)
            local = Paragraph(mov['local'] or "N/A", self.small_style)
            usuario = Paragraph(mov['usuario'] or "N/A", self.small_style)
            observacoes = Paragraph(mov['observacoes'] or "N/A", self.small_style)
            
            # Para a coluna Tipo, usar texto simples mas garantir que caiba
            tipo_paragraph = Paragraph(mov['tipo'], self.small_style)
            
            table_data.append([
                mov['patrimonio'],
                mov['data'].strftime('%d/%m %H:%M'),  # Data mais compacta
                tipo_paragraph,
                mov['os'],
                material,
                tecnico,
                local,
                usuario,
                mov['status_os'],
                observacoes
            ])
        
        # Larguras das colunas otimizadas para paisagem - ajustadas para acomodar "DEVOLUÇÃO"
        col_widths = [
            0.7*inch,   # Patrimônio
            0.8*inch,   # Data/Hora
            0.9*inch,   # Tipo (aumentado para acomodar "DEVOLUÇÃO")
            0.7*inch,   # OS
            1.8*inch,   # Material (reduzido um pouco)
            1.2*inch,   # Técnico
            1.2*inch,   # Local
            1.0*inch,   # Usuário
            0.6*inch,   # Status
            1.6*inch    # Observações (reduzido um pouco)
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
            
            # Alinhamento específico para colunas de texto
            ('ALIGN', (2, 1), (2, -1), 'CENTER'),  # Coluna Tipo centralizada
            ('ALIGN', (4, 1), (4, -1), 'LEFT'),    # Material alinhado à esquerda
            ('ALIGN', (5, 1), (5, -1), 'LEFT'),    # Técnico alinhado à esquerda
            ('ALIGN', (6, 1), (6, -1), 'LEFT'),    # Local alinhado à esquerda
            ('ALIGN', (9, 1), (9, -1), 'LEFT'),    # Observações alinhado à esquerda
        ]
        
        # Colorir coluna de tipo baseado no conteúdo
        for i, mov in enumerate(movimentacoes, 1):
            if mov['tipo'] == 'RETIRADA':
                table_style.append(('BACKGROUND', (2, i), (2, i), colors.mistyrose))
            elif mov['tipo'] == 'DEVOLUÇÃO':
                table_style.append(('BACKGROUND', (2, i), (2, i), colors.lightgreen))
            elif mov['tipo'] == 'ENTRADA':  # NOVA COR PARA ENTRADAS
                table_style.append(('BACKGROUND', (2, i), (2, i), colors.lightblue))
        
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