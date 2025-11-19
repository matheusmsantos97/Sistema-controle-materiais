import os
import sys
import logging
import subprocess
import gzip
import shutil
from datetime import datetime
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from database_config import engine
from banco_de_dados import (
    Usuario, Tecnico, Fornecedor, Material, Estoque,
    EntradaProduto, Requisicao, Devolucao,
    MovimentacaoEstoque, PDFArquivo
)

# Configurar logging
def configurar_log():
    """Configura o sistema de log para registrar as operações de backup"""
    app_dir = get_app_directory()
    log_dir = os.path.join(app_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, f"backup_{datetime.now().strftime('%Y-%m')}.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

def get_app_directory():
    """Obtém o diretório da aplicação de forma robusta"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def criar_pasta_backup():
    """Cria a pasta backup se não existir e retorna o caminho"""
    app_dir = get_app_directory()
    pasta_backup = os.path.join(app_dir, "backups")
    
    try:
        os.makedirs(pasta_backup, exist_ok=True)
        
        if not os.path.exists(pasta_backup):
            raise Exception(f"Não foi possível criar a pasta: {pasta_backup}")
        
        # Testar escrita
        test_file = os.path.join(pasta_backup, "test_write.tmp")
        with open(test_file, 'w') as f:
            f.write("test")
        os.remove(test_file)
        
        return pasta_backup
        
    except Exception:
        # Fallback para pasta Documentos
        pasta_documentos = os.path.expanduser("~/Documents")
        pasta_backup_alt = os.path.join(pasta_documentos, "backups_sistema")
        os.makedirs(pasta_backup_alt, exist_ok=True)
        return pasta_backup_alt

def limpar_backups_antigos(pasta_backup, dias_manter=30):
    """Remove backups mais antigos que X dias"""
    try:
        import time
        agora = time.time()
        dias_segundos = dias_manter * 86400
        
        for arquivo in os.listdir(pasta_backup):
            if arquivo.endswith('.sql'):
                caminho = os.path.join(pasta_backup, arquivo)
                if os.path.isfile(caminho):
                    idade = agora - os.path.getmtime(caminho)
                    if idade > dias_segundos:
                        os.remove(caminho)
                        logger.info(f"Backup antigo removido: {arquivo}")
    except Exception as e:
        logger.warning(f"Erro ao limpar backups antigos: {e}")

def tratar_string_sql(valor):
    """Trata strings para inserção no SQL"""
    if valor is None:
        return 'NULL'
    valor_str = str(valor).replace("'", "''")
    return f"'{valor_str}'"

def obter_max_ids(session):
    """Obtém o maior ID de cada tabela"""
    max_ids = {}
    tabelas_classes = {
        'usuarios': Usuario,
        'tecnicos': Tecnico,
        'fornecedores': Fornecedor,
        'materiais': Material,
        'estoques': Estoque,
        'entradas_produtos': EntradaProduto,
        'requisicoes': Requisicao,
        'devolucoes': Devolucao,
        'movimentacao_estoque': MovimentacaoEstoque,
        'pdf_arquivos': PDFArquivo
    }
    
    for nome_tabela, classe in tabelas_classes.items():
        try:
            max_id_result = session.query(classe.id).order_by(classe.id.desc()).first()
            max_ids[nome_tabela] = max_id_result[0] if max_id_result else 0
        except Exception:
            max_ids[nome_tabela] = 0
    
    return max_ids

def gerar_sql_completo_sem_gui(session):
    """Gera o SQL completo sem depender da interface gráfica"""
    try:
        sql_lines = []
        sql_lines.append(f"-- Backup gerado em {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        sql_lines.append("-- Este arquivo contém a estrutura completa e dados do sistema")
        sql_lines.append("")
        sql_lines.append("SET session_replication_role = 'replica';")
        sql_lines.append("")
        
        # Usuários
        sql_lines.append("-- Tabela: usuarios")
        sql_lines.append("DROP TABLE IF EXISTS usuarios CASCADE;")
        sql_lines.append("CREATE TABLE usuarios (")
        sql_lines.append("    id SERIAL PRIMARY KEY,")
        sql_lines.append("    nome VARCHAR NOT NULL,")
        sql_lines.append("    username VARCHAR UNIQUE NOT NULL,")
        sql_lines.append("    senha VARCHAR NOT NULL,")
        sql_lines.append("    is_supervisor BOOLEAN DEFAULT FALSE,")
        sql_lines.append("    is_admin BOOLEAN DEFAULT FALSE,")
        sql_lines.append("    is_tecnico BOOLEAN DEFAULT FALSE")
        sql_lines.append(");")
        usuarios = session.query(Usuario).all()
        for u in usuarios:
            sql_lines.append(f"INSERT INTO usuarios (id, nome, username, senha, is_supervisor, is_admin, is_tecnico) VALUES ({u.id}, {tratar_string_sql(u.nome)}, {tratar_string_sql(u.username)}, {tratar_string_sql(u.senha)}, {'TRUE' if u.is_supervisor else 'FALSE'}, {'TRUE' if u.is_admin else 'FALSE'}, {'TRUE' if u.is_tecnico else 'FALSE'});")
        sql_lines.append("")
        
        # Técnicos
        sql_lines.append("-- Tabela: tecnicos")
        sql_lines.append("DROP TABLE IF EXISTS tecnicos CASCADE;")
        sql_lines.append("CREATE TABLE tecnicos (id SERIAL PRIMARY KEY, nome VARCHAR NOT NULL, matricula VARCHAR UNIQUE NOT NULL, telefone VARCHAR NOT NULL);")
        tecnicos = session.query(Tecnico).all()
        for t in tecnicos:
            sql_lines.append(f"INSERT INTO tecnicos (id, nome, matricula, telefone) VALUES ({t.id}, {tratar_string_sql(t.nome)}, {tratar_string_sql(t.matricula)}, {tratar_string_sql(t.telefone)});")
        sql_lines.append("")
        
        # Fornecedores
        sql_lines.append("-- Tabela: fornecedores")
        sql_lines.append("DROP TABLE IF EXISTS fornecedores CASCADE;")
        sql_lines.append("CREATE TABLE fornecedores (id SERIAL PRIMARY KEY, nome VARCHAR NOT NULL, cnpj VARCHAR, email VARCHAR, telefone VARCHAR);")
        fornecedores = session.query(Fornecedor).all()
        for f in fornecedores:
            sql_lines.append(f"INSERT INTO fornecedores (id, nome, cnpj, email, telefone) VALUES ({f.id}, {tratar_string_sql(f.nome)}, {tratar_string_sql(f.cnpj)}, {tratar_string_sql(f.email)}, {tratar_string_sql(f.telefone)});")
        sql_lines.append("")
        
        # Materiais
        sql_lines.append("-- Tabela: materiais")
        sql_lines.append("DROP TABLE IF EXISTS materiais CASCADE;")
        sql_lines.append("CREATE TABLE materiais (id SERIAL PRIMARY KEY, nome VARCHAR NOT NULL, descricao VARCHAR, tipo VARCHAR NOT NULL, codigo VARCHAR UNIQUE NOT NULL, ativo BOOLEAN DEFAULT TRUE, unidade_medida VARCHAR NOT NULL);")
        materiais = session.query(Material).all()
        for m in materiais:
            sql_lines.append(f"INSERT INTO materiais (id, nome, descricao, tipo, codigo, ativo, unidade_medida) VALUES ({m.id}, {tratar_string_sql(m.nome)}, {tratar_string_sql(m.descricao)}, {tratar_string_sql(m.tipo)}, {tratar_string_sql(m.codigo)}, {'TRUE' if m.ativo else 'FALSE'}, {tratar_string_sql(m.unidade_medida)});")
        sql_lines.append("")
        
        # Estoques
        sql_lines.append("-- Tabela: estoques")
        sql_lines.append("DROP TABLE IF EXISTS estoques CASCADE;")
        sql_lines.append("CREATE TABLE estoques (id SERIAL PRIMARY KEY, material_id INTEGER REFERENCES materiais(id), quantidade NUMERIC NOT NULL, valor_minimo NUMERIC NOT NULL, status VARCHAR NOT NULL, unidade_medida VARCHAR NOT NULL, observacao VARCHAR, monitorar BOOLEAN DEFAULT FALSE);")
        estoques = session.query(Estoque).all()
        for e in estoques:
            sql_lines.append(f"INSERT INTO estoques (id, material_id, quantidade, valor_minimo, status, unidade_medida, observacao, monitorar) VALUES ({e.id}, {e.material_id}, {e.quantidade}, {e.valor_minimo}, {tratar_string_sql(e.status)}, {tratar_string_sql(e.unidade_medida)}, {tratar_string_sql(e.observacao)}, {'TRUE' if e.monitorar else 'FALSE'});")
        sql_lines.append("")
        
        # Entradas de produtos
        sql_lines.append("-- Tabela: entradas_produtos")
        sql_lines.append("DROP TABLE IF EXISTS entradas_produtos CASCADE;")
        sql_lines.append("CREATE TABLE entradas_produtos (id SERIAL PRIMARY KEY, tipo_documento VARCHAR NOT NULL, numero_documento VARCHAR NOT NULL, produto_id INTEGER REFERENCES materiais(id), quantidade NUMERIC NOT NULL, unidade_medida VARCHAR NOT NULL, data_entrada TIMESTAMP NOT NULL, ordem_servico VARCHAR, observacao VARCHAR, numero_nf VARCHAR, patrimonio VARCHAR);")
        entradas = session.query(EntradaProduto).all()
        for ent in entradas:
            data_str = f"'{ent.data_entrada.strftime('%Y-%m-%d %H:%M:%S')}'" if ent.data_entrada else 'NULL'
            sql_lines.append(f"INSERT INTO entradas_produtos (id, tipo_documento, numero_documento, produto_id, quantidade, unidade_medida, data_entrada, ordem_servico, observacao, numero_nf, patrimonio) VALUES ({ent.id}, {tratar_string_sql(ent.tipo_documento)}, {tratar_string_sql(ent.numero_documento)}, {ent.produto_id}, {ent.quantidade}, {tratar_string_sql(ent.unidade_medida)}, {data_str}, {tratar_string_sql(ent.ordem_servico)}, {tratar_string_sql(ent.observacao)}, {tratar_string_sql(ent.numero_nf)}, {tratar_string_sql(getattr(ent, 'patrimonio', None))});")
        sql_lines.append("")
        
        # Requisições
        sql_lines.append("-- Tabela: requisicoes")
        sql_lines.append("DROP TABLE IF EXISTS requisicoes CASCADE;")
        sql_lines.append("CREATE TABLE requisicoes (id SERIAL PRIMARY KEY, ordem_servico VARCHAR NOT NULL, produto_id INTEGER REFERENCES materiais(id), produto_nome VARCHAR NOT NULL, matricula_tecnico VARCHAR REFERENCES tecnicos(matricula), nome_tecnico VARCHAR, quantidade NUMERIC NOT NULL, data_requisicao TIMESTAMP NOT NULL, nome_usuario VARCHAR REFERENCES usuarios(username), local_retirada VARCHAR, status VARCHAR DEFAULT 'Aberta', numero_nf VARCHAR, numero_sm VARCHAR, unidade_medida VARCHAR NOT NULL, usuario_fechou VARCHAR, data_fechamento TIMESTAMP, observacao VARCHAR, patrimonio VARCHAR);")
        requisicoes = session.query(Requisicao).all()
        for req in requisicoes:
            data_req = f"'{req.data_requisicao.strftime('%Y-%m-%d %H:%M:%S')}'" if req.data_requisicao else 'NULL'
            data_fech = f"'{req.data_fechamento.strftime('%Y-%m-%d %H:%M:%S')}'" if req.data_fechamento else 'NULL'
            sql_lines.append(f"INSERT INTO requisicoes (id, ordem_servico, produto_id, produto_nome, matricula_tecnico, nome_tecnico, quantidade, data_requisicao, nome_usuario, local_retirada, status, numero_nf, numero_sm, unidade_medida, usuario_fechou, data_fechamento, observacao, patrimonio) VALUES ({req.id}, {tratar_string_sql(req.ordem_servico)}, {req.produto_id}, {tratar_string_sql(req.produto_nome)}, {tratar_string_sql(req.matricula_tecnico)}, {tratar_string_sql(req.nome_tecnico)}, {req.quantidade}, {data_req}, {tratar_string_sql(req.nome_usuario)}, {tratar_string_sql(req.local_retirada)}, {tratar_string_sql(req.status)}, {tratar_string_sql(req.numero_nf)}, {tratar_string_sql(req.numero_sm)}, {tratar_string_sql(req.unidade_medida)}, {tratar_string_sql(req.usuario_fechou)}, {data_fech}, {tratar_string_sql(req.observacao)}, {tratar_string_sql(req.patrimonio)});")
        sql_lines.append("")
        
        # Devoluções
        sql_lines.append("-- Tabela: devolucoes")
        sql_lines.append("DROP TABLE IF EXISTS devolucoes CASCADE;")
        sql_lines.append("CREATE TABLE devolucoes (id SERIAL PRIMARY KEY, ordem_servico VARCHAR NOT NULL, produto_id INTEGER REFERENCES materiais(id), produto_nome VARCHAR NOT NULL, quantidade NUMERIC NOT NULL, data_devolucao TIMESTAMP NOT NULL, motivo_retorno VARCHAR, numero_nf VARCHAR, numero_sm VARCHAR, usuario_fechou VARCHAR, patrimonio VARCHAR);")
        devolucoes = session.query(Devolucao).all()
        for dev in devolucoes:
            data_dev = f"'{dev.data_devolucao.strftime('%Y-%m-%d %H:%M:%S')}'" if dev.data_devolucao else 'NULL'
            sql_lines.append(f"INSERT INTO devolucoes (id, ordem_servico, produto_id, produto_nome, quantidade, data_devolucao, motivo_retorno, numero_nf, numero_sm, usuario_fechou, patrimonio) VALUES ({dev.id}, {tratar_string_sql(dev.ordem_servico)}, {dev.produto_id}, {tratar_string_sql(dev.produto_nome)}, {dev.quantidade}, {data_dev}, {tratar_string_sql(dev.motivo_retorno)}, {tratar_string_sql(dev.numero_nf)}, {tratar_string_sql(dev.numero_sm)}, {tratar_string_sql(dev.usuario_fechou)}, {tratar_string_sql(dev.patrimonio)});")
        sql_lines.append("")
        
        # Movimentação de estoque
        sql_lines.append("-- Tabela: movimentacao_estoque")
        sql_lines.append("DROP TABLE IF EXISTS movimentacao_estoque CASCADE;")
        sql_lines.append("CREATE TABLE movimentacao_estoque (id SERIAL PRIMARY KEY, material_id INTEGER REFERENCES materiais(id), tipo_movimento VARCHAR(50) NOT NULL, quantidade NUMERIC NOT NULL, justificativa VARCHAR(255) NOT NULL, data_movimentacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP);")
        movimentacoes = session.query(MovimentacaoEstoque).all()
        for mov in movimentacoes:
            data_mov = f"'{mov.data_movimentacao.strftime('%Y-%m-%d %H:%M:%S')}'" if mov.data_movimentacao else 'NULL'
            sql_lines.append(f"INSERT INTO movimentacao_estoque (id, material_id, tipo_movimento, quantidade, justificativa, data_movimentacao) VALUES ({mov.id}, {mov.material_id}, {tratar_string_sql(mov.tipo_movimento)}, {mov.quantidade}, {tratar_string_sql(mov.justificativa)}, {data_mov});")
        sql_lines.append("")
        
        # PDFs (sem conteúdo binário)
        sql_lines.append("-- Tabela: pdf_arquivos")
        sql_lines.append("DROP TABLE IF EXISTS pdf_arquivos CASCADE;")
        sql_lines.append("CREATE TABLE pdf_arquivos (id SERIAL PRIMARY KEY, nome_arquivo VARCHAR NOT NULL, conteudo BYTEA NOT NULL, data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP, ordem_servico VARCHAR NOT NULL);")
        pdfs = session.query(PDFArquivo).all()
        for pdf in pdfs:
            data_pdf = f"'{pdf.data_criacao.strftime('%Y-%m-%d %H:%M:%S')}'" if pdf.data_criacao else 'NULL'
            sql_lines.append(f"-- INSERT INTO pdf_arquivos (id, nome_arquivo, conteudo, data_criacao, ordem_servico) VALUES ({pdf.id}, {tratar_string_sql(pdf.nome_arquivo)}, '\\x', {data_pdf}, {tratar_string_sql(pdf.ordem_servico)});")
        sql_lines.append("")
        
        # Configurar sequências
        max_ids = obter_max_ids(session)
        for tabela, seq_name in [
            ('usuarios', 'usuarios_id_seq'),
            ('tecnicos', 'tecnicos_id_seq'),
            ('fornecedores', 'fornecedores_id_seq'),
            ('materiais', 'materiais_id_seq'),
            ('estoques', 'estoques_id_seq'),
            ('entradas_produtos', 'entradas_produtos_id_seq'),
            ('requisicoes', 'requisicoes_id_seq'),
            ('devolucoes', 'devolucoes_id_seq'),
            ('movimentacao_estoque', 'movimentacao_estoque_id_seq'),
            ('pdf_arquivos', 'pdf_arquivos_id_seq')
        ]:
            max_id = max_ids.get(tabela, 0)
            if max_id > 0:
                sql_lines.append(f"SELECT setval('{seq_name}', {max_id}, true);")
            else:
                sql_lines.append(f"SELECT setval('{seq_name}', 1, false);")
        
        sql_lines.append("")
        sql_lines.append("SET session_replication_role = 'origin';")
        sql_lines.append("-- Backup concluído com sucesso!")
        
        return '\n'.join(sql_lines)
        
    except Exception as e:
        raise

def compactar_backup(arquivo_sql):
    """Compacta o arquivo SQL usando gzip para reduzir tamanho"""
    try:
        arquivo_gz = arquivo_sql + '.gz'
        
        logger.info("Compactando backup...")
        with open(arquivo_sql, 'rb') as f_in:
            with gzip.open(arquivo_gz, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        tamanho_original = os.path.getsize(arquivo_sql)
        tamanho_compactado = os.path.getsize(arquivo_gz)
        reducao = ((tamanho_original - tamanho_compactado) / tamanho_original) * 100
        
        logger.info(f"✓ Backup compactado com sucesso!")
        logger.info(f"  Original: {tamanho_original:,} bytes ({tamanho_original / 1024 / 1024:.2f} MB)")
        logger.info(f"  Compactado: {tamanho_compactado:,} bytes ({tamanho_compactado / 1024 / 1024:.2f} MB)")
        logger.info(f"  Redução: {reducao:.1f}%")
        
        return arquivo_gz
    except Exception as e:
        logger.error(f"Erro ao compactar backup: {e}")
        return arquivo_sql

def enviar_para_google_drive(arquivo):
    """Envia o backup para o Google Drive usando rclone"""
    try:
        logger.info("Enviando backup para Google Drive...")
        
        # Comando rclone para copiar arquivo
        comando = [
            r'C:\rclone\rclone.exe',
            'copy',
            arquivo,
            'gdrive:/backups/',
            '-v',
            '--progress'
        ]
        
        # Executa o comando
        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        if resultado.returncode == 0:
            logger.info("✓ Backup enviado com sucesso para Google Drive!")
            logger.info(f"  Localização: gdrive:/backups/{os.path.basename(arquivo)}")
            return True
        else:
            logger.error(f"✗ Erro ao enviar backup para Google Drive")
            if resultado.stderr:
                logger.error(f"  Detalhes: {resultado.stderr}")
            return False
            
    except FileNotFoundError:
        logger.error("✗ rclone.exe não encontrado em C:\\rclone\\")
        logger.error("  Certifique-se de que o rclone está instalado corretamente")
        return False
    except Exception as e:
        logger.error(f"✗ Erro ao enviar para Google Drive: {e}")
        return False

def executar_backup():
    """Executa o backup automático com upload para Google Drive"""
    logger.info("="*60)
    logger.info("INICIANDO BACKUP AUTOMÁTICO")
    logger.info("="*60)
    
    try:
        # Criar pasta de backup
        pasta_backup = criar_pasta_backup()
        logger.info(f"Pasta de backup: {pasta_backup}")
        
        # Nome do arquivo
        nome_arquivo = f"backup_auto_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.sql"
        caminho_arquivo = os.path.join(pasta_backup, nome_arquivo)
        
        # Conectar ao banco
        Session = sessionmaker(bind=engine)
        session = Session()
        
        try:
            session.execute(text("SELECT 1"))
            logger.info("✓ Conexão com banco estabelecida")
        except Exception as e:
            logger.error(f"✗ Erro de conexão com banco: {e}")
            session.close()
            return False
        
        # Gerar SQL
        logger.info("Gerando conteúdo SQL...")
        sql_content = gerar_sql_completo_sem_gui(session)
        session.close()
        
        # Salvar arquivo
        logger.info(f"Salvando backup: {nome_arquivo}")
        with open(caminho_arquivo, 'w', encoding='utf-8') as f:
            f.write(sql_content)
        
        # Verificar se salvou
        if not os.path.exists(caminho_arquivo):
            logger.error("✗ Arquivo não foi salvo")
            return False
        
        tamanho = os.path.getsize(caminho_arquivo)
        logger.info(f"✓ Backup local criado com sucesso!")
        logger.info(f"  Tamanho: {tamanho:,} bytes ({tamanho / 1024 / 1024:.2f} MB)")
        
        # Compactar backup
        arquivo_compactado = compactar_backup(caminho_arquivo)
        
        # Enviar para Google Drive
        sucesso_upload = enviar_para_google_drive(arquivo_compactado)
        
        if sucesso_upload:
            # Remove o arquivo compactado local após upload bem-sucedido
            try:
                if arquivo_compactado.endswith('.gz'):
                    os.remove(arquivo_compactado)
                    logger.info("✓ Arquivo compactado local removido")
            except Exception as e:
                logger.warning(f"Não foi possível remover arquivo compactado: {e}")
        else:
            logger.warning("Backup salvo localmente, mas não foi enviado ao Google Drive")
        
        # Limpar backups antigos
        limpar_backups_antigos(pasta_backup)
        
        logger.info("="*60)
        logger.info("BACKUP CONCLUÍDO!")
        logger.info("="*60)
        return True
            
    except Exception as e:
        logger.error(f"✗ ERRO durante o backup: {str(e)}", exc_info=True)
        return False

if __name__ == "__main__":
    logger = configurar_log()
    
    try:
        sucesso = executar_backup()
        sys.exit(0 if sucesso else 1)
    except Exception as e:
        logger.critical(f"Erro fatal: {e}", exc_info=True)
        sys.exit(1)