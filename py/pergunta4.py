"""Pergunta 4 da banca: listar usuarios que ouviram um artista.
1) tenta na tabela de historico -> o Cassandra recusa
2) cria usuarios_por_artista, preenche (sem ALLOW FILTERING) e consulta
Uso: python pergunta4.py "Djavan"
"""
import sys

from cassandra import InvalidRequest

from config import ANO, conectar


def main():
    artista = sys.argv[1] if len(sys.argv) > 1 else "Djavan"
    cluster, session = conectar()

    print(f"1) SELECT usuario_id FROM reproducoes_por_usuario WHERE artista = '{artista}';")
    try:
        session.execute("SELECT usuario_id FROM reproducoes_por_usuario WHERE artista = %s", (artista,))
        print("   (inesperado: funcionou)")
    except InvalidRequest as e:
        print(f"   Cassandra responde: InvalidRequest -> {e}\n")

    print("2) Criando a tabela que responde a essa pergunta...")
    session.execute("""CREATE TABLE IF NOT EXISTS usuarios_por_artista (
        artista text, usuario_id text, PRIMARY KEY ((artista), usuario_id))""")
    ins = session.prepare("INSERT INTO usuarios_por_artista (artista, usuario_id) VALUES (?, ?)")
    sel_art = session.prepare("SELECT artista FROM contagem_artistas_por_usuario WHERE usuario_id = ? AND ano = ?")
    n = 0
    for u in session.execute("SELECT usuario_id FROM usuarios"):
        for r in session.execute(sel_art, (u.usuario_id, ANO)):
            session.execute(ins, (r.artista, u.usuario_id))
            n += 1
    print(f"   Preenchida com {n} pares (artista, usuario) a partir dos contadores.\n")

    print(f"3) SELECT usuario_id FROM usuarios_por_artista WHERE artista = '{artista}';")
    for r in session.execute("SELECT usuario_id FROM usuarios_por_artista WHERE artista = %s", (artista,)):
        print("  ", r.usuario_id)
    cluster.shutdown()


if __name__ == "__main__":
    main()
