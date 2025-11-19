# utils.py

import os
import winreg
import sys


def get_pdf_directory():
    # Primeiro, tenta obter o diretório de instalação do registro
    install_dir = get_install_location()
    if install_dir:
        pdf_dir = os.path.join(install_dir, "pdfs")
        if os.path.exists(pdf_dir):
            return pdf_dir

    # Se não encontrar no registro, tenta o diretório do executável
    if getattr(sys, 'frozen', False):
        # Se for um executável criado pelo PyInstaller
        base_path = sys._MEIPASS
    else:
        # Se for um script Python normal
        base_path = os.path.dirname(os.path.abspath(__file__))

    pdf_dir = os.path.join(base_path, "pdfs")
    if os.path.exists(pdf_dir):
        return pdf_dir

    # Se ainda não encontrou, usa um diretório no perfil do usuário
    user_dir = os.path.join(os.path.expanduser('~'), 'SistemaDeEstoque', 'pdfs')
    os.makedirs(user_dir, exist_ok=True)
    return user_dir


def get_install_location():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Sistema de Gestão de Materiais 1.0_is1") as key:
            return winreg.QueryValueEx(key, "InstallLocation")[0]
    except:
        return None