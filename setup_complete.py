# setup_complete.py - Script completo para configurar o ícone do PJERJ
import os
import shutil
from PIL import Image

def setup_pjerj_icon():
    """
    Script completo para configurar o ícone do PJERJ no projeto
    """
    
    # Caminhos
    desktop_path = r"C:\Users\mathe\OneDrive\Área de Trabalho"
    project_path = r"C:\Users\mathe\OneDrive\Área de Trabalho\Controle-De-Material-2025-master"
    
    print("=== CONFIGURAÇÃO DO ÍCONE PJERJ ===\n")
    
    # Passo 1: Localizar a imagem do logo
    print("1. Localizando imagem do logo...")
    
    # Lista de possíveis nomes de arquivo
    possible_names = [
        "logo-pjerj-preto.png",  # Nome encontrado na sua área de trabalho
        "pjerj.png", "PJERJ.png", "logo_pjerj.png", "logo.png",
        "pjerj.jpg", "PJERJ.jpg", "logo_pjerj.jpg", "logo.jpg",
        "pjerj_logo.png", "pjerj_icon.png", "logo-pjerj.png"
    ]
    
    logo_path = None
    for name in possible_names:
        test_path = os.path.join(desktop_path, name)
        if os.path.exists(test_path):
            logo_path = test_path
            print(f"   ✓ Encontrado: {name}")
            break
    
    if not logo_path:
        print("   ❌ Logo não encontrado!")
        print("   Arquivos de imagem disponíveis na área de trabalho:")
        
        image_files = []
        try:
            for file in os.listdir(desktop_path):
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                    image_files.append(file)
                    print(f"      - {file}")
        except Exception as e:
            print(f"   Erro ao listar arquivos: {e}")
        
        if image_files:
            print(f"\n   Por favor, renomeie o arquivo do logo para 'pjerj.png' e execute novamente.")
        return False
    
    # Passo 2: Criar o ícone ICO
    print(f"\n2. Convertendo {os.path.basename(logo_path)} para ícone...")
    
    try:
        # Carregar imagem
        img = Image.open(logo_path)
        print(f"   Imagem original: {img.size} - {img.mode}")
        
        # Converter para RGBA se necessário
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
            print("   Convertido para RGBA para manter transparência")
        
        # Tamanhos do ícone
        sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
        
        # Redimensionar para cada tamanho
        icon_images = []
        for size in sizes:
            resized = img.resize(size, Image.Resampling.LANCZOS)
            icon_images.append(resized)
            print(f"   ✓ Criado tamanho {size[0]}x{size[1]}")
        
        # Salvar o ícone no projeto
        icon_path = os.path.join(project_path, "pjerj_icon.ico")
        icon_images[0].save(
            icon_path,
            format='ICO',
            sizes=[img.size for img in icon_images],
            append_images=icon_images[1:]
        )
        print(f"   ✓ Ícone salvo em: {icon_path}")
        
        # Backup na área de trabalho
        backup_path = os.path.join(desktop_path, "pjerj_icon.ico")
        shutil.copy2(icon_path, backup_path)
        print(f"   ✓ Backup criado: {backup_path}")
        
    except Exception as e:
        print(f"   ❌ Erro ao criar ícone: {e}")
        return False
    
    # Passo 3: Verificar e criar arquivo de spec do PyInstaller
    print(f"\n3. Criando configuração do PyInstaller...")
    
    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['SistemaDeEstoque.py'],  # Ajuste o nome do seu arquivo principal se necessário
    pathex=[r'{project_path}'],
    binaries=[],
    datas=[
        (r'{project_path}\\imagens', 'imagens'),  # Inclui pasta de imagens se existir
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SistemaDeEstoque',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Para aplicações GUI
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=r'{icon_path}',  # ÍCONE PERSONALIZADO
    version_info={{
        'version': (2, 1, 0, 0),
        'company_name': 'PJERJ - Poder Judiciário do Estado do Rio de Janeiro',
        'file_description': 'Sistema de Gestão de Materiais',
        'internal_name': 'SistemaDeEstoque',
        'legal_copyright': 'Copyright (C) 2025 PJERJ',
        'original_filename': 'SistemaDeEstoque.exe',
        'product_name': 'Sistema de Gestão de Materiais PJERJ',
        'product_version': '2.1.0.0'
    }}
)
'''
    
    spec_path = os.path.join(project_path, "SistemaDeEstoque.spec")
    try:
        with open(spec_path, 'w', encoding='utf-8') as f:
            f.write(spec_content)
        print(f"   ✓ Arquivo .spec criado: {spec_path}")
    except Exception as e:
        print(f"   ❌ Erro ao criar arquivo .spec: {e}")
        return False
    
    # Passo 4: Instruções finais
    print(f"\n4. ✅ CONFIGURAÇÃO CONCLUÍDA!")
    print(f"\nPróximos passos:")
    print(f"   1. Para recompilar o executável:")
    print(f"      cd \"{project_path}\"")
    print(f"      pyinstaller SistemaDeEstoque.spec")
    print(f"")
    print(f"   2. Para criar o instalador:")
    print(f"      - Use o Inno Setup com o script atualizado")
    print(f"      - O ícone já está configurado em: pjerj_icon.ico")
    print(f"")
    print(f"   3. Arquivos criados:")
    print(f"      - {icon_path}")
    print(f"      - {spec_path}")
    print(f"      - {backup_path}")
    
    return True

if __name__ == "__main__":
    try:
        success = setup_pjerj_icon()
        
        if not success:
            print(f"\n❌ Configuração falhou. Verifique os erros acima.")
        
    except KeyboardInterrupt:
        print(f"\n\n⚠️ Processo cancelado pelo usuário.")
    except Exception as e:
        print(f"\n❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
    
    input(f"\nPressione Enter para sair...")