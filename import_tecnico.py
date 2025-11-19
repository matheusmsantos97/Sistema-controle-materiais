import pandas as pd
from banco_de_dados import Tecnico
from database_config import session_scope

# Ler o arquivo CSV baixado do Google Sheets
df = pd.read_csv('tecnicos.csv')

# Usando o context manager session_scope
with session_scope() as session:
    try:
        # Adicionar os dados ao banco de dados PostgreSQL
        for _, row in df.iterrows():
            # Converter a matrícula para string
            matricula = str(row['Matricula']).strip()

            # Verificar se a matrícula já existe
            existe_tecnico = session.query(Tecnico).filter_by(matricula=matricula).first()
            if existe_tecnico:
                print(f"Matrícula {matricula} já existe: {existe_tecnico.nome}")
                continue  # Ignorar e continuar com o próximo registro

            # Verificar se o telefone está vazio ou NaN
            telefone = row['Telefone'] if pd.notna(row['Telefone']) else 'Telefone não informado'

            # Remover o .0 no caso de telefone ser um número flutuante
            if isinstance(telefone, float):
                telefone = str(int(telefone))

            # Criar o objeto Tecnico
            tecnico = Tecnico(nome=row['Nome'], matricula=matricula, telefone=telefone)

            # Adicionar ao banco de dados
            session.add(tecnico)

        # O commit será feito automaticamente se não houver exceções
        print("Técnicos importados para o banco de dados com sucesso.")
    except Exception as e:
        # O rollback será feito automaticamente em caso de exceção
        print(f"Erro ao importar técnicos: {e}")