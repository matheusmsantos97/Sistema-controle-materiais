import logging

class SessaoUsuario:
    _username = None
    _nome_completo = None
    _is_admin = False
    _is_supervisor = False

    @staticmethod
    def set_usuario(username, nome_completo=None, is_admin=False, is_supervisor=False):
        logging.info(f"Definindo usuário logado: {username}")
        SessaoUsuario._username = username
        SessaoUsuario._nome_completo = nome_completo or username
        SessaoUsuario._is_admin = is_admin
        SessaoUsuario._is_supervisor = is_supervisor
        logging.info(f"Permissões definidas - Admin: {is_admin}, Supervisor: {is_supervisor}")

    @staticmethod
    def get_usuario():
        logging.info(f"Retornando usuário logado: {SessaoUsuario._username}")
        return SessaoUsuario._username

    @staticmethod
    def get_nome_completo():
        logging.info(f"Retornando nome completo: {SessaoUsuario._nome_completo}")
        return SessaoUsuario._nome_completo

    @staticmethod
    def is_admin():
        return SessaoUsuario._is_admin

    @staticmethod
    def is_supervisor():
        # Admin também tem permissões de supervisor
        return SessaoUsuario._is_supervisor or SessaoUsuario._is_admin

    @staticmethod
    def limpar_sessao():
        logging.info("Limpando dados da sessão")
        SessaoUsuario._username = None
        SessaoUsuario._nome_completo = None
        SessaoUsuario._is_admin = False
        SessaoUsuario._is_supervisor = False