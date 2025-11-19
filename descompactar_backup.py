import gzip
import shutil
import os

def descompactar(arquivo_gz):
    """Descompacta arquivo .gz para .sql"""
    
    # Verifica se arquivo existe
    if not os.path.exists(arquivo_gz):
        print(f"✗ Erro: Arquivo '{arquivo_gz}' não encontrado!")
        return False
    
    # Verifica extensão
    if not arquivo_gz.endswith('.gz'):
        print("✗ Erro: Arquivo deve ter extensão .gz")
        return False
    
    # Nome do arquivo de saída (remove .gz)
    arquivo_sql = arquivo_gz[:-3]
    
    print("="*60)
    print("DESCOMPACTANDO BACKUP")
    print("="*60)
    print(f"Arquivo de entrada: {arquivo_gz}")
    print(f"Tamanho compactado: {os.path.getsize(arquivo_gz):,} bytes")
    print(f"\nDescompactando para: {arquivo_sql}")
    print("Aguarde...")
    
    try:
        with gzip.open(arquivo_gz, 'rb') as f_in:
            with open(arquivo_sql, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        
        tamanho_final = os.path.getsize(arquivo_sql)
        print(f"\n✓ Arquivo descompactado com sucesso!")
        print(f"Tamanho descompactado: {tamanho_final:,} bytes ({tamanho_final / 1024 / 1024:.2f} MB)")
        print(f"\nArquivo disponível em:")
        print(f"  {os.path.abspath(arquivo_sql)}")
        print("="*60)
        return True
        
    except Exception as e:
        print(f"\n✗ Erro ao descompactar: {e}")
        print("="*60)
        return False

if __name__ == "__main__":
    print("="*60)
    print("DESCOMPACTAR BACKUP .SQL.GZ")
    print("="*60)
    print()
    
    # Pede o nome do arquivo
    arquivo = input("Digite o nome do arquivo .sql.gz (ou arraste aqui): ").strip()
    
    # Remove aspas se o usuário arrastou o arquivo
    arquivo = arquivo.replace('"', '').replace("'", '')
    
    print()
    
    if arquivo:
        descompactar(arquivo)
    else:
        print("✗ Nenhum arquivo foi informado!")
    
    print()
    input("Pressione ENTER para sair...")