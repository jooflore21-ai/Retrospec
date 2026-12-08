"""Camada de acesso ao Cassandra: RF01 a RF05.
Todas as consultas sao prepared statements e nenhuma usa ALLOW FILTERING.
"""
from collections import defaultdict, deque
from datetime import date, datetime, timedelta, timezone
from threading import Lock

from cassandra.query import BatchStatement, BatchType


class Repositorio:
    def __init__(self, session):
        self.s = session
        # Ultimos instantes gravados por usuario: evita duas reproducoes na mesma chave primaria
        # (usuario_id, ano_mes, tocada_em), que o Cassandra trataria como sobrescrita (upsert).
        self._recentes = defaultdict(lambda: deque(maxlen=512))
        self._lock_recentes = Lock()
        p = session.prepare
        # RF01
        self.ins_usuario = p("INSERT INTO usuarios (usuario_id, nome, email, cidade, criado_em) VALUES (?, ?, ?, ?, ?)")
        self.ins_musica = p("INSERT INTO musicas (musica_id, titulo, artista, genero, duracao_seg) VALUES (?, ?, ?, ?, ?)")
        self.sel_musica = p("SELECT musica_id, titulo, artista, genero, duracao_seg FROM musicas WHERE musica_id = ?")
        self.sel_usuarios = p("SELECT usuario_id, nome FROM usuarios")
        self.sel_musicas = p("SELECT musica_id, titulo, artista, genero, duracao_seg FROM musicas")
        # RF02
        self.ins_historico = p(
            "INSERT INTO reproducoes_por_usuario "
            "(usuario_id, ano_mes, tocada_em, musica_id, titulo, artista, segundos_ouvidos) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)")
        self.upd_cont_musica = p(
            "UPDATE contagem_musicas_por_usuario SET vezes = vezes + 1, segundos = segundos + ? "
            "WHERE usuario_id = ? AND ano = ? AND musica_id = ?")
        self.upd_cont_artista = p(
            "UPDATE contagem_artistas_por_usuario SET vezes = vezes + 1, segundos = segundos + ? "
            "WHERE usuario_id = ? AND ano = ? AND artista = ?")
        self.upd_musica_dia = p(
            "UPDATE reproducoes_por_musica_dia SET vezes = vezes + 1 WHERE musica_id = ? AND dia = ?")
        # RF03
        self.sel_ultimas = p(
            "SELECT tocada_em, musica_id, titulo, artista, segundos_ouvidos "
            "FROM reproducoes_por_usuario WHERE usuario_id = ? AND ano_mes = ? LIMIT ?")
        # RF04
        self.sel_cont_musicas = p(
            "SELECT musica_id, vezes, segundos FROM contagem_musicas_por_usuario WHERE usuario_id = ? AND ano = ?")
        self.sel_cont_artistas = p(
            "SELECT artista, vezes, segundos FROM contagem_artistas_por_usuario WHERE usuario_id = ? AND ano = ?")
        # RF05
        self.sel_dias = p(
            "SELECT dia, vezes FROM reproducoes_por_musica_dia WHERE musica_id = ? AND dia >= ? AND dia <= ?")
        self._cache_musicas = {}

    # ---------- RF01 ----------
    def cadastrar_usuario(self, usuario_id, nome, email, cidade, criado_em):
        self.s.execute(self.ins_usuario, (usuario_id, nome, email, cidade, criado_em))

    def cadastrar_musica(self, musica_id, titulo, artista, genero, duracao_seg):
        self.s.execute(self.ins_musica, (musica_id, titulo, artista, genero, duracao_seg))

    def obter_musica(self, musica_id):
        if musica_id not in self._cache_musicas:
            self._cache_musicas[musica_id] = self.s.execute(self.sel_musica, (musica_id,)).one()
        return self._cache_musicas[musica_id]

    def listar_usuarios(self):
        return list(self.s.execute(self.sel_usuarios))

    def listar_musicas(self):
        return list(self.s.execute(self.sel_musicas))

    # ---------- RF02 ----------
    def _instante_unico(self, usuario_id, tocada_em):
        """Garante tocada_em unico por usuario (precisao de 1 ms, a do tipo timestamp).

        Duas reproducoes do mesmo usuario no mesmo instante teriam a mesma chave e a segunda
        sobrescreveria a primeira no historico, enquanto os contadores subiriam duas vezes.
        """
        tocada_em = tocada_em.replace(microsecond=(tocada_em.microsecond // 1000) * 1000)
        with self._lock_recentes:
            usados = self._recentes[usuario_id]
            while tocada_em in usados:
                tocada_em += timedelta(milliseconds=1)
            usados.append(tocada_em)
        return tocada_em

    def registrar_reproducao(self, usuario_id, musica, tocada_em, segundos_ouvidos):
        """Grava o historico e atualiza os 3 contadores na mesma operacao da aplicacao.

        Limitacao do Cassandra: counter nao pode ir no mesmo batch que INSERT comum,
        entao sao dois batches: um normal (historico) e um BatchType.COUNTER (contadores).
        `musica` precisa ter musica_id, titulo e artista.
        """
        tocada_em = self._instante_unico(usuario_id, tocada_em)
        ano = tocada_em.year
        ano_mes = tocada_em.strftime("%Y-%m")
        dia = tocada_em.date()

        self.s.execute(self.ins_historico, (
            usuario_id, ano_mes, tocada_em, musica.musica_id,
            musica.titulo, musica.artista, segundos_ouvidos))

        lote = BatchStatement(batch_type=BatchType.COUNTER)
        lote.add(self.upd_cont_musica, (segundos_ouvidos, usuario_id, ano, musica.musica_id))
        lote.add(self.upd_cont_artista, (segundos_ouvidos, usuario_id, ano, musica.artista))
        lote.add(self.upd_musica_dia, (musica.musica_id, dia))
        self.s.execute(lote)

    # ---------- RF03 ----------
    def ultimas_do_mes(self, usuario_id, ano_mes, limite=30):
        return list(self.s.execute(self.sel_ultimas, (usuario_id, ano_mes, limite)))

    # ---------- RF04 ----------
    def retrospectiva(self, usuario_id, ano):
        """Top 5 musicas, top 5 artistas e minutos totais do ano.
        O Cassandra nao ordena por counter; a particao (usuario, ano) e pequena,
        entao o ranking e feito aqui na aplicacao."""
        musicas = list(self.s.execute(self.sel_cont_musicas, (usuario_id, ano)))
        artistas = list(self.s.execute(self.sel_cont_artistas, (usuario_id, ano)))

        top_m = sorted(musicas, key=lambda r: (r.vezes, r.segundos), reverse=True)[:5]
        top_a = sorted(artistas, key=lambda r: (r.vezes, r.segundos), reverse=True)[:5]
        total_seg = sum(r.segundos for r in artistas)

        top_musicas = []
        for r in top_m:
            m = self.obter_musica(r.musica_id)
            top_musicas.append({
                "musica_id": r.musica_id,
                "titulo": m.titulo if m else r.musica_id,
                "artista": m.artista if m else "",
                "vezes": r.vezes,
                "minutos": round(r.segundos / 60, 1),
            })
        return {
            "usuario_id": usuario_id,
            "ano": ano,
            "top_musicas": top_musicas,
            "top_artistas": [{"artista": r.artista, "vezes": r.vezes,
                              "minutos": round(r.segundos / 60, 1)} for r in top_a],
            "minutos_totais": round(total_seg / 60, 1),
        }

    # ---------- RF05 ----------
    def tocadas_por_dia(self, musica_id, inicio: date, fim: date):
        """Retorna [(dia, vezes)] para todos os dias do periodo (0 quando nao tocou)."""
        achados = {}
        for r in self.s.execute(self.sel_dias, (musica_id, inicio, fim)):
            d = r.dia.date() if hasattr(r.dia, "date") else r.dia
            achados[d] = r.vezes
        dias, d = [], inicio
        while d <= fim:
            dias.append((d, achados.get(d, 0)))
            d += timedelta(days=1)
        return dias


def agora_utc():
    """datetime ingenuo em UTC, com precisao de milissegundos (e assim que o driver grava timestamp)."""
    agora = datetime.now(timezone.utc).replace(tzinfo=None)
    return agora.replace(microsecond=(agora.microsecond // 1000) * 1000)
