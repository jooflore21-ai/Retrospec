"""RF06: simula um dia de uso, registrando reproducoes continuamente.
Uso: python simulador.py [--por-segundo 5] [--duracao 0]   (duracao 0 = ate Ctrl+C)
"""
import argparse
import random
import time

from config import conectar
from repositorio import Repositorio, agora_utc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--por-segundo", type=float, default=5)
    ap.add_argument("--duracao", type=int, default=0)
    args = ap.parse_args()

    cluster, session = conectar()
    repo = Repositorio(session)
    usuarios = [u.usuario_id for u in repo.listar_usuarios()]
    musicas = repo.listar_musicas()
    inicio, n = time.time(), 0
    print("Simulando... Ctrl+C para parar.")
    try:
        while not args.duracao or time.time() - inicio < args.duracao:
            uid, m = random.choice(usuarios), random.choice(musicas)
            seg = int(m.duracao_seg * random.uniform(0.4, 1.0))
            repo.registrar_reproducao(uid, m, agora_utc(), seg)
            n += 1
            print(f"[{n}] {uid} ouviu '{m.titulo}' - {m.artista}")
            time.sleep(1.0 / args.por_segundo)
    except KeyboardInterrupt:
        pass
    print(f"\n{n} reproducoes registradas.")
    cluster.shutdown()


if __name__ == "__main__":
    main()
