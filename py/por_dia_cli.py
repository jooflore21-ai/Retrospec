"""RF05 no terminal: quantas vezes a musica tocou por dia nos ultimos N dias.
Uso: python por_dia_cli.py m001 [--dias 7]
"""
import argparse
from datetime import timedelta

from config import conectar
from repositorio import Repositorio, agora_utc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("musica")
    ap.add_argument("--dias", type=int, default=7)
    a = ap.parse_args()
    if a.dias < 1:
        ap.error("--dias deve ser >= 1")
    cluster, session = conectar()
    repo = Repositorio(session)
    hoje = agora_utc().date()
    m = repo.obter_musica(a.musica)
    if m is None:
        raise SystemExit(f"Musica {a.musica} nao encontrada.")
    print(f"\n{m.titulo} - {m.artista}")
    for dia, vezes in repo.tocadas_por_dia(a.musica, hoje - timedelta(days=a.dias - 1), hoje):
        print(f"  {dia:%d/%m}  {'#' * vezes} {vezes}")
    cluster.shutdown()


if __name__ == "__main__":
    main()
