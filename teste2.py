from sqlalchemy import text

from banco_de_dados import engine


def reset_sequence():
    with engine.connect() as conn:
        conn.execute(text("SELECT setval('materiais_id_seq', (SELECT MAX(id) FROM materiais))"))
        conn.commit()

# Chame esta função após inserir todos os materiais
reset_sequence()