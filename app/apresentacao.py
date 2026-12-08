"""Tela de apresentacao: uma pagina que rola, na ordem do ROTEIRO_APRESENTACAO.md.

Cada "slide" e um container do Streamlit (st.container(key="sl_...")) estilizado por CSS.
Tudo que aparece vem do banco ao vivo; nada aqui e numero fixo.
"""
import html
import pathlib
import random
import statistics
import time
from datetime import timedelta

import altair as alt
import pandas as pd
import streamlit as st
from cassandra import InvalidRequest

from repositorio import agora_utc

from tema import LARANJA as TEAL, LARANJA_TXT, PRETO as AZUL  # noqa: E402  (nomes historicos dos graficos)
RAIZ = pathlib.Path(__file__).resolve().parents[1]

SLIDES = [
    ("ap-abertura", "Abertura"),
    ("ap-banco", "O banco"),
    ("ap-gravar", "Gravação"),
    ("ap-p1", "Últimas 20"),
    ("ap-p2", "Retrospectiva"),
    ("ap-p3", "Por dia"),
    ("ap-p4", "Pergunta 4"),
    ("ap-desempenho", "Desempenho"),
    ("ap-fecho", "Fechamento"),
]

CSS = """
<style>
[data-testid="stMain"] { scroll-snap-type: y proximity; scroll-behavior: smooth; scroll-padding-top: 170px; }
@media (max-width: 767px) { [data-testid="stMain"] { scroll-padding-top: 12px; scroll-snap-type: none; } }
[class*="st-key-sl_"] {
    scroll-snap-align: start;
    min-height: min(82vh, 760px); border-radius: 22px;
    padding: clamp(1.4rem, 3.2vw, 3rem);
    margin: 1.4rem 0 2rem; margin-right: clamp(0px, 8vw, 130px);
    background: var(--osso-claro);
    border: 1px solid rgba(10,10,10,.16);
    box-shadow: 0 2px 14px rgba(10,10,10,.08);
    justify-content: center;
}
[class*="st-key-sl_dark_abertura"] { background: var(--grad); }
[class*="st-key-sl_dark_fecho"] { background: var(--preto); border-color: var(--preto); box-shadow: 0 8px 30px rgba(10,10,10,.18); }
[class*="st-key-sl_dark_fecho"] h2, [class*="st-key-sl_dark_fecho"] strong { color: #ffffff; }
[class*="st-key-sl_dark_fecho"] p, [class*="st-key-sl_dark_fecho"] li { color: #e7e2d6; }
[class*="st-key-sl_"] .ap-title { font-family: var(--display); font-size: clamp(3.4rem, 11vw, 9.5rem); font-weight: 900;
    line-height: 0.88; letter-spacing: -0.005em; margin: 0 0 1.1rem;  color: var(--preto); }
[class*="st-key-sl_"] .ap-h2 { font-family: var(--display); font-size: clamp(2.2rem, 4.8vw, 4rem); font-weight: 900; line-height: 0.95;
    margin: 0 0 0.9rem;  text-wrap: balance; color: var(--preto); }
[class*="st-key-sl_dark_fecho"] .ap-h2 { color: #ffffff; }
[class*="st-key-sl_"] .ap-lead { font-size: clamp(1.1rem, 1.9vw, 1.55rem); line-height: 1.4; font-weight: 500; max-width: 62ch;
    margin: 0 0 1.1rem; color: var(--preto); }
[class*="st-key-sl_"] .ap-lead b { color: var(--laranja-txt); font-weight: 800; }
[class*="st-key-sl_dark_abertura"] .ap-lead b { color: var(--preto); text-decoration: underline; text-decoration-thickness: 3px; }
[class*="st-key-sl_dark_fecho"] .ap-lead { color: #ffffff; }
[class*="st-key-sl_"] .ap-lead code, [class*="st-key-sl_"] .ap-note code { white-space: nowrap; }
[class*="st-key-sl_"] .ap-note { font-size: 1.15rem; color: var(--suave); max-width: 72ch; margin: 0.6rem 0 0; }
[class*="st-key-sl_dark_abertura"] .ap-note { color: var(--preto); font-weight: 600; }
[class*="st-key-sl_"] .ap-big { font-family: var(--display); font-size: clamp(3.4rem, 9vw, 7rem); font-weight: 900; line-height: 0.9;
    font-variant-numeric: tabular-nums; color: var(--preto); margin: 0.2rem 0 0.5rem; }
[class*="st-key-sl_"] .ap-big small { font-family: var(--texto); font-size: 0.26em; font-weight: 700; color: var(--suave);
    margin-left: 0.6rem; text-transform: uppercase; letter-spacing: 0.04em; }
.ap-ms { display: inline-block; font-variant-numeric: tabular-nums; font-weight: 800; color: var(--preto);
    background: var(--grad); padding: 0 0.35rem; }
.ap-map { width: 100%; border-collapse: collapse; margin-top: 0.6rem; font-size: 1.02rem; border: 1px solid rgba(10,10,10,.16); }
.ap-map th { text-align: left; font-family: var(--display); font-weight: 900; font-size: 1.15rem; 
    background: var(--preto); color: #ffffff; padding: 0.5rem 0.8rem; }
.ap-map td { padding: 0.65rem 0.8rem; border-bottom: 1px solid rgba(10,10,10,.16); vertical-align: top; color: var(--preto); }
.ap-map tr.falta td { background: var(--grad); }
.ap-passos { margin: 0.6rem 0 0; padding: 0; list-style: none; border: 1px solid rgba(10,10,10,.16); background: #ffffff; }
.ap-passos li { display: flex; gap: 0.9rem; align-items: baseline; padding: 0.55rem 0.8rem; border-bottom: 1px solid rgba(10,10,10,.16);
    color: var(--preto); }
.ap-passos li:last-child { border-bottom: 0; }
.ap-passos .ok { font-family: var(--display); font-weight: 900; font-size: 1.2rem; min-width: 5rem; color: var(--laranja-txt); }
[class*="st-key-sl_"] .ap-lista { font-size: clamp(1.05rem, 1.7vw, 1.4rem); line-height: 1.45; max-width: 62ch; padding-left: 1.2rem; }
[class*="st-key-sl_"] .ap-lista li { margin-bottom: 0.55rem; }
[class*="st-key-sl_dark_fecho"] .ap-lista li::marker { color: var(--laranja); }
.ap-rail { position: fixed; right: 14px; opacity: 0; pointer-events: auto; transform-origin: right; transition: opacity .2s, translate .2s; translate: 24px 0; top: 50%; transform: translateY(-50%); z-index: 50; display: none; flex-direction: column;
    gap: 2px; background: var(--osso-claro); border: 1px solid rgba(10,10,10,.16); padding: 6px; box-shadow: 0 2px 14px rgba(10,10,10,.08); }
.ap-rail::before { content: ""; position: absolute; inset: -90px -14px -90px -110px; }
.ap-rail:hover, .ap-rail:focus-within { opacity: 1; translate: 0 0; }
.ap-rail a { font-family: var(--display); font-size: 1rem; font-weight: 800;  color: var(--preto);
    text-decoration: none; padding: 3px 10px; white-space: nowrap; }
.ap-rail a:hover, .ap-rail a:focus-visible { background: var(--grad); outline: none; }
@media (min-width: 900px) { .ap-rail { display: flex; } }
.ap-ancora { position: relative; top: 0; height: 0; }
</style>
"""


def esc(v) -> str:
    return html.escape(str(v), quote=True)


def fmt_num(v: float, casas: int = 1) -> str:
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_int(v: int) -> str:
    return f"{int(v):,}".replace(",", ".")


@st.cache_data(ttl=45, show_spinner=False)
def _totais(_repo):
    s = _repo.s
    hist = s.execute("SELECT count(*) AS n FROM reproducoes_por_usuario").one().n
    versao = s.execute("SELECT release_version, cluster_name FROM system.local").one()
    tabelas = {
        r.table_name
        for r in s.execute("SELECT table_name FROM system_schema.tables WHERE keyspace_name = 'retrospectiva'")
    }
    return int(hist), versao.release_version, versao.cluster_name, tabelas


def _guardar(chave, tipo, conteudo):
    """Guarda a saida de um botao: o Streamlit reroda a pagina a cada clique e apagaria o resultado anterior."""
    st.session_state.setdefault("ap_saidas", {})[chave] = (tipo, conteudo)


def _mostrar(*chaves):
    for c in chaves:
        item = st.session_state.get("ap_saidas", {}).get(c)
        if not item:
            continue
        tipo, conteudo = item
        if tipo == "md":
            st.markdown(conteudo, unsafe_allow_html=True)
        elif tipo == "error":
            st.error(conteudo)
        elif tipo == "success":
            st.success(conteudo)
        elif tipo == "warning":
            st.warning(conteudo)
        elif tipo == "code":
            st.code(conteudo, language="text")
        elif tipo == "df":
            st.dataframe(conteudo, hide_index=True, width="stretch", height=260)


def _ancora(id_):
    st.markdown(f"<div class='ap-ancora' id='{id_}'></div>", unsafe_allow_html=True)


def _benchmark_oficial():
    """Le a ultima tabela do resultados_benchmark.md (gerada por py/benchmark.py)."""
    arq = RAIZ / "resultados_benchmark.md"
    if not arq.exists():
        return None
    out = {}
    for linha in arq.read_text(encoding="utf-8").splitlines():
        cel = [c.strip() for c in linha.strip().strip("|").split("|")]
        if len(cel) >= 6 and cel[0].startswith(("Gravacao", "Consulta")):
            out[cel[0].split()[0]] = dict(amostras=cel[1], media=cel[2], mediana=cel[3], p95=cel[4], maximo=cel[5])
    return out or None


def render(repo, usuarios, musicas, uid, ano):
    """usuarios: {id: nome}; musicas: {id: objeto com titulo/artista/genero/duracao_seg}."""
    st.markdown(CSS, unsafe_allow_html=True)
    nome = usuarios[uid]
    hist_total, versao, cluster, tabelas = _totais(repo)

    st.markdown(
        "<nav class='ap-rail' aria-label='Seções da apresentação'>"
        + "".join(f"<a href='#{i}'>{esc(t)}</a>" for i, t in SLIDES)
        + "</nav>",
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------ abertura
    with st.container(key="sl_dark_abertura"):
        _ancora("ap-abertura")
        st.markdown(
            f"<h1 class='ap-title'>Retrospectiva {ano}</h1>"
            "<p class='ap-lead'>Cada música tocada é gravada sem atraso, e a retrospectiva do ano sai na hora.</p>"
            "<p class='ap-lead'>No ano passado o banco relacional travou tentando somar milhões de reproduções na "
            "mesma noite. Esta é a nossa resposta, em <b>Apache Cassandra</b>.</p>"
            f"<p class='ap-lead' style='margin-top:1.6rem'>Agora no banco: <b>{fmt_int(len(usuarios))}</b> usuários, "
            f"<b>{fmt_int(len(musicas))}</b> músicas e <b>{fmt_int(hist_total)}</b> reproduções gravadas.</p>"
            "<p class='ap-note'>Equipe 9 · Banco de Dados II · UNOCHAPECÓ. Role para começar.</p>",
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------ banco no ar
    with st.container(key="sl_banco"):
        _ancora("ap-banco")
        st.markdown(
            "<h2 class='ap-h2'>O banco está no ar: um nó e uma tabela para cada pergunta</h2>"
            f"<p class='ap-lead'>Apache Cassandra <b>{esc(versao)}</b>, cluster <b>{esc(cluster)}</b>, "
            "1 nó, fator de replicação 1. Nenhuma consulta usa <code>ALLOW FILTERING</code>.</p>",
            unsafe_allow_html=True,
        )
        mapa = [
            ("Últimas músicas ouvidas no mês", "reproducoes_por_usuario", "(usuario_id, ano_mes), tocada_em DESC"),
            ("Top músicas do ano", "contagem_musicas_por_usuario", "(usuario_id, ano), musica_id · counters"),
            ("Top artistas e minutos", "contagem_artistas_por_usuario", "(usuario_id, ano), artista · counters"),
            ("Quantas vezes a música tocou por dia", "reproducoes_por_musica_dia", "musica_id, dia · counter"),
            ("Quem ouviu o artista X", "usuarios_por_artista", "(artista), usuario_id"),
        ]
        linhas = []
        for pergunta, tabela, chave in mapa:
            existe = tabela in tabelas
            cls = "" if existe else " class='falta'"
            estado = "" if existe else " <b>(ainda não existe)</b>"
            linhas.append(
                f"<tr{cls}><td>{esc(pergunta)}</td><td><code>{esc(tabela)}</code>{estado}</td><td>{esc(chave)}</td></tr>"
            )
        st.markdown(
            "<table class='ap-map'><thead><tr><th>Pergunta</th><th>Tabela</th><th>Partição e agrupamento</th></tr></thead>"
            f"<tbody>{''.join(linhas)}</tbody></table>"
            "<p class='ap-note'>No Cassandra o modelo nasce das perguntas. Os dados se repetem de propósito, "
            "para cada consulta ler uma partição só. A última pergunta não tem tabela: é a que vamos provocar.</p>",
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------ gravar
    with st.container(key="sl_gravar"):
        _ancora("ap-gravar")
        st.markdown(
            "<h2 class='ap-h2'>Gravar é instantâneo: uma reprodução, quatro escritas</h2>"
            "<p class='ap-lead'>Um insert no histórico e três contadores atualizados na mesma operação da aplicação. "
            "Tudo abaixo roda agora, no banco.</p>",
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns(3)
        if c1.button(f"Registrar uma reprodução de {nome}", key="ap_gravar1", type="primary", width="stretch"):
            m = random.choice(list(musicas.values()))
            antes = repo.retrospectiva(uid, ano)["minutos_totais"]
            seg = int(m.duracao_seg * random.uniform(0.4, 1.0))
            t0 = time.perf_counter()
            repo.registrar_reproducao(uid, m, agora_utc(), seg)
            ms = (time.perf_counter() - t0) * 1000
            depois = repo.retrospectiva(uid, ano)["minutos_totais"]
            _guardar("g1", "md",
                f"<p class='ap-lead'><b>{esc(m.titulo)}</b>, de {esc(m.artista)}, gravada em "
                f"<span class='ap-ms'>{fmt_num(ms)} ms</span>. Minutos de {esc(nome)} no ano: "
                f"{fmt_num(antes)} → <b>{fmt_num(depois)}</b>.</p>")
        if c2.button("Disparar 50 reproduções de uma vez", key="ap_rajada", width="stretch"):
            lat, t_ini = [], time.perf_counter()
            for _ in range(50):
                m = random.choice(list(musicas.values()))
                t0 = time.perf_counter()
                repo.registrar_reproducao(
                    random.choice(list(usuarios)), m, agora_utc(), int(m.duracao_seg * random.uniform(0.4, 1.0))
                )
                lat.append((time.perf_counter() - t0) * 1000)
            dur = time.perf_counter() - t_ini
            _guardar("g2", "md",
                f"<p class='ap-lead'>50 gravações em <b>{fmt_num(dur, 2)} s</b>: "
                f"<span class='ap-ms'>{fmt_num(50 / dur)} por segundo</span>, "
                f"latência média de {fmt_num(statistics.mean(lat))} ms.</p>")
        if c3.button("Inserir, atualizar e excluir um usuário", key="ap_crud", width="stretch"):
            ins = repo.s.prepare("INSERT INTO usuarios (usuario_id, nome) VALUES (?, ?)")
            upd = repo.s.prepare("UPDATE usuarios SET nome = ? WHERE usuario_id = ?")
            sel = repo.s.prepare("SELECT nome FROM usuarios WHERE usuario_id = ?")
            dele = repo.s.prepare("DELETE FROM usuarios WHERE usuario_id = ?")
            demo, passos = "u_demo", []
            repo.s.execute(ins, (demo, "Usuario Demo"))
            passos.append(("INSERT", "Usuario Demo", repo.s.execute(sel, (demo,)).one().nome))
            repo.s.execute(upd, ("Demo Atualizado", demo))
            passos.append(("UPDATE", "Demo Atualizado", repo.s.execute(sel, (demo,)).one().nome))
            repo.s.execute(dele, (demo,))
            passos.append(("DELETE", "sem linhas", "sem linhas" if repo.s.execute(sel, (demo,)).one() is None else "ainda existe"))
            itens = "".join(
                f"<li><span class='ok'>{op}</span><span>lido de volta: <code>{esc(lido)}</code></span></li>"
                for op, _, lido in passos
            )
            _guardar("g3", "md", f"<ul class='ap-passos'>{itens}</ul>")
        _mostrar("g1", "g2", "g3")
        st.markdown(
            "<p class='ap-note'>Para o tráfego contínuo, com vazão e latência em tempo real, abra a aba <b>Ao vivo</b>. "
            "Excluir uma reprodução muda o histórico, mas não os contadores: eles são dados derivados.</p>",
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------ P1
    with st.container(key="sl_p1"):
        _ancora("ap-p1")
        mes = agora_utc().strftime("%Y-%m")
        t0 = time.perf_counter()
        linhas = repo.ultimas_do_mes(uid, mes, 20)
        ms = (time.perf_counter() - t0) * 1000
        st.markdown(
            f"<h2 class='ap-h2'>As últimas 20 músicas de {esc(nome)} neste mês</h2>"
            f"<p class='ap-lead'>Uma consulta, uma partição, <span class='ap-ms'>{fmt_num(ms)} ms</span>. "
            "Já vem ordenada da mais recente para a mais antiga. Troque o usuário no topo da página.</p>",
            unsafe_allow_html=True,
        )
        if linhas:
            df = pd.DataFrame(
                [
                    {
                        "Quando (UTC)": r.tocada_em.strftime("%d/%m %H:%M:%S"),
                        "Música": r.titulo,
                        "Artista": r.artista,
                        "Segundos": r.segundos_ouvidos,
                    }
                    for r in linhas
                ]
            )
            st.dataframe(df, hide_index=True, width="stretch", height=420)
        else:
            st.info(f"{nome} ainda não ouviu nada em {mes}. Registre reproduções no slide anterior.")

    # ------------------------------------------------------------ P2
    with st.container(key="sl_p2"):
        _ancora("ap-p2")
        t0 = time.perf_counter()
        ret = repo.retrospectiva(uid, ano)
        ms = (time.perf_counter() - t0) * 1000
        horas = ret["minutos_totais"] / 60
        st.markdown(
            f"<h2 class='ap-h2'>A retrospectiva de {esc(nome)}, gerada agora</h2>"
            f"<div class='ap-big'>{fmt_num(ret['minutos_totais'])}<small>minutos em {ano}, ou {fmt_num(horas)} horas</small></div>"
            f"<p class='ap-lead'>Lida de duas partições de contadores em <span class='ap-ms'>{fmt_num(ms)} ms</span>. "
            "O ranking é feito no app, porque o Cassandra não ordena por contador.</p>",
            unsafe_allow_html=True,
        )
        ca, cb = st.columns(2)
        if ret["top_musicas"]:
            dfm = pd.DataFrame(
                {
                    "Música": [f"{x['titulo']} · {x['artista']}" for x in ret["top_musicas"]],
                    "Vezes": [x["vezes"] for x in ret["top_musicas"]],
                }
            )
            ca.altair_chart(_barras(dfm, "Vezes", "Música", "Top 5 músicas", AZUL), width="stretch")
            dfa = pd.DataFrame(
                {
                    "Artista": [x["artista"] for x in ret["top_artistas"]],
                    "Vezes": [x["vezes"] for x in ret["top_artistas"]],
                }
            )
            cb.altair_chart(_barras(dfa, "Vezes", "Artista", "Top 5 artistas", TEAL), width="stretch")
        else:
            st.info("Sem reproduções para este usuário em " + str(ano))

    # ------------------------------------------------------------ P3
    with st.container(key="sl_p3"):
        _ancora("ap-p3")
        padrao = "m001" if "m001" in musicas else sorted(musicas)[0]
        mid = st.selectbox(
            "Música escolhida pela banca",
            sorted(musicas),
            index=sorted(musicas).index(padrao),
            format_func=lambda x: f"{musicas[x].titulo} · {musicas[x].artista}",
            key="ap_p3_musica",
        )
        hoje = agora_utc().date()
        t0 = time.perf_counter()
        serie = repo.tocadas_por_dia(mid, hoje - timedelta(days=6), hoje)
        ms = (time.perf_counter() - t0) * 1000
        df = pd.DataFrame(serie, columns=["dia", "vezes"])
        total = int(df["vezes"].sum())
        st.markdown(
            f"<h2 class='ap-h2'>“{esc(musicas[mid].titulo)}” tocou {fmt_int(total)} "
            f"{'vez' if total == 1 else 'vezes'} na última semana</h2>"
            f"<p class='ap-lead'>Uma linha por dia na partição da música, lida em <span class='ap-ms'>{fmt_num(ms)} ms</span>.</p>",
            unsafe_allow_html=True,
        )
        base = alt.Chart(df).encode(
            x=alt.X("dia:T", title=None, axis=alt.Axis(format="%d/%m", labelFontSize=13)),
            y=alt.Y("vezes:Q", title="Reproduções", axis=alt.Axis(tickMinStep=1)),
            tooltip=[alt.Tooltip("dia:T", title="Dia", format="%d/%m/%Y"), alt.Tooltip("vezes:Q", title="Vezes")],
        )
        st.altair_chart(
            (base.mark_bar(color=AZUL, cornerRadiusEnd=5, size=36)).properties(height=300),
            width="stretch",
        )

    # ------------------------------------------------------------ P4
    with st.container(key="sl_p4"):
        _ancora("ap-p4")
        artistas = sorted({m.artista for m in musicas.values()})
        st.markdown(
            "<h2 class='ap-h2'>Quem ouviu o artista X? O Cassandra recusa, e a gente cria a tabela certa</h2>",
            unsafe_allow_html=True,
        )
        artista = st.selectbox(
            "Artista",
            artistas,
            index=artistas.index("Djavan") if "Djavan" in artistas else 0,
            key="ap_p4_artista",
        )
        c1, c2, c3 = st.columns(3)
        if c1.button("1. Perguntar ao histórico", key="ap_p4_1", width="stretch"):
            try:
                repo.s.execute("SELECT usuario_id FROM reproducoes_por_usuario WHERE artista = %s", (artista,))
                _guardar(f"p4a_{artista}", "warning", "Inesperado: a consulta passou sem erro.")
            except InvalidRequest as e:
                _guardar(f"p4a_{artista}", "error",
                         "O Cassandra recusou (InvalidRequest): artista não é chave, e filtrar varreria o cluster inteiro.")
                _guardar(f"p4b_{artista}", "code", str(e)[:260])
        if c2.button("2. Criar e preencher a tabela nova", key="ap_p4_2", type="primary", width="stretch"):
            repo.s.execute(
                "CREATE TABLE IF NOT EXISTS usuarios_por_artista ("
                "artista text, usuario_id text, PRIMARY KEY ((artista), usuario_id))"
            )
            ins = repo.s.prepare("INSERT INTO usuarios_por_artista (artista, usuario_id) VALUES (?, ?)")
            sel = repo.s.prepare("SELECT artista FROM contagem_artistas_por_usuario WHERE usuario_id = ? AND ano = ?")
            n = 0
            for u in sorted(usuarios):
                for r in repo.s.execute(sel, (u, ano)):
                    repo.s.execute(ins, (r.artista, u))
                    n += 1
            st.cache_data.clear()
            _guardar("p4c", "success", f"Tabela usuarios_por_artista criada com {fmt_int(n)} pares (artista, usuário), "
                       "preenchidos a partir dos contadores.")
        if c3.button("3. Perguntar de novo", key="ap_p4_3", width="stretch"):
            try:
                t0 = time.perf_counter()
                ouvintes = [
                    r.usuario_id
                    for r in repo.s.execute("SELECT usuario_id FROM usuarios_por_artista WHERE artista = %s", (artista,))
                ]
                ms = (time.perf_counter() - t0) * 1000
                _guardar(f"p4d_{artista}", "md",
                    f"<p class='ap-lead'><b>{len(ouvintes)}</b> ouvintes de <b>{esc(artista)}</b> em "
                    f"<span class='ap-ms'>{fmt_num(ms)} ms</span>.</p>")
                if ouvintes:
                    _guardar(f"p4e_{artista}", "df",
                             pd.DataFrame({"ID": ouvintes, "Nome": [usuarios.get(u, "") for u in ouvintes]}))
            except InvalidRequest:
                _guardar(f"p4d_{artista}", "error", "A tabela ainda não existe. Faça o passo 2 primeiro.")
        _mostrar(f"p4a_{artista}", f"p4b_{artista}", "p4c", f"p4d_{artista}", f"p4e_{artista}")

    # ------------------------------------------------------------ desempenho
    with st.container(key="sl_desempenho"):
        _ancora("ap-desempenho")
        bench = _benchmark_oficial()
        st.markdown("<h2 class='ap-h2'>Quanto tempo leva gravar e gerar a retrospectiva</h2>", unsafe_allow_html=True)
        if bench:
            g, c = bench.get("Gravacao"), bench.get("Consulta")
            st.markdown(
                f"<p class='ap-lead'>Medido com {esc(g['amostras'])} amostras por operação: gravar uma reprodução leva "
                f"<span class='ap-ms'>{esc(g['media'])} ms</span> em média, e a retrospectiva sai em "
                f"<span class='ap-ms'>{esc(c['media'])} ms</span>.</p>"
                f"<p class='ap-note'>P95: {esc(g['p95'])} ms na gravação e {esc(c['p95'])} ms na retrospectiva. "
                "Números do último <code>benchmark.py</code> rodado.</p>",
                unsafe_allow_html=True,
            )
        if st.button("Medir de novo agora (100 amostras)", key="ap_bench"):
            grav, cons = [], []
            for _ in range(10):
                repo.retrospectiva(uid, ano)
            for _ in range(100):
                m = random.choice(list(musicas.values()))
                t0 = time.perf_counter()
                repo.registrar_reproducao(
                    random.choice(list(usuarios)), m, agora_utc(), int(m.duracao_seg * random.uniform(0.4, 1.0))
                )
                grav.append((time.perf_counter() - t0) * 1000)
            for _ in range(100):
                t0 = time.perf_counter()
                repo.retrospectiva(random.choice(list(usuarios)), ano)
                cons.append((time.perf_counter() - t0) * 1000)
            _guardar("bench", "md",
                f"<p class='ap-lead'>Agora, ao vivo: gravação <span class='ap-ms'>{fmt_num(statistics.mean(grav), 2)} ms</span>, "
                f"retrospectiva <span class='ap-ms'>{fmt_num(statistics.mean(cons), 2)} ms</span> (médias de 100 amostras).</p>")
        _mostrar("bench")

    # ------------------------------------------------------------ fechamento
    with st.container(key="sl_dark_fecho"):
        _ancora("ap-fecho")
        st.markdown(
            "<h2 class='ap-h2'>Por que o Cassandra resolve o que travou</h2>"
            "<ul class='ap-lista'>"
            "<li>A escrita não trava: não há lock, e cada reprodução é só um insert mais incrementos.</li>"
            "<li>A retrospectiva não soma milhões de linhas: os contadores já têm o total pronto.</li>"
            "<li>Cada pergunta lê uma partição só, e o tempo não cresce com o tamanho da base.</li>"
            "</ul>"
            "<h2 class='ap-h2' style='margin-top:1.6rem'>O que ele não resolve de graça</h2>"
            "<ul class='ap-lista'>"
            "<li>Contadores não são idempotentes: uma repetição por falha pode contar duas vezes.</li>"
            "<li>Perguntas novas pedem tabelas novas, como vimos na pergunta 4.</li>"
            "<li>Aqui há 1 nó e dados sintéticos, então a replicação não foi demonstrada.</li>"
            "</ul>"
            "<p class='ap-lead' style='margin-top:1.4rem'>Perguntas?</p>",
            unsafe_allow_html=True,
        )


def _barras(df: pd.DataFrame, x: str, y: str, titulo: str, cor: str):
    return (
        alt.Chart(df)
        .mark_bar(color=cor, cornerRadiusEnd=4)
        .encode(
            x=alt.X(x, title=None, axis=alt.Axis(tickMinStep=1)),
            y=alt.Y(y, sort="-x", title=None, axis=alt.Axis(labelLimit=240, labelFontSize=13)),
            tooltip=list(df.columns),
        )
        .properties(height=max(170, 40 * len(df)), title=titulo)
    )
