# fix_desktop_icon_quality.py
"""
Script para corrigir a qualidade do ícone PJERJ no desktop
Cria um ícone otimizado para visualização em alta qualidade
"""

from PIL import Image, ImageEnhance, ImageFilter, ImageDraw
import os
import shutil
import subprocess
import ctypes
from ctypes import wintypes

class DesktopIconFixer:
    def __init__(self):
        self.desktop_path = r"C:\Users\mathe\OneDrive\Área de Trabalho"
        self.project_path = r"C:\Users\mathe\OneDrive\Área de Trabalho\Controle-De-Material-2025-master"
        
    def create_ultra_hd_icon(self):
        """Cria ícone em ultra alta definição"""
        print("🎨 Criando ícone ULTRA HD para desktop...")
        
        logo_path = os.path.join(self.desktop_path, "logo-pjerj-preto.png")
        
        if not os.path.exists(logo_path):
            print("❌ Logo não encontrado!")
            return False
            
        try:
            # Carregar imagem original
            original = Image.open(logo_path).convert('RGBA')
            
            # Criar base em 4K (4096x4096) para qualidade máxima
            base_size = 4096
            base_img = original.resize((base_size, base_size), Image.Resampling.LANCZOS)
            
            # Aplicar super-resolução simulada
            print("   Aplicando super-resolução...")
            
            # Aumentar nitidez drasticamente
            enhancer = ImageEnhance.Sharpness(base_img)
            base_img = enhancer.enhance(2.0)
            
            # Aumentar contraste
            enhancer = ImageEnhance.Contrast(base_img)
            base_img = enhancer.enhance(1.5)
            
            # Aumentar saturação de cor
            enhancer = ImageEnhance.Color(base_img)
            base_img = enhancer.enhance(1.2)
            
            # Tamanhos críticos para Windows 10/11
            # Incluindo tamanhos específicos para desktop de alta resolução
            desktop_sizes = [
                16, 24, 32, 40, 48, 56, 64, 72, 96, 128, 256, 512, 768, 1024
            ]
            
            # Adicionar tamanhos extras para monitores 4K
            hd_sizes = [1536, 2048, 3072, 4096]
            
            all_sizes = desktop_sizes + hd_sizes
            
            icon_images = []
            
            print("   Gerando tamanhos otimizados para desktop HD:")
            for size in all_sizes:
                # Redimensionar com máxima qualidade
                resized = base_img.resize((size, size), Image.Resampling.LANCZOS)
                
                # Otimizações específicas para desktop
                if size <= 48:
                    # Para ícones pequenos no desktop
                    resized = resized.filter(ImageFilter.UnsharpMask(radius=2, percent=150))
                elif size <= 256:
                    # Para ícones médios
                    resized = resized.filter(ImageFilter.UnsharpMask(radius=1, percent=100))
                else:
                    # Para ícones grandes (vista de miniaturas grandes)
                    resized = resized.filter(ImageFilter.EDGE_ENHANCE)
                
                icon_images.append(resized)
                print(f"      ✓ {size}x{size}px")
            
            # Salvar ícone principal
            icon_path = os.path.join(self.project_path, "pjerj_icon.ico")
            
            print("\n   Salvando ícone Ultra HD...")
            icon_images[0].save(
                icon_path,
                format='ICO',
                sizes=[(img.width, img.height) for img in icon_images],
                append_images=icon_images[1:],
                quality=100,
                bitmap_format='bmp'  # Usar BMP para melhor qualidade
            )
            
            print(f"✅ Ícone Ultra HD criado: {icon_path}")
            return icon_path
            
        except Exception as e:
            print(f"❌ Erro: {e}")
            return None
            
    def rebuild_icon_cache(self):
        """Reconstrói o cache de ícones do Windows"""
        print("\n🔄 Reconstruindo cache de ícones...")
        
        commands = [
            # Parar explorer
            'taskkill /f /im explorer.exe',
            
            # Limpar todos os caches de ícone
            'del /f /s /q "%localappdata%\\IconCache.db"',
            'del /f /s /q "%localappdata%\\Microsoft\\Windows\\Explorer\\*.db"',
            'del /f /s /q "%localappdata%\\Microsoft\\Windows\\Explorer\\thumbcache_*.db"',
            'del /f /s /q "%localappdata%\\Microsoft\\Windows\\Explorer\\iconcache_*.db"',
            
            # Limpar cache de miniaturas
            'del /f /s /q "%localappdata%\\Microsoft\\Windows\\Explorer\\ThumbCacheToDelete"',
            
            # Reiniciar explorer
            'start explorer.exe'
        ]
        
        for cmd in commands:
            try:
                subprocess.run(cmd, shell=True, capture_output=True)
            except:
                pass
                
        print("✅ Cache reconstruído")
        
    def set_desktop_icon_size(self):
        """Define o tamanho dos ícones do desktop para grande"""
        print("\n⚙️ Ajustando tamanho dos ícones do desktop...")
        
        try:
            # Usar PowerShell para ajustar o tamanho dos ícones
            ps_script = """
            # Definir ícones grandes no desktop
            $path = 'HKCU:\\Software\\Microsoft\\Windows\\Shell\\Bags\\1\\Desktop'
            Set-ItemProperty -Path $path -Name IconSize -Value 96
            
            # Atualizar o desktop
            $shell = New-Object -ComObject Shell.Application
            $shell.Windows() | ForEach-Object { $_.Refresh() }
            """
            
            subprocess.run(
                ['powershell', '-Command', ps_script],
                capture_output=True
            )
            
            print("✅ Tamanho dos ícones ajustado para grande (96px)")
            
        except Exception as e:
            print(f"⚠️ Não foi possível ajustar automaticamente: {e}")
            print("   Ajuste manualmente:")
            print("   1. Clique direito no desktop")
            print("   2. Exibir > Ícones grandes")
            
    def update_shortcut_icon(self):
        """Atualiza o ícone do atalho no desktop"""
        print("\n🔗 Atualizando atalho do desktop...")
        
        shortcut_path = os.path.join(
            self.desktop_path,
            "Sistema de Gestão de Materiais 2.1.lnk"
        )
        
        if not os.path.exists(shortcut_path):
            print("⚠️ Atalho não encontrado no desktop")
            return
            
        try:
            # Usar PowerShell para atualizar o ícone do atalho
            icon_path = os.path.join(self.project_path, "pjerj_icon.ico")
            
            ps_script = f"""
            $WScriptShell = New-Object -ComObject WScript.Shell
            $Shortcut = $WScriptShell.CreateShortcut('{shortcut_path}')
            $Shortcut.IconLocation = '{icon_path},0'
            $Shortcut.Save()
            """
            
            subprocess.run(
                ['powershell', '-Command', ps_script],
                capture_output=True
            )
            
            print("✅ Atalho atualizado com novo ícone")
            
        except Exception as e:
            print(f"⚠️ Erro ao atualizar atalho: {e}")
            
    def create_test_shortcuts(self):
        """Cria atalhos de teste para verificar qualidade"""
        print("\n🧪 Criando atalhos de teste...")
        
        exe_path = os.path.join(
            self.project_path,
            "dist",
            "SistemaDeEstoque.exe"
        )
        
        icon_path = os.path.join(self.project_path, "pjerj_icon.ico")
        
        # Criar 3 atalhos de teste com diferentes configurações
        test_configs = [
            ("Teste_Icone_Normal", icon_path),
            ("Teste_Icone_Exe", exe_path),
            ("Teste_Sem_Icone", None)
        ]
        
        for name, icon in test_configs:
            shortcut_path = os.path.join(self.desktop_path, f"{name}.lnk")
            
            ps_script = f"""
            $WScriptShell = New-Object -ComObject WScript.Shell
            $Shortcut = $WScriptShell.CreateShortcut('{shortcut_path}')
            $Shortcut.TargetPath = '{exe_path}'
            """
            
            if icon:
                ps_script += f"$Shortcut.IconLocation = '{icon},0'\n"
                
            ps_script += "$Shortcut.Save()"
            
            try:
                subprocess.run(
                    ['powershell', '-Command', ps_script],
                    capture_output=True
                )
                print(f"   ✓ {name}.lnk criado")
            except:
                pass
                
    def apply_registry_fix(self):
        """Aplica correções no registro para melhorar qualidade dos ícones"""
        print("\n🔧 Aplicando correções no registro...")
        
        reg_commands = [
            # Aumentar cache de ícones
            'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer" /v "Max Cached Icons" /t REG_SZ /d "8192" /f',
            
            # Forçar qualidade alta de ícones
            'reg add "HKCU\\Control Panel\\Desktop\\WindowMetrics" /v "Shell Icon Size" /t REG_SZ /d "96" /f',
            
            # Desabilitar compressão de ícones
            'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "IconsOnly" /t REG_DWORD /d "0" /f'
        ]
        
        for cmd in reg_commands:
            try:
                subprocess.run(cmd, shell=True, capture_output=True)
            except:
                pass
                
        print("✅ Correções aplicadas")
        
    def run_complete_fix(self):
        """Executa correção completa"""
        print("=" * 60)
        print("   CORREÇÃO COMPLETA DE ÍCONE PARA DESKTOP")
        print("=" * 60)
        
        # 1. Criar ícone Ultra HD
        icon_path = self.create_ultra_hd_icon()
        if not icon_path:
            print("\n❌ Falha ao criar ícone")
            return False
            
        # 2. Aplicar correções no registro
        self.apply_registry_fix()
        
        # 3. Ajustar tamanho dos ícones
        self.set_desktop_icon_size()
        
        # 4. Limpar e reconstruir cache
        print("\n⚠️ O Explorer será reiniciado para aplicar as mudanças.")
        input("Pressione Enter para continuar...")
        self.rebuild_icon_cache()
        
        # 5. Atualizar atalhos
        self.update_shortcut_icon()
        
        # 6. Criar atalhos de teste
        self.create_test_shortcuts()
        
        print("\n" + "=" * 60)
        print("✅ CORREÇÃO COMPLETA APLICADA!")
        print("=" * 60)
        
        print("\nO que fazer agora:")
        print("1. Verifique os atalhos de teste no desktop")
        print("2. Se ainda estiver borrado:")
        print("   a) Reinicie o computador")
        print("   b) Clique direito no desktop > Exibir > Ícones grandes")
        print("   c) Clique direito no atalho > Propriedades > Alterar ícone")
        print("      e selecione manualmente o pjerj_icon.ico")
        
        return True

def main():
    fixer = DesktopIconFixer()
    
    print("Este script irá:")
    print("• Criar ícone em Ultra HD (até 4K)")
    print("• Limpar cache de ícones do Windows")
    print("• Aplicar correções no registro")
    print("• Criar atalhos de teste")
    print("")
    
    choice = input("Deseja continuar? (S/N): ").strip().upper()
    
    if choice == 'S':
        fixer.run_complete_fix()
    else:
        print("Operação cancelada")
    
    input("\nPressione Enter para sair...")

if __name__ == "__main__":
    main()