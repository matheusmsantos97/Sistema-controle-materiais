import bcrypt
from sqlalchemy.exc import SQLAlchemyError
from banco_de_dados import Usuario
from database import get_db_session

def create_admin_user():
    """
    Cria o usuário 'admin' se ele ainda não existir.
    """
    with get_db_session() as session:
        admin_user = session.query(Usuario).filter_by(username='admin').first()

        if not admin_user:
            hashed_password = bcrypt.hashpw('admin'.encode('utf-8'), bcrypt.gensalt())
            admin_user = Usuario(
                nome='Administrador',
                username='admin',
                senha=hashed_password.decode('utf-8'),
                is_supervisor=True
            )
            session.add(admin_user)
            session.commit()
            print("Usuário 'admin' criado com sucesso.")
        else:
            print("Usuário 'admin' já existe.")

def create_supervisor_user(username, nome_completo, senha):
    """
    Cria um novo usuário supervisor.

    Args:
    username (str): Nome de usuário único para o novo supervisor.
    nome_completo (str): Nome completo do novo supervisor.
    senha (str): Senha para o novo supervisor.

    Returns:
    bool: True se o usuário foi criado com sucesso, False caso contrário.
    """
    with get_db_session() as session:
        existing_user = session.query(Usuario).filter_by(username=username).first()

        if existing_user:
            print(f"Usuário '{username}' já existe.")
            return False

        hashed_password = bcrypt.hashpw(senha.encode('utf-8'), bcrypt.gensalt())
        supervisor_user = Usuario(
            nome=nome_completo,
            username=username,
            senha=hashed_password.decode('utf-8'),
            is_supervisor=True
        )
        try:
            session.add(supervisor_user)
            session.commit()
            print(f"Usuário supervisor '{username}' criado com sucesso.")
            return True
        except SQLAlchemyError as e:
            session.rollback()
            print(f"Erro ao criar usuário supervisor: {str(e)}")
            return False

def verify_user(username, password):
    """
    Verifica as credenciais do usuário.

    Args:
    username (str): Nome de usuário do usuário.
    password (str): Senha do usuário.

    Returns:
    Usuario: Objeto Usuario se as credenciais forem válidas, None caso contrário.
    """
    with get_db_session() as session:
        user = session.query(Usuario).filter_by(username=username).first()
        if user and bcrypt.checkpw(password.encode('utf-8'), user.senha.encode('utf-8')):
            return user
    return None

# Exemplo de uso:
if __name__ == "__main__":
    create_admin_user()
    create_supervisor_user("supervisor", "Supervisor Geral", "senha_segura")