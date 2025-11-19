from PyInstaller.utils.hooks import collect_data_files, collect_submodules

datas = collect_data_files('seu_pacote_principal')
hiddenimports = collect_submodules('seu_pacote_principal')

# Adicione quaisquer imports ocultos adicionais aqui
hiddenimports += ['fitz', 'fpdf', 'bcrypt', 'PyQt5', 'PyQt5.QtWebEngineWidgets', 'cffi', 'PyQt5.QtCore', 'PyQt5.QtGui', 'PyQt5.QtWidgets', '_cffi_backend']

# Adicione quaisquer arquivos de dados adicionais aqui
datas += [
    ('.', '.'),  # Isso adicionará todos os arquivos do diretório atual
    ('imagens', 'imagens'),  # Isso adicionará a pasta de imagens
]