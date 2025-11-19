import logging
from sqlalchemy import text
from database import engine
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def limpar_todas_tabelas(confirmar=False):
    if not confirmar:
        logging.warning("ATENÇÃO: Esta operação irá deletar todos os dados de várias tabelas importantes.")
        logging.warning("Para confirmar, chame esta função com limpar_todas_tabelas(confirmar=True)")
        return

    logging.info("Iniciando o processo de limpeza de todas as tabelas relevantes...")

    try:
        with engine.begin() as conn:
            # Lista de tabelas para limpar
            tabelas = [
                'devolucoes', 'requisicoes', 'movimentacao_estoque',
                'estoques', 'entradas_produtos', 'materiais',
                 'fornecedores'
            ]

            # Desativa temporariamente as verificações de chave estrangeira
            conn.execute(text("SET CONSTRAINTS ALL DEFERRED"))

            for tabela in tabelas:
                # Conta os registros antes da limpeza
                count_before = conn.execute(text(f"SELECT COUNT(*) FROM {tabela}")).scalar()
                logging.info(f"Número de registros na tabela '{tabela}' antes da limpeza: {count_before}")

                # Deleta todos os registros da tabela
                conn.execute(text(f"DELETE FROM {tabela}"))
                logging.info(f"Todos os registros da tabela '{tabela}' foram deletados.")

                # Reseta a sequência de ID
                conn.execute(text(f"ALTER SEQUENCE {tabela}_id_seq RESTART WITH 1"))
                logging.info(f"Sequência da tabela '{tabela}' foi resetada.")

                # Verifica a quantidade de registros após a limpeza
                count_after = conn.execute(text(f"SELECT COUNT(*) FROM {tabela}")).scalar()
                if count_after == 0:
                    logging.info(f"A tabela '{tabela}' foi limpa com sucesso.")
                else:
                    logging.warning(f"A tabela '{tabela}' ainda contém {count_after} registros.")

            # Reativa as verificações de chave estrangeira
            conn.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))

    except Exception as e:
        logging.error(f"Erro ao limpar as tabelas: {str(e)}")
        raise

    logging.info("Processo de limpeza de todas as tabelas concluído.")


if __name__ == "__main__":
    print("Este script irá limpar todos os dados de várias tabelas importantes do banco de dados.")
    print(
        "Isso inclui: materiais, entradas_produtos, estoques, movimentacao_estoque, requisicoes, devolucoes, tecnicos, usuarios e fornecedores.")
    confirmacao = input("Digite 'SIM' para confirmar a operação: ")
    if confirmacao.upper() == 'SIM':
        limpar_todas_tabelas(confirmar=True)
    else:
        print("Operação cancelada.")

    print("Processo finalizado. Pressione Enter para sair.")
    input()