# fix_icon_for_windows.py
"""
Solução específica para ícones com poucas cores que ficam borrados no Windows
"""

from PIL import Image, ImageDraw, ImageFilter
import os
import subprocess

def create_windows_optimized_icon():
    desktop_path = r"C:\Users\mathe\OneDrive\Área de Trabalho"
    project_path = r"C:\Users\mathe\OneDrive\Área de Trabalho\Controle-De-Material-2025-master"
    logo_path = os.path.join(desktop_path, "logo-pjerj-preto.png")
    
    print("Criando ícone otimizado para Windows...")
    
    # Carregar imagem
    img = Image.open(logo_path).convert('RGBA')
    
    # TRUQUE 1: Adicionar background sólido branco para ícones pequenos
    # Isso previne problemas de transparência no Windows
    sizes_with_bg = []
    sizes_without_bg = []
    
    for size in [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]:
        resized = img.resize((size, size), Image.Resampling.LANCZOS)
        
        if size <= 48:
            # Para tamanhos pequenos, adicionar fundo branco
            bg = Image.new('RGBA', (size, size), (255, 255, 255, 255))
            bg.paste(resized, (0, 0), resized)
            
            # Adicionar borda fina preta para definição
            draw = ImageDraw.Draw(bg)
            draw.rectangle([0, 0, size-1, size-1], outline=(200, 200, 200), width=1)
            
            sizes_with_bg.append(bg)
        else:
            # Tamanhos grandes mantém transparência
            sizes_without_bg.append(resized)
    
    all_sizes = sizes_with_bg + sizes_without_bg
    
    # Salvar como ICO
    icon_path = os.path.join(project_path, "pjerj_icon_windows.ico")
    all_sizes[0].save(
        icon_path,
        format='ICO',
        sizes=[(img.width, img.height) for img in all_sizes],
        append_images=all_sizes[1:]
    )
    
    print(f"✅ Ícone otimizado criado: {icon_path}")
    
    # TRUQUE 2: Criar também versão PNG para o Windows 10/11
    png_256 = img.resize((256, 256), Image.Resampling.LANCZOS)
    png_path = os.path.join(project_path, "pjerj_icon.png")
    png_256.save(png_path)
    
    print(f"✅ PNG alternativo criado: {png_path}")
    
    # Copiar para substituir o ícone atual
    import shutil
    current_ico = os.path.join(project_path, "pjerj_icon.ico")
    shutil.copy2(icon_path, current_ico)
    print(f"✅ Ícone principal atualizado")
    
    return icon_path

def force_refresh():
    """Força o Windows a atualizar os ícones"""
    print("\nForçando atualização...")
    
    # Método 1: Atualizar via registro
    subprocess.run('ie4uinit.exe -show', shell=True, capture_output=True)
    
    # Método 2: Limpar cache específico
    subprocess.run('del /f /q "%userprofile%\\AppData\\Local\\IconCache.db"', shell=True, capture_output=True)
    
    # Método 3: Refresh do explorer
    subprocess.run('taskkill /f /im explorer.exe & start explorer.exe', shell=True, capture_output=True)
    
    print("✅ Cache atualizado")

def test_with_resource_hacker():
    """Alternativa: instruções para Resource Hacker"""
    print("\n" + "="*60)
    print("ALTERNATIVA: Use Resource Hacker")
    print("="*60)
    print("""
Se o ícone ainda estiver borrado, tente o Resource Hacker:

1. Baixe Resource Hacker (grátis):
   http://www.angusj.com/resourcehacker/

2. Abra o SistemaDeEstoque.exe com Resource Hacker

3. Vá em: Icon > 1 > 1033

4. Clique direito > Replace Icon

5. Selecione o pjerj_icon_windows.ico

6. Salve o executável

Isso injeta o ícone diretamente no EXE, bypassing
os problemas do PyInstaller.
    """)

if __name__ == "__main__":
    print("CORREÇÃO PARA ÍCONE COM POUCAS CORES")
    print("="*60)
    
    # Criar ícone otimizado
    create_windows_optimized_icon()
    
    # Forçar refresh
    print("\nDeseja forçar atualização do cache? (S/N)")
    if input().upper() == 'S':
        force_refresh()
    
    # Mostrar alternativa
    test_with_resource_hacker()
    
    print("\nPróximos passos:")
    print("1. Recompile: pyinstaller SistemaDeEstoque.spec")
    print("2. Teste o novo executável")
    print("3. Se ainda estiver borrado, use Resource Hacker")
    
    input("\nPressione Enter...")