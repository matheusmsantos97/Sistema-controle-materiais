from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, scoped_session
from contextlib import contextmanager
import os
from urllib.parse import quote_plus

try:
    from ip_config_backup import get_server_ip
except ImportError:
    from ip_config import get_server_ip

# Configurações do banco de dados - usando variáveis de ambiente
usuario = os.getenv('DB_USER')
senha_raw = os.getenv('DB_PASSWORD')
endereco_do_servidor = get_server_ip()
nome_do_banco = os.getenv('DB_NAME')

# Validação das variáveis de ambiente
if not all([usuario, senha_raw, nome_do_banco]):
    raise ValueError(
        "Variáveis de ambiente não configuradas!\n"
        "Certifique-se de criar o arquivo .env com as seguintes variáveis:\n"
        "DB_USER, DB_PASSWORD, DB_NAME\n"
        "Use o arquivo .env.example como referência."
    )

# Encode da senha apenas se ela existir
senha = quote_plus(senha_raw)

DATABASE_URL = f'postgresql://{usuario}:{senha}@{endereco_do_servidor}:5432/{nome_do_banco}'

# Configuração do engine com pool de conexões
engine = create_engine(
    DATABASE_URL,
    echo=False,  # Definido como False para reduzir logs
    pool_size=5,  # Número de conexões permanentes
    max_overflow=10,  # Conexões extras permitidas
    pool_timeout=30,  # Timeout para obter conexão
    pool_recycle=1800,  # Reciclar conexões após 30 minutos
    pool_pre_ping=True  # Verifica a conexão antes de usar
)

# Criação da sessão com escopo
session_factory = sessionmaker(bind=engine)
Session = scoped_session(session_factory)
Base = declarative_base()

@contextmanager
def session_scope():
    """Context manager para gerenciar sessões do banco de dados."""
    session = Session()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()
        Session.remove()  # Remove a sessão do registro de escopo

def get_db_session():
    """Função para obter uma nova sessão do banco de dados."""
    return Session()

def cleanup_connections():
    """Função para limpar todas as conexões."""
    Session.remove()
    engine.dispose()

# Exporte as funções e objetos necessários
__all__ = ['engine', 'Session', 'Base', 'session_scope', 'get_db_session', 'cleanup_connections']

def reset_engine():
    """Recria o engine com o IP atualizado no config.ini"""
    global engine, Session, DATABASE_URL
    
    from ip_config import get_server_ip
    
    usuario = os.getenv('DB_USER')
    senha_raw = os.getenv('DB_PASSWORD')
    nome_do_banco = os.getenv('DB_NAME')
    endereco_do_servidor = get_server_ip()

    if not all([usuario, senha_raw, nome_do_banco]):
        raise ValueError("Variáveis de ambiente não configuradas!")

    senha = quote_plus(senha_raw)
    DATABASE_URL = f'postgresql://{usuario}:{senha}@{endereco_do_servidor}:5432/{nome_do_banco}'
    
    # Fechar engine antigo
    try:
        Session.remove()
        engine.dispose()
    except Exception:
        pass

    # Criar novo engine
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        pool_size=5,
        max_overflow=10,
        pool_timeout=30,
        pool_recycle=1800,
        pool_pre_ping=True
    )
    
    # Atualizar Session
    session_factory = sessionmaker(bind=engine)
    Session = scoped_session(session_factory)

    return engine