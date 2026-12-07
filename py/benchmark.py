"""RNF05: tempo medio de uma gravacao (RF02) e de uma consulta de retrospectiva (RF04).
Uso: python benchmark.py [--n 500]
"""
import argparse
import random
import statistics
import time
from pathlib import Path

from config import ANO, conectar
from repositorio import Repositorio, agora_utc


def resumo(nome, tempos_ms):
    tempos_ms = sorted(tempos_ms)
    p95 = tempos_ms[int(len(tempos_ms) * 0.95) - 1]
    return (nome, len(tempos_ms), statistics.mean(tempos_ms), statistics.median(tempos_ms), p95, max(tempos_ms))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=500)
    args = ap.parse_args()

    cluster, session = conectar()
    repo = Repositorio(session)
    usuarios = [u.usuario_id for u in repo.listar_usuarios()]
    musicas = repo.listar_musicas()

    for _ in range(20):  # aquecimento (JIT do Cassandra e cache de prepared)
        repo.registrar_reproducao(usuarios[0], musicas[0], agora_utc(), 100)
        repo.retrospectiva(usuarios[0], ANO)

    gravacoes, consultas = [], []
    for _ in range(args.n):
        m = random.choice(musicas)
        t0 = time.perf_counter()
        repo.registrar_reproducao(random.choice(usuarios), m, agora_utc(), 120)
        gravacoes.append((time.perf_counter() - t0) * 1000)
    for _ in range(args.n):
        t0 = time.perf_counter()
        repo.retrospectiva(random.choice(usuarios), ANO)
        consultas.append((time.perf_counter() - t0) * 1000)

    linhas = [resumo("Gravacao de reproducao (RF02)", gravacoes),
              resumo("Consulta de retrospectiva (RF04)", consultas)]
    md = ["| Operacao | Amostras | Media (ms) | Mediana (ms) | P95 (ms) | Max (ms) |", "|---|---|---|---|---|---|"]
    for nome, n, media, med, p95, mx in linhas:
        md.append(f"| {nome} | {n} | {media:.2f} | {med:.2f} | {p95:.2f} | {mx:.2f} |")
    texto = "\n".join(md)
    print(texto)
    Path("../resultados_benchmark.md").write_text(texto + "\n", encoding="utf-8")
    cluster.shutdown()


if __name__ == "__main__":
    main()
