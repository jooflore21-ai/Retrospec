"""Teste rapido de ponta a ponta. Rode apos aplicar o schema (e antes ou depois do seed)."""
import time

from config import conectar
from repositorio import Repositorio, agora_utc


def main():
    cluster, session = conectar()
    repo = Repositorio(session)
    sfx = str(int(time.time()))
    uid, mid = "u_teste" + sfx, "m_teste" + sfx
    repo.cadastrar_usuario(uid, "Teste", "t@t.com", "Chapeco", agora_utc())
    repo.cadastrar_musica(mid, "Musica Teste", "Artista Teste", "Teste", 200)
    m = repo.obter_musica(mid)
    agora = agora_utc()
    for _ in range(3):
        repo.registrar_reproducao(uid, m, agora, 120)
    ult = repo.ultimas_do_mes(uid, agora.strftime("%Y-%m"), 30)
    ret = repo.retrospectiva(uid, agora.year)
    dias = repo.tocadas_por_dia(mid, agora.date(), agora.date())
    assert len(ult) >= 1, "historico vazio"
    assert ret["top_musicas"][0]["vezes"] == 3, ret
    assert ret["minutos_totais"] == 6.0, ret
    assert dias[0][1] == 3, dias
    print("SMOKE TEST OK", ret, dias)
    # contadores nao sao apagados (counter deletado nao pode ser reutilizado); ids unicos evitam conflito
    session.execute("DELETE FROM usuarios WHERE usuario_id = %s", (uid,))
    session.execute("DELETE FROM musicas WHERE musica_id = %s", (mid,))
    session.execute("DELETE FROM reproducoes_por_usuario WHERE usuario_id = %s AND ano_mes = %s",
                    (uid, agora.strftime("%Y-%m")))
    cluster.shutdown()


if __name__ == "__main__":
    main()
