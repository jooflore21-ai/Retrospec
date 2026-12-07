"""Gera usuarios, catalogo e reproducoes de 2026 (dados sinteticos, semente fixa).
Uso: python gerar_dados.py [--por-usuario 130]
Minimos da banca: 30 usuarios, 300 musicas, 500 reproducoes. Aqui: 30, 300 e ~4000.
"""
import argparse
import random
from datetime import datetime, timedelta

from config import ANO, conectar
from repositorio import Repositorio, agora_utc

ARTISTAS = [
    ("Djavan", "MPB"), ("Marisa Monte", "MPB"), ("Caetano Veloso", "MPB"), ("Gilberto Gil", "MPB"),
    ("Milton Nascimento", "MPB"), ("Elis Regina", "MPB"), ("Legiao Urbana", "Rock"),
    ("Titas", "Rock"), ("Paralamas do Sucesso", "Rock"), ("Skank", "Rock"),
    ("Charlie Brown Jr.", "Rock"), ("Capital Inicial", "Rock"), ("Jorge e Mateus", "Sertanejo"),
    ("Gusttavo Lima", "Sertanejo"), ("Marilia Mendonca", "Sertanejo"), ("Henrique e Juliano", "Sertanejo"),
    ("Zeze Di Camargo e Luciano", "Sertanejo"), ("Ana Castela", "Sertanejo"), ("Anitta", "Pop"),
    ("Ivete Sangalo", "Pop"), ("Luisa Sonza", "Pop"), ("Pabllo Vittar", "Pop"), ("Racionais MC's", "Rap"),
    ("Emicida", "Rap"), ("Criolo", "Rap"), ("Matue", "Trap"), ("Alceu Valenca", "Forro"),
    ("Luiz Gonzaga", "Forro"), ("Jorge Ben Jor", "Samba"), ("Zeca Pagodinho", "Samba"),
]
PALAVRAS_A = ["Noite", "Verao", "Estrada", "Coracao", "Saudade", "Chuva", "Cidade", "Sol", "Mar", "Vento",
              "Fogo", "Lua", "Caminho", "Sonho", "Festa", "Rua", "Ceu", "Tempo", "Amor", "Segredo"]
PALAVRAS_B = ["Perdida", "Eterna", "de Domingo", "sem Fim", "Azul", "do Sul", "Distante", "Acesa",
              "Madrugada", "de Janeiro", "Selvagem", "Calma", "de Outono", "Dourada", "do Interior"]
NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fabio", "Gabi", "Hugo", "Iara", "Joao", "Karen", "Lucas",
         "Marina", "Nicolas", "Olivia", "Pedro", "Quenia", "Rafael", "Sofia", "Thiago", "Ursula", "Vitor",
         "Wesley", "Xuxa", "Yara", "Zeca", "Alice", "Beto", "Clara", "Davi"]
CIDADES = ["Chapeco", "Maravilha", "Xanxere", "Pinhalzinho", "Sao Miguel do Oeste", "Concordia"]


def montar_catalogo(rng):
    musicas, usados = [], set()
    n = 0
    for artista, genero in ARTISTAS:
        for _ in range(10):
            while True:
                titulo = f"{rng.choice(PALAVRAS_A)} {rng.choice(PALAVRAS_B)}"
                if titulo not in usados:
                    usados.add(titulo)
                    break
            n += 1
            musicas.append(dict(musica_id=f"m{n:03d}", titulo=titulo, artista=artista,
                                genero=genero, duracao_seg=rng.randint(150, 330)))
    return musicas


def instante_aleatorio(rng, agora, ultimos_dias=None):
    if ultimos_dias:
        inicio = agora - timedelta(days=ultimos_dias)
    else:
        inicio = datetime(ANO, 1, 1)
    seg = int((agora - inicio).total_seconds())
    return (inicio + timedelta(seconds=rng.randint(0, seg))).replace(microsecond=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--por-usuario", type=int, default=130)
    args = ap.parse_args()

    rng = random.Random(42)
    cluster, session = conectar()
    repo = Repositorio(session)
    for t in ("usuarios", "musicas", "reproducoes_por_usuario", "contagem_musicas_por_usuario",
              "contagem_artistas_por_usuario", "reproducoes_por_musica_dia"):
        session.execute(f"TRUNCATE {t}")

    agora = agora_utc()
    catalogo = montar_catalogo(rng)
    for m in catalogo:
        repo.cadastrar_musica(m["musica_id"], m["titulo"], m["artista"], m["genero"], m["duracao_seg"])
    por_artista = {}
    for m in catalogo:
        por_artista.setdefault(m["artista"], []).append(m)
    artistas = list(por_artista)

    usuarios = []
    for i, nome in enumerate(NOMES, start=1):
        uid = f"u{i:03d}"
        repo.cadastrar_usuario(uid, f"{nome} Silva", f"{nome.lower()}@exemplo.com",
                               rng.choice(CIDADES), datetime(ANO - 1, rng.randint(1, 12), rng.randint(1, 28)))
        usuarios.append(uid)

    total = 0
    for idx, uid in enumerate(usuarios):
        favoritos = rng.sample(artistas, 3)
        estrela = idx < 3  # u001..u003 tem mais historico, inclusive em dezembro, para a demo
        n = args.por_usuario * (3 if estrela else 1)
        eventos = []
        for _ in range(n):
            recente = rng.random() < 0.25
            eventos.append(instante_aleatorio(rng, agora, 14 if recente else None))
        if estrela:
            eventos += [instante_aleatorio(rng, agora, 25) for _ in range(60)]
        for t in sorted(eventos):
            if rng.random() < 0.6:
                art = rng.choices(favoritos, weights=[50, 30, 20])[0]
            else:
                art = rng.choice(artistas)
            lista = por_artista[art]
            m = rng.choices(lista, weights=[len(lista) - i for i in range(len(lista))])[0]
            seg = int(m["duracao_seg"] * rng.uniform(0.4, 1.0))
            musica = type("M", (), m)  # objeto simples com atributos
            repo.registrar_reproducao(uid, musica, t, seg)
            total += 1
        print(f"{uid}: {len(eventos)} reproducoes")

    print(f"\nOK: {len(usuarios)} usuarios, {len(catalogo)} musicas, {total} reproducoes.")
    cluster.shutdown()


if __name__ == "__main__":
    main()
