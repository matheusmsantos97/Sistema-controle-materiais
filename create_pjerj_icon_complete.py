# create_pjerj_icon_complete.py
"""
Script completo para criar e aplicar o ícone PJERJ no executável
Autor: Sistema PJERJ
Versão: 3.0
"""

from PIL import Image, ImageEnhance, ImageFilter
import os
import shutil
import subprocess
import sys

class PJERJIconCreator:
    def __init__(self):
        self.desktop_path = r"C:\Users\mathe\OneDrive\Área de Trabalho"
        self.project_path = r"C:\Users\mathe\OneDrive\Área de Trabalho\Controle-De-Material-2025-master"
        self.logo_filename = "logo-pjerj-preto.png"
        self.icon_name = "pjerj_icon.ico"
        
    def find_logo(self):
        """Procura o arquivo do logo PJERJ"""
        print("🔍 Procurando logo PJERJ...")
        
        # Lista de possíveis nomes do arquivo
        possible_names = [
            "logo-pjerj-preto.png",
            "logo_pjerj.png", 
            "pjerj.png",
            "logo.png",
            "PJERJ.png"
        ]
        
        for name in possible_names:
            path = os.path.join(self.desktop_path, name)
            if os.path.exists(path):
                print(f"✅ Logo encontrado: {name}")
                return path
                
        print("❌ Logo não encontrado!")
        return None
        
    def create_high_quality_icon(self, logo_path):
        """Cria ícone de alta qualidade com múltiplos tamanhos"""
        print("\n🎨 Criando ícone de alta qualidade...")
        
        try:
            # Carregar imagem original
            original = Image.open(logo_path).convert('RGBA')
            print(f"   Tamanho original: {original.size}")
            
            # Criar base em alta resolução (2048x2048)
            base_size = 2048
            base_img = original.resize((base_size, base_size), Image.Resampling.LANCZOS)
            
            # Aplicar melhorias na imagem base
            print("   Aplicando melhorias de qualidade...")
            
            # Aumentar nitidez
            enhancer = ImageEnhance.Sharpness(base_img)
            base_img = enhancer.enhance(1.2)
            
            # Aumentar contraste
            enhancer = ImageEnhance.Contrast(base_img)
            base_img = enhancer.enhance(1.1)
            
            # Tamanhos necessários para Windows (completo)
            # Incluindo todos os tamanhos que o Windows pode usar
            windows_sizes = [
                16, 20, 24, 32, 40, 48, 64, 80, 96, 128, 256
            ]
            
            # Tamanhos adicionais para alta resolução
            hd_sizes = [512, 768, 1024]
            
            all_sizes = windows_sizes + hd_sizes
            
            icon_images = []
            
            print("   Gerando múltiplos tamanhos:")
            for size in all_sizes:
                print(f"      • {size}x{size}px", end='')
                
                # Redimensionar a partir da base
                resized = base_img.resize((size, size), Image.Resampling.LANCZOS)
                
                # Otimizações específicas por tamanho
                if size <= 32:
                    # Para ícones pequenos, aplicar anti-aliasing e aumentar contraste
                    resized = resized.filter(ImageFilter.SMOOTH)
                    enhancer = ImageEnhance.Contrast(resized)
                    resized = enhancer.enhance(1.3)
                    enhancer = ImageEnhance.Sharpness(resized)
                    resized = enhancer.enhance(1.5)
                    print(" (otimizado para tamanho pequeno)")
                elif size <= 64:
                    # Para ícones médios, leve sharpening
                    enhancer = ImageEnhance.Sharpness(resized)
                    resized = enhancer.enhance(1.2)
                    print(" (sharpening aplicado)")
                else:
                    print(" (alta resolução)")
                
                icon_images.append(resized)
            
            return icon_images
            
        except Exception as e:
            print(f"❌ Erro ao processar imagem: {e}")
            return None
            
    def save_icon(self, icon_images):
        """Salva o ícone em formato ICO"""
        print("\n💾 Salvando ícone...")
        
        try:
            # Caminho principal do ícone
            icon_path = os.path.join(self.project_path, self.icon_name)
            
            # Salvar com todos os tamanhos
            icon_images[0].save(
                icon_path,
                format='ICO',
                sizes=[(img.width, img.height) for img in icon_images],
                append_images=icon_images[1:],
                quality=100,
                optimize=False  # Não otimizar para manter qualidade máxima
            )
            
            print(f"✅ Ícone salvo: {icon_path}")
            
            # Criar cópias com nomes alternativos
            alternative_names = [
                "pjerj_icon_premium.ico",
                "icon.ico"
            ]
            
            for alt_name in alternative_names:
                alt_path = os.path.join(self.project_path, alt_name)
                shutil.copy2(icon_path, alt_path)
                print(f"   • Cópia criada: {alt_name}")
            
            # Backup na área de trabalho
            backup_path = os.path.join(self.desktop_path, self.icon_name)
            shutil.copy2(icon_path, backup_path)
            print(f"   • Backup criado na área de trabalho")
            
            return icon_path
            
        except Exception as e:
            print(f"❌ Erro ao salvar ícone: {e}")
            return None
            
    def update_spec_file(self):
        """Verifica e atualiza o arquivo .spec do PyInstaller se necessário"""
        print("\n📝 Verificando arquivo .spec...")
        
        spec_path = os.path.join(self.project_path, "SistemaDeEstoque.spec")
        
        try:
            with open(spec_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Verificar se já está correto
            if "icon='pjerj_icon.ico'" in content:
                print("✅ Arquivo .spec já está configurado corretamente")
                return
            
            # Atualizar referência ao ícone se necessário
            old_patterns = [
                "icon='pjerj_icon_premium.ico'",
                "icon='icon.ico'",
                "icon=None"
            ]
            
            updated = False
            for pattern in old_patterns:
                if pattern in content:
                    content = content.replace(pattern, "icon='pjerj_icon.ico'")
                    updated = True
                    break
            
            if updated:
                with open(spec_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print("✅ Arquivo .spec atualizado para usar pjerj_icon.ico")
            else:
                print("✅ Arquivo .spec mantido sem alterações")
                
        except Exception as e:
            print(f"❌ Erro ao verificar .spec: {e}")
            
    def update_inno_setup(self):
        """Verifica e atualiza o script do Inno Setup se necessário"""
        print("\n📦 Verificando script Inno Setup...")
        
        iss_path = os.path.join(self.project_path, "Instalador.iss")
        
        if not os.path.exists(iss_path):
            print("⚠️ Arquivo Instalador.iss não encontrado")
            return
            
        try:
            with open(iss_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Verificar se precisa atualizar
            needs_update = False
            
            # Atualizar SetupIconFile se necessário
            if 'SetupIconFile={#MyAppDir}\\pjerj_icon_premium.ico' in content:
                content = content.replace(
                    'SetupIconFile={#MyAppDir}\\pjerj_icon_premium.ico',
                    'SetupIconFile={#MyAppDir}\\pjerj_icon.ico'
                )
                needs_update = True
            
            # Atualizar IconFilename se necessário
            if 'IconFilename: "{app}\\pjerj_icon_premium.ico"' in content:
                content = content.replace(
                    'IconFilename: "{app}\\pjerj_icon_premium.ico"',
                    'IconFilename: "{app}\\pjerj_icon.ico"'
                )
                needs_update = True
            
            # Atualizar Source do ícone se necessário
            if 'Source: "{#MyAppDir}\\pjerj_icon_premium.ico"' in content:
                content = content.replace(
                    'Source: "{#MyAppDir}\\pjerj_icon_premium.ico"',
                    'Source: "{#MyAppDir}\\pjerj_icon.ico"'
                )
                needs_update = True
            
            if needs_update:
                with open(iss_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print("✅ Script Inno Setup atualizado para usar pjerj_icon.ico")
            else:
                print("✅ Script Inno Setup já está configurado corretamente")
            
        except Exception as e:
            print(f"❌ Erro ao verificar Inno Setup: {e}")
            
    def compile_executable(self):
        """Compila o executável com PyInstaller"""
        print("\n🔨 Compilando executável...")
        
        spec_file = os.path.join(self.project_path, "SistemaDeEstoque.spec")
        
        if not os.path.exists(spec_file):
            print("❌ Arquivo .spec não encontrado")
            return False
            
        try:
            # Limpar builds anteriores
            dist_path = os.path.join(self.project_path, "dist")
            build_path = os.path.join(self.project_path, "build")
            
            if os.path.exists(dist_path):
                shutil.rmtree(dist_path)
                print("   • Pasta dist limpa")
                
            if os.path.exists(build_path):
                shutil.rmtree(build_path)
                print("   • Pasta build limpa")
            
            # Compilar com PyInstaller
            print("   • Executando PyInstaller...")
            cmd = f"pyinstaller {spec_file}"
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Executável compilado com sucesso!")
                return True
            else:
                print("❌ Erro na compilação")
                print(result.stderr)
                return False
                
        except Exception as e:
            print(f"❌ Erro ao compilar: {e}")
            return False
            
    def clear_icon_cache(self):
        """Limpa o cache de ícones do Windows"""
        print("\n🧹 Limpando cache de ícones...")
        
        commands = [
            'ie4uinit.exe -show',
            'taskkill /IM explorer.exe /F',
            'del /A /Q "%localappdata%\\IconCache.db"',
            'del /A /F /Q "%localappdata%\\Microsoft\\Windows\\Explorer\\iconcache*"',
            'start explorer.exe'
        ]
        
        print("⚠️ O Windows Explorer será reiniciado!")
        input("Pressione Enter para continuar...")
        
        for cmd in commands:
            try:
                subprocess.run(cmd, shell=True, capture_output=True)
            except:
                pass
                
        print("✅ Cache limpo")
        
    def run(self):
        """Executa o processo completo"""
        print("=" * 60)
        print("      CRIADOR DE ÍCONE PJERJ - VERSÃO COMPLETA")
        print("=" * 60)
        
        # 1. Encontrar logo
        logo_path = self.find_logo()
        if not logo_path:
            print("\n❌ Processo cancelado: logo não encontrado")
            print("Certifique-se de que o arquivo 'logo-pjerj-preto.png'")
            print(f"está na área de trabalho: {self.desktop_path}")
            return False
            
        # 2. Criar ícone
        icon_images = self.create_high_quality_icon(logo_path)
        if not icon_images:
            print("\n❌ Processo cancelado: erro ao criar ícone")
            return False
            
        # 3. Salvar ícone
        icon_path = self.save_icon(icon_images)
        if not icon_path:
            print("\n❌ Processo cancelado: erro ao salvar ícone")
            return False
            
        # 4. Atualizar configurações
        self.update_spec_file()
        self.update_inno_setup()
        
        # 5. Perguntar sobre compilação
        print("\n" + "=" * 60)
        print("ÍCONE CRIADO COM SUCESSO!")
        print("=" * 60)
        
        print("\nDeseja compilar o executável agora? (S/N)")
        choice = input(">>> ").strip().upper()
        
        if choice == 'S':
            if self.compile_executable():
                print("\n✅ PROCESSO COMPLETO!")
                print("\nPróximos passos:")
                print("1. Teste o executável em dist/SistemaDeEstoque.exe")
                print("2. Se o ícone estiver OK, compile o instalador no Inno Setup")
                print("3. Se o ícone estiver borrado, execute a limpeza de cache")
            else:
                print("\n⚠️ Compilação manual necessária:")
                print(f"cd {self.project_path}")
                print("pyinstaller SistemaDeEstoque.spec")
        
        print("\nDeseja limpar o cache de ícones do Windows? (S/N)")
        choice = input(">>> ").strip().upper()
        
        if choice == 'S':
            self.clear_icon_cache()
            
        return True

def main():
    """Função principal"""
    creator = PJERJIconCreator()
    
    try:
        success = creator.run()
        
        if success:
            print("\n🎉 SUCESSO TOTAL!")
        else:
            print("\n⚠️ Processo incompleto")
            
    except KeyboardInterrupt:
        print("\n\n❌ Processo cancelado pelo usuário")
    except Exception as e:
        print(f"\n❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
    
    print("\nPressione Enter para sair...")
    input()

if __name__ == "__main__":
    main()