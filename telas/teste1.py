from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database_config import Base, DATABASE_URL
from banco_de_dados import Usuario

engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()

usuario = session.query(Usuario).filter(Usuario.username.ilike('Matheus')).first()
if usuario:
    print(f"Usuário encontrado: {usuario.nome}, {usuario.username}")
else:
    print("Usuário 'Matheus' não encontrado no banco de dados.")