import pandas as pd
from sqlalchemy import func
from banco_de_dados import Material
from database_config import session_scope, Session

df = pd.read_csv('MateriaisDetel1.csv')

def get_next_id(session):
    max_id = session.query(func.max(Material.id)).scalar()
    return (max_id or 0) + 1

with session_scope() as session:
    try:
        for _, row in df.iterrows():
            next_id = get_next_id(session)
            codigo = f"MAT{next_id:04d}"

            material = Material(
                id=next_id,
                nome=row['Nome'],
                tipo=row['Tipo'],
                descricao='',
                codigo=codigo,
                unidade_medida=row['Unidade de Medida'] if pd.notna(row['Unidade de Medida']) else 'Unidade'
            )
            session.add(material)

        print("Materiais importados para o banco de dados com sucesso.")
    except Exception as e:
        print(f"Erro ao importar materiais: {e}")
        raise  # Re-lança a exceção para que o rollback seja feito