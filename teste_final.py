# teste_final.py
print("🔧 Testando configuração do banco...")

try:
    # Testar ip_config
    from ip_config import get_server_ip
    server_ip = get_server_ip()
    print(f"📍 Server IP: {server_ip}")
    
    # Testar database_config  
    from database_config import engine, Base
    print(f"🔗 Engine URL: {engine.url}")
    
    # Importar todos os models
    from banco_de_dados import (
        Usuario, PDFArquivo, Material, Estoque, 
        EntradaProduto, Fornecedor, Tecnico, 
        Requisicao, Devolucao, MovimentacaoEstoque
    )
    print(f"📋 Models importados: {len(Base.metadata.tables)} tabelas")
    print(f"📋 Tabelas: {list(Base.metadata.tables.keys())}")
    
    # Testar conexão
    with engine.connect() as conn:
        print("✅ Conexão estabelecida!")
    
    # Criar tabelas
    print("🔧 Criando tabelas...")
    Base.metadata.create_all(engine)
    
    # Verificar resultado
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print(f"🎉 Tabelas criadas: {tables}")
    
    if len(tables) >= 10:
        print("✅ SUCESSO! Todas as tabelas foram criadas!")
    else:
        print("⚠️ Algumas tabelas podem não ter sido criadas.")
        
except Exception as e:
    print(f"❌ Erro: {e}")
    import traceback
    traceback.print_exc()