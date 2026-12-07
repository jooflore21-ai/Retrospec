"""Mostra no terminal a retrospectiva (RF04) e as ultimas musicas (RF03) de um usuario.
Uso: python retrospectiva_cli.py u001 [--mes 2026-12] [--ultimas 20]
"""
import argparse

from config import ANO, conectar
from repositorio import Repositorio, agora_utc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("usuario")
    ap.add_argument("--mes", default=agora_utc().strftime("%Y-%m"))
    ap.add_argument("--ultimas", type=int, default=20)
    a = ap.parse_args()

    cluster, session = conectar()
    repo = Repositorio(session)

    print(f"\n== Ultimas {a.ultimas} musicas de {a.usuario} em {a.mes} ==")
    for r in repo.ultimas_do_mes(a.usuario, a.mes, a.ultimas):
        print(f"{r.tocada_em:%d/%m %H:%M}  {r.titulo} - {r.artista}")

    ret = repo.retrospectiva(a.usuario, ANO)
    print(f"\n== Retrospectiva {ANO} de {a.usuario} ==")
    print("Top 5 musicas:")
    for i, m in enumerate(ret["top_musicas"], 1):
        print(f"  {i}. {m['titulo']} - {m['artista']} ({m['vezes']}x)")
    print("Top 5 artistas:")
    for i, m in enumerate(ret["top_artistas"], 1):
        print(f"  {i}. {m['artista']} ({m['vezes']}x, {m['minutos']} min)")
    print(f"Total ouvido: {ret['minutos_totais']} minutos")
    cluster.shutdown()


if __name__ == "__main__":
    main()
