# check_image_quality.py
"""
Diagnóstico da imagem PNG para identificar problemas
"""

from PIL import Image
import os
import numpy as np

def check_image():
    desktop_path = r"C:\Users\mathe\OneDrive\Área de Trabalho"
    logo_path = os.path.join(desktop_path, "logo-pjerj-preto.png")
    
    print("=" * 60)
    print("DIAGNÓSTICO DA IMAGEM PJERJ")
    print("=" * 60)
    
    if not os.path.exists(logo_path):
        print("❌ Arquivo não encontrado!")
        return
    
    try:
        img = Image.open(logo_path)
        
        print("\n📊 INFORMAÇÕES DA IMAGEM:")
        print(f"• Dimensões: {img.size[0]}x{img.size[1]} pixels")
        print(f"• Modo de cor: {img.mode}")
        print(f"• Formato: {img.format}")
        
        # Verificar qualidade mínima
        min_size = min(img.size)
        print(f"\n🔍 ANÁLISE DE QUALIDADE:")
        
        if min_size < 256:
            print(f"❌ Resolução muito baixa ({min_size}px)")
            print("   Recomendado: mínimo 512x512px")
        elif min_size < 512:
            print(f"⚠️ Resolução baixa ({min_size}px)")
            print("   Recomendado: 512x512px ou maior")
        else:
            print(f"✅ Resolução adequada ({min_size}px)")
        
        # Verificar transparência
        if img.mode == 'RGBA':
            print("✅ Suporta transparência")
        else:
            print("⚠️ Sem canal alpha (transparência)")
        
        # Analisar complexidade
        img_array = np.array(img)
        unique_colors = len(np.unique(img_array.reshape(-1, img_array.shape[2]), axis=0))
        
        print(f"\n🎨 ANÁLISE DE CORES:")
        print(f"• Cores únicas: {unique_colors}")
        
        if unique_colors > 10000:
            print("⚠️ Imagem muito complexa (muitas cores)")
            print("   Pode causar problemas em tamanhos pequenos")
        
        # Verificar contraste
        if img.mode in ('RGB', 'RGBA'):
            gray = img.convert('L')
            pixels = list(gray.getdata())
            min_val = min(pixels)
            max_val = max(pixels)
            contrast = max_val - min_val
            
            print(f"\n⚡ ANÁLISE DE CONTRASTE:")
            print(f"• Faixa de valores: {min_val} - {max_val}")
            print(f"• Contraste: {contrast}")
            
            if contrast < 100:
                print("❌ Contraste muito baixo")
                print("   Ícone pode ficar ilegível")
            elif contrast < 150:
                print("⚠️ Contraste baixo")
            else:
                print("✅ Contraste adequado")
        
        print("\n" + "=" * 60)
        print("RECOMENDAÇÕES:")
        
        if min_size < 512:
            print("\n1. BAIXE UMA IMAGEM DE MAIOR RESOLUÇÃO:")
            print("   • Procure por 'logo pjerj vetor' ou 'logo pjerj alta resolução'")
            print("   • Ou 'logo pjerj SVG' para qualidade máxima")
        
        if unique_colors > 10000:
            print("\n2. SIMPLIFIQUE A IMAGEM:")
            print("   • Use uma versão mais simples do logo")
            print("   • Evite sombras, gradientes ou efeitos")
        
        print("\n3. FORMATOS ALTERNATIVOS RECOMENDADOS:")
        print("   • SVG (vetorial, escala infinita)")
        print("   • PNG com pelo menos 1024x1024px")
        print("   • Logo monocromático (preto e branco)")
        
        # Salvar versão de teste
        print("\n💾 Salvando versões de teste...")
        
        # Versão simplificada
        simple = img.convert('L').convert('RGB')
        simple_path = os.path.join(desktop_path, "logo_pjerj_simplificado.png")
        simple.save(simple_path)
        print(f"   • Versão simplificada: {simple_path}")
        
        # Versão com alto contraste
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Contrast(img)
        high_contrast = enhancer.enhance(2.0)
        contrast_path = os.path.join(desktop_path, "logo_pjerj_alto_contraste.png")
        high_contrast.save(contrast_path)
        print(f"   • Versão alto contraste: {contrast_path}")
        
    except Exception as e:
        print(f"❌ Erro ao analisar: {e}")

if __name__ == "__main__":
    check_image()
    
    print("\n" + "=" * 60)
    print("ONDE ENCONTRAR LOGOS DE MELHOR QUALIDADE:")
    print("\n• Site oficial TJRJ: www.tjrj.jus.br")
    print("• Google Imagens: pesquise 'logo pjerj svg' ou 'logo pjerj vetor'")
    print("• Configure o filtro de tamanho para 'Grande' no Google")
    print("• Procure por 'manual de identidade visual pjerj'")
    
    input("\nPressione Enter para sair...")