import os
import sys
from datetime import datetime
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from database_config import engine
from banco_de_dados import (
    Usuario, Tecnico, Fornecedor, Material, Estoque,
    EntradaProduto, Requisicao, Devolucao,
    MovimentacaoEstoque, PDFArquivo
)
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QPushButton, QTextEdit, QMessageBox, QFileDialog
)


class BackupSimplesDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Backup Simples do Sistema")
        self.resize(800, 600)

        self.layout = QVBoxLayout(self)

        self.btn_gerar = QPushButton("Gerar Backup SQL")
        self.btn_gerar.clicked.connect(self.gerar_backup_sql)
        self.layout.addWidget(self.btn_gerar)

        self.sql_text = QTextEdit()
        self.sql_text.setReadOnly(True)
        self.layout.addWidget(self.sql_text)

        self.btn_salvar = QPushButton("Salvar como .sql")
        self.btn_salvar.clicked.connect(self.salvar_sql)
        self.layout.addWidget(self.btn_salvar)

    def get_app_directory(self):
        """Obtém o diretório da aplicação de forma robusta"""
        if getattr(sys, 'frozen', False):
            # Executável compilado com PyInstaller
            return os.path.dirname(sys.executable)
        else:
            # Script Python sendo executado
            return os.path.dirname(os.path.abspath(__file__))

    def criar_pasta_backup(self):
        """Cria a pasta backup se não existir e retorna o caminho"""
        app_dir = self.get_app_directory()
        pasta_backup = os.path.join(app_dir, "backups")

        try:
            os.makedirs(pasta_backup, exist_ok=True)

            # Verificar se a pasta foi criada e tem permissões
            if not os.path.exists(pasta_backup):
                raise Exception(f"Não foi possível criar a pasta: {pasta_backup}")

            # Testar se consegue escrever na pasta
            test_file = os.path.join(pasta_backup, "test_write.tmp")
            try:
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
            except Exception as e:
                raise Exception(f"Sem permissão de escrita na pasta backup: {e}")

            return pasta_backup

        except Exception:
            # Se falhar, tentar usar pasta Documentos do usuário
            try:
                pasta_documentos = os.path.expanduser("~/Documents")
                pasta_backup_alt = os.path.join(pasta_documentos, "backups")
                os.makedirs(pasta_backup_alt, exist_ok=True)
                return pasta_backup_alt
            except Exception as inner_e:
                raise Exception(f"Erro ao criar pasta backup: {inner_e}")

    def gerar_backup_sql(self):
        confirmacao = QMessageBox.question(self, "Confirmar", "Tem certeza de que deseja gerar o backup SQL?",
                                           QMessageBox.Yes | QMessageBox.No)
        if confirmacao != QMessageBox.Yes:
            return

        try:
            # Criar/verificar pasta backup
            pasta_backup = self.criar_pasta_backup()

            nome_arquivo = f"backup_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.sql"
            caminho_arquivo = os.path.join(pasta_backup, nome_arquivo)

            # Testar conexão com banco
            Session = sessionmaker(bind=engine)
            session = Session()

            # Teste simples de conexão
            try:
                session.execute(text("SELECT 1"))
            except Exception as e:
                session.close()
                raise Exception(f"Erro de conexão com banco: {e}")

            # Gerar conteúdo SQL (silencioso)
            sql_content = self.gerar_sql_completo(session)
            session.close()

            if not sql_content or len(sql_content) < 100:
                raise Exception("Conteúdo SQL muito pequeno ou vazio")

            # Salvar arquivo
            with open(caminho_arquivo, 'w', encoding='utf-8') as f:
                f.write(sql_content)

            # Verificar se salvou
            if os.path.exists(caminho_arquivo):
                tamanho = os.path.getsize(caminho_arquivo)
                # Mostrar apenas o nome da pasta e arquivo, não o caminho completo
                nome_pasta = os.path.basename(pasta_backup)
                QMessageBox.information(self, "Backup Concluído",
                                        f"Backup realizado com sucesso!\n\n"
                                        f"Salvo na pasta: {nome_pasta}\n"
                                        f"Arquivo: {nome_arquivo}\n"
                                        f"Tamanho: {tamanho:,} bytes")
            else:
                raise Exception("Arquivo não foi salvo")

        except Exception as e:
            QMessageBox.critical(self, "Erro no Backup",
                                 f"Erro ao gerar backup:\n\n{str(e)}")

    def gerar_sql_completo(self, session):
        """Gera o SQL completo com CREATE TABLE corretos para PostgreSQL e IDs preservados"""
        try:
            sql_lines = []
            sql_lines.append(f"-- Backup gerado em {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            sql_lines.append("-- Este arquivo contém a estrutura completa e dados do sistema")
            sql_lines.append("")

            # Desabilitar verificações de foreign key temporariamente
            sql_lines.append("-- Desabilitar verificações de foreign key")
            sql_lines.append("SET session_replication_role = 'replica';")
            sql_lines.append("")

            # Criar todas as tabelas
            tabelas = [
                ("usuarios", self.criar_tabela_usuarios),
                ("tecnicos", self.criar_tabela_tecnicos),
                ("fornecedores", self.criar_tabela_fornecedores),
                ("materiais", self.criar_tabela_materiais),
                ("estoques", self.criar_tabela_estoques),
                ("entradas_produtos", self.criar_tabela_entradas_produtos),
                ("requisicoes", self.criar_tabela_requisicoes),
                ("devolucoes", self.criar_tabela_devolucoes),
                ("movimentacao_estoque", self.criar_tabela_movimentacao_estoque),
                ("pdf_arquivos", self.criar_tabela_pdf_arquivos)
            ]

            for nome, metodo in tabelas:
                try:
                    sql_lines.extend(metodo(session))
                except Exception as e:
                    sql_lines.append(f"-- ERRO na tabela {nome}: {e}")

            # Reabilitar verificações de foreign key
            sql_lines.append("-- Reabilitar verificações de foreign key")
            sql_lines.append("SET session_replication_role = 'origin';")
            sql_lines.append("")

            # Configurar sequências
            max_ids = self.obter_max_ids(session)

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
            sql_lines.append("-- Backup concluído com sucesso!")

            return '\n'.join(sql_lines)

        except Exception as e:
            raise

    def obter_max_ids(self, session):
        """Obtém o maior ID de cada tabela para configurar as sequências corretamente"""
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
            except Exception as e:
                max_ids[nome_tabela] = 0

        return max_ids

    def tratar_string_sql(self, valor):
        """Trata strings para inserção no SQL, evitando injection e caracteres especiais"""
        if valor is None:
            return 'NULL'
        
        # Converter para string e escapar aspas simples
        valor_str = str(valor).replace("'", "''")
        return f"'{valor_str}'"

    def criar_tabela_usuarios(self, session):
        lines = []
        lines.append("-- Tabela: usuarios")
        lines.append("DROP TABLE IF EXISTS usuarios CASCADE;")
        lines.append("CREATE TABLE usuarios (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    nome VARCHAR NOT NULL,")
        lines.append("    username VARCHAR UNIQUE NOT NULL,")
        lines.append("    senha VARCHAR NOT NULL,")
        lines.append("    is_supervisor BOOLEAN DEFAULT FALSE,")
        lines.append("    is_admin BOOLEAN DEFAULT FALSE,")
        lines.append("    is_tecnico BOOLEAN DEFAULT FALSE")
        lines.append(");")
        lines.append("")

        # Inserir dados COM os IDs originais
        usuarios = session.query(Usuario).all()
        for usuario in usuarios:
            values = [
                str(usuario.id),  # Incluir o ID original
                self.tratar_string_sql(usuario.nome),
                self.tratar_string_sql(usuario.username),
                self.tratar_string_sql(usuario.senha),
                'TRUE' if usuario.is_supervisor else 'FALSE',
                'TRUE' if usuario.is_admin else 'FALSE',
                'TRUE' if usuario.is_tecnico else 'FALSE'
            ]
            lines.append(
                f"INSERT INTO usuarios (id, nome, username, senha, is_supervisor, is_admin, is_tecnico) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_tecnicos(self, session):
        lines = []
        lines.append("-- Tabela: tecnicos")
        lines.append("DROP TABLE IF EXISTS tecnicos CASCADE;")
        lines.append("CREATE TABLE tecnicos (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    nome VARCHAR NOT NULL,")
        lines.append("    matricula VARCHAR UNIQUE NOT NULL,")
        lines.append("    telefone VARCHAR NOT NULL")
        lines.append(");")
        lines.append("")

        tecnicos = session.query(Tecnico).all()
        for tecnico in tecnicos:
            values = [
                str(tecnico.id),
                self.tratar_string_sql(tecnico.nome),
                self.tratar_string_sql(tecnico.matricula),
                self.tratar_string_sql(tecnico.telefone)
            ]
            lines.append(f"INSERT INTO tecnicos (id, nome, matricula, telefone) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_fornecedores(self, session):
        lines = []
        lines.append("-- Tabela: fornecedores")
        lines.append("DROP TABLE IF EXISTS fornecedores CASCADE;")
        lines.append("CREATE TABLE fornecedores (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    nome VARCHAR NOT NULL,")
        lines.append("    cnpj VARCHAR,")
        lines.append("    email VARCHAR,")
        lines.append("    telefone VARCHAR")
        lines.append(");")
        lines.append("")

        fornecedores = session.query(Fornecedor).all()
        for fornecedor in fornecedores:
            values = [
                str(fornecedor.id),  # Incluir o ID original
                self.tratar_string_sql(fornecedor.nome),
                self.tratar_string_sql(fornecedor.cnpj),
                self.tratar_string_sql(fornecedor.email),
                self.tratar_string_sql(fornecedor.telefone)
            ]
            lines.append(f"INSERT INTO fornecedores (id, nome, cnpj, email, telefone) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_materiais(self, session):
        lines = []
        lines.append("-- Tabela: materiais")
        lines.append("DROP TABLE IF EXISTS materiais CASCADE;")
        lines.append("CREATE TABLE materiais (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    nome VARCHAR NOT NULL,")
        lines.append("    descricao VARCHAR,")
        lines.append("    tipo VARCHAR NOT NULL,")
        lines.append("    codigo VARCHAR UNIQUE NOT NULL,")
        lines.append("    ativo BOOLEAN DEFAULT TRUE,")
        lines.append("    unidade_medida VARCHAR NOT NULL")
        lines.append(");")
        lines.append("")

        materiais = session.query(Material).all()
        for material in materiais:
            values = [
                str(material.id),  # Incluir o ID original
                self.tratar_string_sql(material.nome),
                self.tratar_string_sql(material.descricao),
                self.tratar_string_sql(material.tipo),
                self.tratar_string_sql(material.codigo),
                'TRUE' if material.ativo else 'FALSE',
                self.tratar_string_sql(material.unidade_medida)
            ]
            lines.append(
                f"INSERT INTO materiais (id, nome, descricao, tipo, codigo, ativo, unidade_medida) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_estoques(self, session):
        lines = []
        lines.append("-- Tabela: estoques")
        lines.append("DROP TABLE IF EXISTS estoques CASCADE;")
        lines.append("CREATE TABLE estoques (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    material_id INTEGER REFERENCES materiais(id),")
        lines.append("    quantidade NUMERIC NOT NULL,")
        lines.append("    valor_minimo NUMERIC NOT NULL,")
        lines.append("    status VARCHAR NOT NULL,")
        lines.append("    unidade_medida VARCHAR NOT NULL,")
        lines.append("    observacao VARCHAR,")
        lines.append("    monitorar BOOLEAN DEFAULT FALSE")
        lines.append(");")
        lines.append("")

        estoques = session.query(Estoque).all()
        for estoque in estoques:
            values = [
                str(estoque.id),  # Incluir o ID original
                str(estoque.material_id),
                str(estoque.quantidade),
                str(estoque.valor_minimo),
                self.tratar_string_sql(estoque.status),
                self.tratar_string_sql(estoque.unidade_medida),
                self.tratar_string_sql(estoque.observacao),
                'TRUE' if estoque.monitorar else 'FALSE'
            ]
            lines.append(
                f"INSERT INTO estoques (id, material_id, quantidade, valor_minimo, status, unidade_medida, observacao, monitorar) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_entradas_produtos(self, session):
        lines = []
        lines.append("-- Tabela: entradas_produtos")
        lines.append("DROP TABLE IF EXISTS entradas_produtos CASCADE;")
        lines.append("CREATE TABLE entradas_produtos (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    tipo_documento VARCHAR NOT NULL,")
        lines.append("    numero_documento VARCHAR NOT NULL,")
        lines.append("    produto_id INTEGER REFERENCES materiais(id),")
        lines.append("    quantidade NUMERIC NOT NULL,")
        lines.append("    unidade_medida VARCHAR NOT NULL,")
        lines.append("    data_entrada TIMESTAMP NOT NULL,")
        lines.append("    ordem_servico VARCHAR,")
        lines.append("    observacao VARCHAR,")
        lines.append("    numero_nf VARCHAR,")
        lines.append("    patrimonio VARCHAR")
        lines.append(");")
        lines.append("")

        entradas = session.query(EntradaProduto).all()
        for entrada in entradas:
            values = [
                str(entrada.id),  # Incluir o ID original
                self.tratar_string_sql(entrada.tipo_documento),
                self.tratar_string_sql(entrada.numero_documento),
                str(entrada.produto_id),
                str(entrada.quantidade),
                self.tratar_string_sql(entrada.unidade_medida),
                f"'{entrada.data_entrada.strftime('%Y-%m-%d %H:%M:%S')}'" if entrada.data_entrada else 'NULL',
                self.tratar_string_sql(entrada.ordem_servico),
                self.tratar_string_sql(entrada.observacao),
                self.tratar_string_sql(entrada.numero_nf),
                self.tratar_string_sql(getattr(entrada, 'patrimonio', None))
            ]
            lines.append(
                f"INSERT INTO entradas_produtos (id, tipo_documento, numero_documento, produto_id, quantidade, unidade_medida, data_entrada, ordem_servico, observacao, numero_nf, patrimonio) VALUES ({', '.join(values)});"
            )
        lines.append("")
        return lines

    def criar_tabela_requisicoes(self, session):
        lines = []
        lines.append("-- Tabela: requisicoes")
        lines.append("DROP TABLE IF EXISTS requisicoes CASCADE;")
        lines.append("CREATE TABLE requisicoes (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    ordem_servico VARCHAR NOT NULL,")
        lines.append("    produto_id INTEGER REFERENCES materiais(id),")
        lines.append("    produto_nome VARCHAR NOT NULL,")
        lines.append("    matricula_tecnico VARCHAR REFERENCES tecnicos(matricula),")
        lines.append("    nome_tecnico VARCHAR,")
        lines.append("    quantidade NUMERIC NOT NULL,")
        lines.append("    data_requisicao TIMESTAMP NOT NULL,")
        lines.append("    nome_usuario VARCHAR REFERENCES usuarios(username),")
        lines.append("    local_retirada VARCHAR,")
        lines.append("    status VARCHAR DEFAULT 'Aberta',")
        lines.append("    numero_nf VARCHAR,")
        lines.append("    numero_sm VARCHAR,")
        lines.append("    unidade_medida VARCHAR NOT NULL,")
        lines.append("    usuario_fechou VARCHAR,")
        lines.append("    data_fechamento TIMESTAMP,")
        lines.append("    observacao VARCHAR,")
        lines.append("    patrimonio VARCHAR")
        lines.append(");")
        lines.append("")

        requisicoes = session.query(Requisicao).all()
        for req in requisicoes:
            values = [
                str(req.id),  # Incluir o ID original
                self.tratar_string_sql(req.ordem_servico),
                str(req.produto_id),
                self.tratar_string_sql(req.produto_nome),
                self.tratar_string_sql(req.matricula_tecnico),
                self.tratar_string_sql(req.nome_tecnico),
                str(req.quantidade),
                f"'{req.data_requisicao.strftime('%Y-%m-%d %H:%M:%S')}'" if req.data_requisicao else 'NULL',
                self.tratar_string_sql(req.nome_usuario),
                self.tratar_string_sql(req.local_retirada),
                self.tratar_string_sql(req.status),
                self.tratar_string_sql(req.numero_nf),
                self.tratar_string_sql(req.numero_sm),
                self.tratar_string_sql(req.unidade_medida),
                self.tratar_string_sql(req.usuario_fechou),
                f"'{req.data_fechamento.strftime('%Y-%m-%d %H:%M:%S')}'" if req.data_fechamento else 'NULL',
                self.tratar_string_sql(req.observacao),
                self.tratar_string_sql(req.patrimonio)
            ]
            lines.append(
                f"INSERT INTO requisicoes (id, ordem_servico, produto_id, produto_nome, matricula_tecnico, nome_tecnico, quantidade, data_requisicao, nome_usuario, local_retirada, status, numero_nf, numero_sm, unidade_medida, usuario_fechou, data_fechamento, observacao, patrimonio) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_devolucoes(self, session):
        lines = []
        lines.append("-- Tabela: devolucoes")
        lines.append("DROP TABLE IF EXISTS devolucoes CASCADE;")
        lines.append("CREATE TABLE devolucoes (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    ordem_servico VARCHAR NOT NULL,")
        lines.append("    produto_id INTEGER REFERENCES materiais(id),")
        lines.append("    produto_nome VARCHAR NOT NULL,")
        lines.append("    quantidade NUMERIC NOT NULL,")
        lines.append("    data_devolucao TIMESTAMP NOT NULL,")
        lines.append("    motivo_retorno VARCHAR,")
        lines.append("    numero_nf VARCHAR,")
        lines.append("    numero_sm VARCHAR,")
        lines.append("    usuario_fechou VARCHAR,")
        lines.append("    patrimonio VARCHAR")
        lines.append(");")
        lines.append("")

        devolucoes = session.query(Devolucao).all()
        for dev in devolucoes:
            values = [
                str(dev.id),  # Incluir o ID original
                self.tratar_string_sql(dev.ordem_servico),
                str(dev.produto_id),
                self.tratar_string_sql(dev.produto_nome),
                str(dev.quantidade),
                f"'{dev.data_devolucao.strftime('%Y-%m-%d %H:%M:%S')}'" if dev.data_devolucao else 'NULL',
                self.tratar_string_sql(dev.motivo_retorno),
                self.tratar_string_sql(dev.numero_nf),
                self.tratar_string_sql(dev.numero_sm),
                self.tratar_string_sql(dev.usuario_fechou),
                self.tratar_string_sql(dev.patrimonio)
            ]
            lines.append(
                f"INSERT INTO devolucoes (id, ordem_servico, produto_id, produto_nome, quantidade, data_devolucao, motivo_retorno, numero_nf, numero_sm, usuario_fechou, patrimonio) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_movimentacao_estoque(self, session):
        lines = []
        lines.append("-- Tabela: movimentacao_estoque")
        lines.append("DROP TABLE IF EXISTS movimentacao_estoque CASCADE;")
        lines.append("CREATE TABLE movimentacao_estoque (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    material_id INTEGER REFERENCES materiais(id),")
        lines.append("    tipo_movimento VARCHAR(50) NOT NULL,")
        lines.append("    quantidade NUMERIC NOT NULL,")
        lines.append("    justificativa VARCHAR(255) NOT NULL,")
        lines.append("    data_movimentacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        lines.append(");")
        lines.append("")

        movimentacoes = session.query(MovimentacaoEstoque).all()
        for mov in movimentacoes:
            values = [
                str(mov.id),  # Incluir o ID original
                str(mov.material_id),
                self.tratar_string_sql(mov.tipo_movimento),
                str(mov.quantidade),
                self.tratar_string_sql(mov.justificativa),
                f"'{mov.data_movimentacao.strftime('%Y-%m-%d %H:%M:%S')}'" if mov.data_movimentacao else 'NULL'
            ]
            lines.append(
                f"INSERT INTO movimentacao_estoque (id, material_id, tipo_movimento, quantidade, justificativa, data_movimentacao) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def criar_tabela_pdf_arquivos(self, session):
        lines = []
        lines.append("-- Tabela: pdf_arquivos")
        lines.append("DROP TABLE IF EXISTS pdf_arquivos CASCADE;")
        lines.append("CREATE TABLE pdf_arquivos (")
        lines.append("    id SERIAL PRIMARY KEY,")
        lines.append("    nome_arquivo VARCHAR NOT NULL,")
        lines.append("    conteudo BYTEA NOT NULL,")
        lines.append("    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,")
        lines.append("    ordem_servico VARCHAR NOT NULL")
        lines.append(");")
        lines.append("")

        # Para PDFs, vamos pular o conteudo binário no backup texto
        pdfs = session.query(PDFArquivo).all()
        for pdf in pdfs:
            values = [
                str(pdf.id),
                self.tratar_string_sql(pdf.nome_arquivo),
                "'\\x'",  # Placeholder para conteudo binário
                f"'{pdf.data_criacao.strftime('%Y-%m-%d %H:%M:%S')}'" if pdf.data_criacao else 'NULL',
                self.tratar_string_sql(pdf.ordem_servico)
            ]
            lines.append(
                f"-- INSERT INTO pdf_arquivos (id, nome_arquivo, conteudo, data_criacao, ordem_servico) VALUES ({', '.join(values)});")

        lines.append("")
        return lines

    def salvar_sql(self):
        conteudo = self.sql_text.toPlainText()
        if not conteudo.strip():
            QMessageBox.warning(self, "Aviso", "Use primeiro 'Gerar Backup SQL' para criar o conteúdo antes de salvar.")
            return

        nome_arquivo, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar Backup SQL",
            f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql",
            "SQL Files (*.sql);;All Files (*)"
        )
        if nome_arquivo:
            try:
                with open(nome_arquivo, 'w', encoding='utf-8') as f:
                    f.write(conteudo)
                QMessageBox.information(self, "Salvo", f"Backup salvo em:\n{nome_arquivo}")
                self.accept()
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Erro ao salvar arquivo: {e}")