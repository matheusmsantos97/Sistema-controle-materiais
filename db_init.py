import logging
import os
from sqlalchemy.exc import SQLAlchemyError
from database_config import engine, session_scope, Base
from banco_de_dados import (
    Usuario, PDFArquivo, Material, Estoque, 
    EntradaProduto, Fornecedor, Tecnico, 
    Requisicao, Devolucao, MovimentacaoEstoque
)
import bcrypt

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_tables():
    try:
        Base.metadata.create_all(engine)
        logger.info("Tabelas criadas com sucesso.")
    except SQLAlchemyError as e:
        logger.error(f"Erro ao criar tabelas: {e}")


def test_connection():
    try:
        with engine.connect() as conn:
            logger.info("Conexão com o banco de dados estabelecida com sucesso!")
        return True
    except SQLAlchemyError as e:
        logger.error(f"Erro ao conectar ao banco de dados: {e}")
        return False


def create_admin_user():
    """
    Cria usuário admin inicial.
    IMPORTANTE: Altere a senha padrão após a primeira instalação!
    """
    try:
        with session_scope() as session:
            admin_user = session.query(Usuario).filter_by(username='admin').first()
            if not admin_user:
                # Senha padrão inicial - DEVE SER ALTERADA após instalação
                senha_padrao = os.getenv('ADMIN_PASSWORD', 'admin123')
                hashed_password = bcrypt.hashpw(senha_padrao.encode('utf-8'), bcrypt.gensalt())
                admin_user = Usuario(
                    nome='Administrador',
                    username='admin',
                    senha=hashed_password.decode('utf-8'),
                    is_supervisor=True,
                    is_admin=True
                )
                session.add(admin_user)
                logger.info("Usuário 'admin' criado com sucesso.")
                logger.warning("⚠️ ATENÇÃO: Altere a senha do admin após a instalação!")
                return True
            else:
                logger.info("Usuário 'admin' já existe.")
                return True
    except Exception as e:
        logger.error(f"Erro ao criar usuário admin: {e}")
        return False


def create_supervisor_user(username, nome_completo, senha):
    """
    Cria ou atualiza um usuário supervisor.
    
    Args:
        username: Nome de usuário
        nome_completo: Nome completo do usuário
        senha: Senha (será criptografada)
    """
    try:
        with session_scope() as session:
            existing_user = session.query(Usuario).filter_by(username=username).first()
            if not existing_user:
                hashed_password = bcrypt.hashpw(senha.encode('utf-8'), bcrypt.gensalt())
                supervisor_user = Usuario(
                    nome=nome_completo,
                    username=username,
                    senha=hashed_password.decode('utf-8'),
                    is_supervisor=True
                )
                session.add(supervisor_user)
                logger.info(f"Usuário supervisor '{username}' criado com sucesso.")
                return True
            else:
                # Atualizar usuário existente para ser supervisor se ainda não for
                if not existing_user.is_supervisor:
                    existing_user.is_supervisor = True
                    logger.info(f"Usuário '{username}' atualizado para supervisor.")
                    return True
                else:
                    logger.info(f"Usuário '{username}' já é supervisor.")
                    return True
    except Exception as e:
        logger.error(f"Erro ao criar/atualizar supervisor {username}: {e}")
        return False


def initialize_data():
    """
    Inicializa dados básicos do sistema.
    Cria apenas o usuário admin. Outros usuários devem ser criados via interface.
    """
    try:
        # Criar admin primeiro
        if create_admin_user():
            logger.info("Admin inicializado com sucesso")
            logger.info("⚠️ IMPORTANTE: Crie outros usuários através da interface do sistema")
            return True
        return False
    except Exception as e:
        logger.error(f"Erro durante a inicialização dos dados: {e}")
        return False


def alterar_senha_usuario(username, nova_senha):
    """
    Altera a senha de um usuário existente.
    
    Args:
        username: Nome de usuário
        nova_senha: Nova senha (será criptografada)
    
    Returns:
        bool: True se a senha foi alterada com sucesso
    """
    try:
        with session_scope() as session:
            usuario = session.query(Usuario).filter_by(username=username).first()
            if usuario:
                # Criptografar nova senha
                hashed_password = bcrypt.hashpw(nova_senha.encode('utf-8'), bcrypt.gensalt())
                usuario.senha = hashed_password.decode('utf-8')
                session.commit()
                logger.info(f"Senha do usuário '{username}' alterada com sucesso.")
                return True
            else:
                logger.error(f"Usuário '{username}' não encontrado.")
                return False
    except Exception as e:
        logger.error(f"Erro ao alterar senha do usuário {username}: {e}")
        return False


if __name__ == "__main__":
    if test_connection():
        create_tables()
        if initialize_data():
            logger.info("Inicialização concluída com sucesso")
            logger.info("")
            logger.info("=" * 60)
            logger.info("SISTEMA INICIALIZADO")
            logger.info("=" * 60)
            logger.info("Usuário padrão: admin")
            logger.info("Senha padrão: admin123 (ou definida em ADMIN_PASSWORD)")
            logger.info("")
            logger.info("⚠️ IMPORTANTE:")
            logger.info("1. Altere a senha do admin após o primeiro login")
            logger.info("2. Crie outros usuários através da interface do sistema")
            logger.info("=" * 60)
        else:
            logger.error("Falha na inicialização")