# utils_admin.py - Crie este arquivo ou adicione essas funções em um módulo utilitário

from datetime import datetime
import os
import sys
import ctypes
import tempfile
import logging
from pathlib import Path

def is_running_as_admin():
    """Verifica se o aplicativo está sendo executado como administrador"""
    try:
        if sys.platform.startswith('win'):
            return ctypes.windll.shell32.IsUserAnAdmin()
        else:
            return os.geteuid() == 0  # Para sistemas Unix
    except:
        return False

def get_original_user_profile():
    """Obtém o perfil do usuário original mesmo quando executado como admin"""
    try:
        if sys.platform.startswith('win') and is_running_as_admin():
            # Quando executado como admin, tentar obter o usuário original
            import winreg
            try:
                # Tentar obter o último usuário logado
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                   r"SOFTWARE\Microsoft\Windows\CurrentVersion\Authentication\LogonUI")
                last_user, _ = winreg.QueryValueEx(key, "LastLoggedOnUser")
                winreg.CloseKey(key)
                
                if '\\' in last_user:
                    username = last_user.split('\\')[1]
                    user_profile = f"C:\\Users\\{username}"
                    if os.path.exists(user_profile):
                        return user_profile
            except:
                pass
        
        # Fallback para USERPROFILE
        return os.environ.get('USERPROFILE', os.path.expanduser('~'))
    except:
        return os.path.expanduser('~')

def get_user_temp_directory():
    """Obtém diretório temporário do usuário, mesmo quando executado como admin"""
    try:
        user_profile = get_original_user_profile()
        
        # Tentar vários locais possíveis
        possible_temps = [
            os.path.join(user_profile, 'AppData', 'Local', 'Temp'),
            os.path.join(user_profile, 'AppData', 'Local'),
            os.path.join(user_profile, 'Documents'),
            tempfile.gettempdir()
        ]
        
        for temp_dir in possible_temps:
            try:
                # Criar subdiretório para a aplicação
                app_temp = os.path.join(temp_dir, 'MaterialControl', 'PDFs')
                os.makedirs(app_temp, exist_ok=True)
                
                # Testar se consegue escrever
                test_file = os.path.join(app_temp, 'test.tmp')
                with open(test_file, 'w') as f:
                    f.write('test')
                os.remove(test_file)
                
                return app_temp
            except:
                continue
        
        # Último recurso
        return tempfile.gettempdir()
    except Exception as e:
        logging.error(f"Erro ao obter diretório temporário do usuário: {e}")
        return tempfile.gettempdir()

def open_file_as_user(file_path):
    """
    Abre um arquivo tentando usar o contexto do usuário original
    """
    try:
        if sys.platform.startswith('win'):
            if is_running_as_admin():
                # Quando executado como admin, tentar abrir sem privilégios elevados
                try:
                    # Método 1: usar ShellExecute com SW_SHOW
                    ctypes.windll.shell32.ShellExecuteW(
                        None, "open", file_path, None, None, 1
                    )
                    return True
                except:
                    pass
                
                try:
                    # Método 2: usar os.startfile
                    os.startfile(file_path)
                    return True
                except:
                    pass
            else:
                # Não é admin, usar método normal
                os.startfile(file_path)
                return True
        else:
            # Sistemas Unix
            import subprocess
            subprocess.run(['xdg-open', file_path], check=False)
            return True
    except Exception as e:
        logging.error(f"Erro ao abrir arquivo: {e}")
        return False

def create_secure_temp_file(filename_prefix="temp", extension=".pdf"):
    """
    Cria um arquivo temporário em local seguro, mesmo quando executado como admin
    """
    try:
        temp_dir = get_user_temp_directory()
        
        # Criar nome único para o arquivo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}{extension}"
        
        file_path = os.path.join(temp_dir, filename)
        
        # Verificar se o diretório existe
        os.makedirs(temp_dir, exist_ok=True)
        
        return file_path
        
    except Exception as e:
        logging.error(f"Erro ao criar arquivo temporário: {e}")
        # Fallback para tempfile padrão
        return os.path.join(tempfile.gettempdir(), f"{filename_prefix}_{timestamp}{extension}")

def fix_pdf_permissions(file_path):
    """
    Corrige permissões do arquivo PDF para que possa ser acessado pelo usuário
    """
    try:
        if sys.platform.startswith('win') and os.path.exists(file_path):
            # No Windows, garantir que o arquivo não esteja marcado como read-only
            import stat
            current_permissions = os.stat(file_path).st_mode
            os.chmod(file_path, current_permissions | stat.S_IWRITE | stat.S_IREAD)
            
            # Tentar definir o proprietário como o usuário atual
            try:
                import win32security
                import win32api
                
                # Obter SID do usuário atual
                user_sid = win32security.GetTokenInformation(
                    win32security.OpenProcessToken(win32api.GetCurrentProcess(), 
                    win32security.TOKEN_QUERY), 
                    win32security.TokenUser
                )[0]
                
                # Definir como proprietário
                win32security.SetFileSecurity(
                    file_path,
                    win32security.OWNER_SECURITY_INFORMATION,
                    win32security.SECURITY_DESCRIPTOR()
                )
            except:
                pass  # Se falhar, continuar sem erro
                
        return True
    except Exception as e:
        logging.warning(f"Não foi possível ajustar permissões do arquivo: {e}")
        return False