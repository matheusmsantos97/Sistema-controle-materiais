import os
import logging
import tempfile
import sys
import ctypes
from datetime import datetime
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QDesktopServices
from fpdf import FPDF


def is_running_as_admin():
    """Verifica se o aplicativo está sendo executado como administrador"""
    try:
        if sys.platform.startswith('win'):
            return ctypes.windll.shell32.IsUserAnAdmin()
        return False
    except:
        return False


def get_accessible_temp_directory():
    """
    Obtém um diretório temporário que seja acessível mesmo quando executado como admin
    """
    try:
        possible_dirs = []
        
        if 'USERPROFILE' in os.environ:
            docs_dir = os.path.join(os.environ['USERPROFILE'], 'Documents', 'MaterialControl_PDFs')
            possible_dirs.append(docs_dir)
            
        if 'LOCALAPPDATA' in os.environ:
            appdata_dir = os.path.join(os.environ['LOCALAPPDATA'], 'MaterialControl', 'PDFs')
            possible_dirs.append(appdata_dir)
            
        if 'TEMP' in os.environ:
            user_temp = os.path.join(os.environ['TEMP'], 'MaterialControl_PDFs')
            possible_dirs.append(user_temp)
            
        try:
            app_dir = os.path.dirname(os.path.abspath(__file__))
            app_temp = os.path.join(app_dir, 'temp_pdfs')
            possible_dirs.append(app_temp)
        except:
            pass
            
        system_temp = os.path.join(tempfile.gettempdir(), 'MaterialControl_PDFs')
        possible_dirs.append(system_temp)
        
        for temp_dir in possible_dirs:
            try:
                os.makedirs(temp_dir, exist_ok=True)
                test_file = os.path.join(temp_dir, 'test_write.tmp')
                with open(test_file, 'w') as f:
                    f.write('test')
                os.remove(test_file)
                logging.info(f"Diretório temporário selecionado: {temp_dir}")
                return temp_dir
            except Exception as e:
                logging.debug(f"Não foi possível usar {temp_dir}: {e}")
                continue
        
        logging.warning("Usando diretório temporário padrão do sistema")
        return tempfile.gettempdir()
        
    except Exception as e:
        logging.error(f"Erro ao obter diretório temporário: {e}")
        return tempfile.gettempdir()


class PDF_TESTE(FPDF):
    def __init__(self):
        super().__init__()
        self.set_font('Helvetica')

    def sanitize_text(self, text):
        if not isinstance(text, str):
            text = str(text)

        replacements = {
            '–': '-',
            '—': '-',
            '"': '"',
            '"': '"',
            ''': "'",
            ''': "'",
            '…': '...'
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        return text

    def safe_cell(self, w, h, txt, border=0, ln=0, align='', fill=False):
        safe_txt = self.sanitize_text(txt)
        self.cell(w, h, safe_txt, border, ln, align, fill)

    def safe_multi_cell(self, w, h, txt, border=0, align='', fill=False):
        safe_txt = self.sanitize_text(txt)
        self.multi_cell(w, h, safe_txt, border, align, fill)

    def header(self):
        self.set_font('Helvetica', 'B', 12)
        self.safe_cell(0, 10, 'Poder Judiciario do Estado do Rio de Janeiro', 0, 1, 'C')
        self.safe_cell(0, 10, 'Departamento de Seguranca Eletronica e de Telecomunicacoes', 0, 1, 'C')
        self.safe_cell(0, 10, 'Setor de Controle de Materiais', 0, 1, 'C')
        self.ln(10)
        self.set_font('Helvetica', 'B', 12)
        self.safe_cell(0, 10, 'REQUISICAO DE MATERIAIS', 0, 1, 'C')

    def footer(self):
        self.set_y(-60)
        self.set_font('Helvetica', 'B', 10)
        self.safe_cell(0, 10, 'Assinaturas:', 0, 1, 'L')
        self.safe_cell(0, 10, 'Tecnico Responsavel: ______________________________________', 0, 1, 'L')
        self.safe_cell(0, 10, 'Supervisor Tecnico:  _______________________________________', 0, 1, 'L')
        self.safe_cell(0, 10, 'Servico de Controle de Materiais: ____________________________', 0, 1, 'L')
        self.ln(3)
        self.safe_cell(0, 8, 'Data: ____/____/________', 0, 1, 'R')

    def chapter_body(self, requisicoes, ordem_servico, nome_tecnico, local_retirada, nome_usuario):
        self.set_font('Helvetica', '', 10)

        # Informações básicas
        self.set_font('Helvetica', 'B', 10)
        self.safe_cell(0, 10, f'Ordem de Servico: {ordem_servico}', 1, 1, 'L')
        self.safe_cell(0, 10, f'Tecnico Responsavel: {nome_tecnico}', 1, 1, 'L')
        self.safe_cell(0, 10, f'Local de Utilizacao: {local_retirada}', 1, 1, 'L')
        self.safe_cell(0, 10, f'Usuario: {nome_usuario}', 1, 1, 'L')
        self.safe_cell(0, 10, f'Data de Atualizacao: {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}', 1, 1, 'L')
        self.ln(10)

        # Configurar colunas
        col_id = 15
        col_material = 70
        col_qtd = 20
        col_unid = 15
        col_patrimonio = 25
        col_utilizado = 22
        col_devolvido = 23

        # Cabeçalhos
        self.set_font('Helvetica', 'B', 8)
        self.safe_cell(col_id, 10, "ID", 1, 0, 'C')
        self.safe_cell(col_material, 10, "Material", 1, 0, 'C')
        self.safe_cell(col_qtd, 10, "Qtd", 1, 0, 'C')
        self.safe_cell(col_unid, 10, "Un.Med", 1, 0, 'C')
        self.safe_cell(col_patrimonio, 10, "Patrimonio", 1, 0, 'C')
        self.safe_cell(col_utilizado, 10, "Utilizado", 1, 0, 'C')
        self.safe_cell(col_devolvido, 10, "Devolvido", 1, 1, 'C')

        # Adicionar produtos
        self.set_font('Helvetica', '', 8)
        for produto_id, produto_nome, quantidade, data, unidade_medida, patrimonio in requisicoes:
            produto_nome = self.sanitize_text(produto_nome)
            texto_width = self.get_string_width(produto_nome)
            linhas_necessarias = max(1, int(texto_width / (col_material - 4)) + 1)
            altura_linha = 5
            altura_total = max(altura_linha, linhas_necessarias * altura_linha)

            x_inicial = self.get_x()
            y_inicial = self.get_y()

            if y_inicial + altura_total > self.page_break_trigger:
                self.add_page()
                y_inicial = self.get_y()

            # Desenhar células - PATRIMÔNIO VAZIO (sem N/A)
            self.safe_cell(col_id, altura_total, str(produto_id), 1, 0, 'C')
            self.cell(col_material, altura_total, '', 1, 0)
            self.safe_cell(col_qtd, altura_total, str(quantidade), 1, 0, 'C')
            self.safe_cell(col_unid, altura_total, unidade_medida, 1, 0, 'C')
            self.safe_cell(col_patrimonio, altura_total, str(patrimonio) if patrimonio else '', 1, 0, 'C')  # SEM N/A
            self.safe_cell(col_utilizado, altura_total, '', 1, 0, 'C')
            self.safe_cell(col_devolvido, altura_total, '', 1, 1, 'C')

            self.set_xy(x_inicial + col_id, y_inicial)
            self.safe_multi_cell(col_material, altura_linha, produto_nome, 0, 'L')
            self.set_y(y_inicial + altura_total)


def sanitize_filename(ordem_servico):
    return str(ordem_servico).replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')


def open_pdf_safely(file_path):
    try:
        if not os.path.exists(file_path):
            logging.error(f"Arquivo não encontrado: {file_path}")
            return False
            
        logging.info(f"Tentando abrir PDF: {file_path}")
        
        if sys.platform.startswith('win'):
            methods = [
                lambda: os.startfile(file_path),
                lambda: ctypes.windll.shell32.ShellExecuteW(None, "open", file_path, None, None, 1),
                lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
            ]
            
            for i, method in enumerate(methods):
                try:
                    method()
                    logging.info(f"PDF aberto com sucesso usando método {i+1}")
                    return True
                except Exception as e:
                    logging.debug(f"Método {i+1} falhou: {e}")
                    continue
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
            return True
            
        return False
        
    except Exception as e:
        logging.error(f"Erro ao abrir PDF: {e}")
        return False


def gerar_pdf_teste_vazio():
    """
    Gera um PDF de teste VAZIO com linhas em branco
    """
    
    ordem_servico = ""
    nome_tecnico = ""
    local_retirada = ""
    nome_usuario = ""
    
    # 5 linhas vazias para demonstração
    requisicoes_teste = [
        ("", "", "", datetime.now(), "", ""),

    ]
    
    try:
        print("=" * 60)
        print("GERADOR DE PDF DE TESTE VAZIO")
        print("=" * 60)
        print("\nGerando PDF em branco para demonstração...")
        print(f"Número de linhas vazias: {len(requisicoes_teste)}")
        
        pdf = PDF_TESTE()
        pdf.add_page()

        requisicoes_tratadas = [
            [
                req[0],
                req[1],
                req[2],
                req[3],
                req[4],
                str(req[5]) if req[5] else ''
            ]
            for req in requisicoes_teste
        ]

        pdf.chapter_body(requisicoes_tratadas, ordem_servico, nome_tecnico, local_retirada, nome_usuario)

        temp_dir = get_accessible_temp_directory()
        safe_os = sanitize_filename("TESTE_VAZIO")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_filename = f"OS_{safe_os}_{timestamp}.pdf"
        temp_path = os.path.join(temp_dir, temp_filename)

        pdf.output(temp_path)
        
        if not os.path.exists(temp_path):
            raise FileNotFoundError(f"PDF não foi criado: {temp_path}")
        
        file_size = os.path.getsize(temp_path)
        logging.info(f"PDF criado com sucesso: {temp_path} ({file_size} bytes)")
        
        print("\n✓ PDF de teste vazio gerado com sucesso!")
        print(f"\nArquivo: {temp_path}")
        
        if not open_pdf_safely(temp_path):
            print("\nPDF criado mas não pôde ser aberto automaticamente.")
            print(f"Procure pelo arquivo em: {temp_path}")
            
        return True

    except Exception as e:
        print(f"\n✗ Erro ao gerar PDF de teste: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    gerar_pdf_teste_vazio()