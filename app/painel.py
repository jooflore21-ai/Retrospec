"""Painel da Retrospectiva (Apache Cassandra) - apresentacao em sala.
Uso (na pasta do projeto):  streamlit run app/painel.py
"""
import pathlib
import random
import statistics
import sys
import time
from datetime import timedelta

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "py"))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from cassandra import InvalidRequest  # noqa: E402

from config import ANO, conectar  # noqa: E402
from repositorio import Repositorio, agora_utc  # noqa: E402

AZUL, CINZA, VERM = "#1f3a5f", "#9aa5b1", "#a23b3b"

st.set_page_config(page_title="Retrospectiva | Cassandra", page_icon="📊", layout="wide")
st.markdown("""
<style>
.block-container{padding-top:2.2rem;max-width:1250px}
h1,h2,h3{font-family:Georgia,'Times New Roman',serif;color:#1f3a5f;letter-spacing:.2px}
[data-testid="stMetric"]{border:1px solid #d9dee5;border-radius:6px;padding:10px 14px;background:#fafbfc}
.feed{font-size:.9rem;border-top:1px solid #e1e6ec;margin-top:.3rem}
.feed div{padding:6px 6px;border-bottom:1px solid #eef1f5;display:flex;justify-content:space-between;gap:12px}
.feed span.t{color:#6b7785;white-space:nowrap}
@keyframes entra{from{opacity:0;transform:translateX(-18px);background:#d6e3f3}to{opacity:1;transform:none;background:transparent}}
.novo{animation:entra .9s ease-out}
.legenda{color:#6b7785;font-size:.85rem}
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Conectando ao Cassandra...")
def get_repo():
    _, session = conectar()
    return Repositorio(session)


repo = get_repo()
USUARIOS = {u.usuario_id: u.nome for u in repo.listar_usuarios()}
LISTA_MUSICAS = repo.listar_musicas()
MUSICAS = {m.musica_id: m for m in LISTA_MUSICAS}
if not USUARIOS or not LISTA_MUSICAS:
    st.error("Banco vazio. Rode `python gerar_dados.py` na pasta py/ antes de abrir o painel.")
    st.stop()

S = st.session_state
for k, v in dict(total=0, lat=[], feed=[], por_artista={}, t0=None, tick=0, rodando=False, min_ant=None).items():
    S.setdefault(k, v)

# ------------------------------------------------------------------ helpers
def barras_h(df, x, y, titulo, cor=AZUL):
    return (alt.Chart(df).mark_bar(color=cor, cornerRadiusEnd=3)
            .encode(x=alt.X(x, title=None), y=alt.Y(y, sort="-x", title=None),
                    tooltip=list(df.columns))
            .properties(height=max(140, 34 * len(df)), title=titulo))


def dot_modelo():
    return """digraph G { rankdir=LR; bgcolor="transparent"; nodesep=0.35; ranksep=1.1;
    node [fontname="Helvetica", fontsize=11, shape=box, style="rounded,filled", fillcolor="#f4f6f9", color="#9aa5b1"];
    edge [color="#1f3a5f", arrowsize=0.8];
    q1 [label="Ultimas N musicas\\nouvidas no mes?", shape=note, fillcolor="#ffffff"];
    q2 [label="Top musicas\\ndo ano?", shape=note, fillcolor="#ffffff"];
    q3 [label="Top artistas e\\nminutos do ano?", shape=note, fillcolor="#ffffff"];
    q4 [label="Quantas vezes a musica\\ntocou por dia?", shape=note, fillcolor="#ffffff"];
    q5 [label="Quem ouviu o\\nartista X?", shape=note, fillcolor="#ffffff", color="#a23b3b", fontcolor="#a23b3b"];
    t1 [label="reproducoes_por_usuario\\nPK ((usuario_id, ano_mes), tocada_em DESC)"];
    t2 [label="contagem_musicas_por_usuario\\nPK ((usuario_id, ano), musica_id)\\ncounters: vezes, segundos"];
    t3 [label="contagem_artistas_por_usuario\\nPK ((usuario_id, ano), artista)\\ncounters: vezes, segundos"];
    t4 [label="reproducoes_por_musica_dia\\nPK ((musica_id), dia)\\ncounter: vezes"];
    t5 [label="usuarios_por_artista\\nPK ((artista), usuario_id)\\n(nao existe: precisa ser criada)", style="rounded,dashed", color="#a23b3b", fontcolor="#a23b3b"];
    q1->t1; q2->t2; q3->t3; q4->t4; q5->t5 [color="#a23b3b", style=dashed]; }"""


def dot_fluxo(n_hist, n_cont, pulso):
    pw = "3.2" if pulso else "1.4"
    return f"""digraph G {{ rankdir=LR; bgcolor="transparent"; nodesep=0.25; ranksep=0.7;
    node [fontname="Helvetica", fontsize=10, shape=box, style="rounded,filled", fillcolor="#f4f6f9", color="#9aa5b1"];
    edge [color="#1f3a5f", penwidth={pw}, arrowsize=0.7];
    app [label="Aplicacao\\nregistrar_reproducao()", fillcolor="#1f3a5f", fontcolor="white", color="#1f3a5f"];
    b1 [label="batch comum", shape=ellipse]; b2 [label="BatchType.COUNTER", shape=ellipse];
    t1 [label="reproducoes_por_usuario\\n{n_hist} linhas"];
    t2 [label="contagem_musicas_por_usuario\\n{n_cont} incrementos"];
    t3 [label="contagem_artistas_por_usuario\\n{n_cont} incrementos"];
    t4 [label="reproducoes_por_musica_dia\\n{n_cont} incrementos"];
    app->b1; app->b2; b1->t1; b2->t2; b2->t3; b2->t4; }}"""


def gravar(uid_alvo, musica):
    seg = int(musica.duracao_seg * random.uniform(0.4, 1.0))
    t0 = time.perf_counter()
    repo.registrar_reproducao(uid_alvo, musica, agora_utc(), seg)
    return (time.perf_counter() - t0) * 1000


# ------------------------------------------------------------------ barra lateral
st.sidebar.markdown("### Retrospectiva")
st.sidebar.caption("Apache Cassandra · 1 no · RF = 1")
pagina = st.sidebar.radio("Secao", ["Arquitetura", "Ao vivo", "Retrospectiva do usuario",
                                    "Musica por dia", "Pergunta 4 (modelagem)", "Desempenho"])
uid = st.sidebar.selectbox("Usuario em foco", sorted(USUARIOS), format_func=lambda x: f"{x} · {USUARIOS[x]}")

# ------------------------------------------------------------------ paginas
if pagina == "Arquitetura":
    st.title("Uma tabela por pergunta")
    st.markdown("No Cassandra o modelo nasce das consultas: cada pergunta da aplicacao tem a sua tabela, "
                "e os dados se repetem de proposito. A ultima pergunta nao tem tabela, e e isso que a pergunta 4 da banca explora.")
    st.graphviz_chart(dot_modelo(), width="stretch")
    st.markdown("##### Caminho de uma gravacao")
    st.graphviz_chart(dot_fluxo("1", "1", False), width="stretch")
    st.caption("Counter nao pode ficar no mesmo batch que um INSERT comum, por isso sao dois batches na mesma funcao da aplicacao.")

elif pagina == "Ao vivo":
    st.title("Gravacao em tempo real")
    c1, c2, c3 = st.columns([1, 1, 2])
    S.rodando = c1.toggle("Simular trafego", value=S.rodando)
    S.taxa = c2.slider("Reproducoes por segundo", 1, 40, 8)
    if c3.button("Zerar contadores da sessao"):
        S.total, S.lat, S.feed, S.por_artista, S.t0 = 0, [], [], {}, None

    @st.fragment(run_every=2)
    def ao_vivo():
        novos = []
        if S.rodando:
            S.t0 = S.t0 or time.time()
            for _ in range(int(S.taxa * 2)):
                alvo = uid if random.random() < 0.5 else random.choice(list(USUARIOS))
                m = random.choice(LISTA_MUSICAS)
                ms = gravar(alvo, m)
                S.total += 1
                S.lat.append(ms)
                S.por_artista[m.artista] = S.por_artista.get(m.artista, 0) + 1
                novos.append((agora_utc().strftime("%H:%M:%S"), alvo, m.titulo, m.artista, ms))
            S.lat = S.lat[-300:]
            S.feed = (novos[::-1] + S.feed)[:12]
            S.tick += 1

        decorrido = (time.time() - S.t0) if S.t0 else 0
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Reproducoes gravadas", f"{S.total:,}".replace(",", "."), delta=f"+{len(novos)}" if novos else None)
        k2.metric("Vazao efetiva", f"{S.total / decorrido:.1f} /s" if decorrido > 1 else "-")
        k3.metric("Latencia media (ultimas 100)", f"{statistics.mean(S.lat[-100:]):.1f} ms" if S.lat else "-")
        k4.metric("Ultima gravacao", f"{S.lat[-1]:.1f} ms" if S.lat else "-")

        esq, dir_ = st.columns([3, 2])
        with esq:
            st.markdown("##### Retrospectiva de " + f"{USUARIOS[uid]} ({uid}) ao vivo")
            ret = repo.retrospectiva(uid, ANO)
            delta = None if S.min_ant is None else round(ret["minutos_totais"] - S.min_ant, 1)
            S.min_ant = ret["minutos_totais"]
            m1, m2 = st.columns(2)
            m1.metric("Minutos ouvidos em 2026", f"{ret['minutos_totais']:,.1f}".replace(",", "."),
                      delta=f"{delta:+.1f} min" if delta else None)
            m2.metric("Artista no topo", ret["top_artistas"][0]["artista"] if ret["top_artistas"] else "-")
            if ret["top_artistas"]:
                st.altair_chart(barras_h(pd.DataFrame(ret["top_artistas"])[["artista", "vezes"]],
                                         "vezes:Q", "artista:N", "Top 5 artistas (contadores)"),
                                width="stretch")
            if S.lat:
                df = pd.DataFrame({"gravacao": range(len(S.lat)), "ms": S.lat})
                st.altair_chart(alt.Chart(df).mark_line(color=AZUL).encode(
                    x=alt.X("gravacao:Q", title="gravacao #"), y=alt.Y("ms:Q", title="latencia (ms)"))
                    .properties(height=170, title="Latencia por gravacao"), width="stretch")
        with dir_:
            st.graphviz_chart(dot_fluxo(S.total, S.total, bool(S.rodando and S.tick % 2)), width="stretch")
            st.markdown("##### Ultimas reproducoes registradas")
            if S.feed:
                linhas = []
                for i, (hora, u, tit, art, ms) in enumerate(S.feed):
                    cls = "novo" if i < len(novos) else ""
                    linhas.append(f"<div class='{cls}'><span>{tit} · <i>{art}</i> <span class='t'>({u})</span></span>"
                                  f"<span class='t'>{hora} · {ms:.1f} ms</span></div>")
                st.markdown("<div class='feed'>" + "".join(linhas) + "</div>", unsafe_allow_html=True)
            else:
                st.caption("Ligue 'Simular trafego' para ver as gravacoes entrando.")
    ao_vivo()

elif pagina == "Retrospectiva do usuario":
    st.title(f"Retrospectiva {ANO}")
    st.caption(f"Usuario: {USUARIOS[uid]} ({uid})")
    mes = agora_utc().strftime("%Y-%m")
    if st.button("Gerar retrospectiva", type="primary"):
        t0 = time.perf_counter()
        ret = repo.retrospectiva(uid, ANO)
        ms = (time.perf_counter() - t0) * 1000
        ph = st.empty()
        total = ret["minutos_totais"]
        for i in range(1, 26):
            ph.metric("Minutos ouvidos no ano", f"{total * i / 25:,.0f}".replace(",", "."))
            time.sleep(0.04)
        st.caption(f"Consulta concluida em {ms:.1f} ms (2 particoes lidas, ranking feito na aplicacao).")
        e, d = st.columns(2)
        if ret["top_musicas"]:
            dfm = pd.DataFrame(ret["top_musicas"])
            dfm["rotulo"] = dfm["titulo"] + " - " + dfm["artista"]
            e.altair_chart(barras_h(dfm[["rotulo", "vezes"]], "vezes:Q", "rotulo:N", "Top 5 musicas"),
                           width="stretch")
            d.altair_chart(barras_h(pd.DataFrame(ret["top_artistas"])[["artista", "vezes"]], "vezes:Q",
                                    "artista:N", "Top 5 artistas"), width="stretch")
        else:
            st.info("Sem reproducoes para este usuario em 2026.")
    st.markdown(f"##### Ultimas musicas de {mes}")
    limite = st.slider("Quantidade", 5, 50, 20)
    t0 = time.perf_counter()
    linhas = repo.ultimas_do_mes(uid, mes, limite)
    ms = (time.perf_counter() - t0) * 1000
    st.caption(f"Particao (usuario_id, ano_mes), LIMIT {limite}: {ms:.1f} ms")
    st.dataframe(pd.DataFrame([{"quando": r.tocada_em, "titulo": r.titulo, "artista": r.artista,
                                "segundos": r.segundos_ouvidos} for r in linhas]), width="stretch")

elif pagina == "Musica por dia":
    st.title("Quantas vezes a musica tocou por dia")
    mid = st.selectbox("Musica", sorted(MUSICAS), format_func=lambda x: f"{MUSICAS[x].titulo} · {MUSICAS[x].artista}")
    dias = st.slider("Ultimos N dias", 3, 30, 7)
    hoje = agora_utc().date()
    serie = repo.tocadas_por_dia(mid, hoje - timedelta(days=dias), hoje)
    df = pd.DataFrame(serie, columns=["dia", "vezes"])
    base = alt.Chart(df).encode(x=alt.X("dia:T", title=None), y=alt.Y("vezes:Q", title="reproducoes"),
                                tooltip=["dia:T", "vezes:Q"])
    st.altair_chart(base.mark_bar(color=AZUL, cornerRadiusEnd=3) + base.mark_line(color=CINZA, point=True),
                    width="stretch")
    st.caption("Tabela reproducoes_por_musica_dia: particao por musica, uma linha por dia, counter 'vezes'. Sem ALLOW FILTERING.")

elif pagina == "Pergunta 4 (modelagem)":
    st.title("Quem ouviu o artista X?")
    artistas = sorted({m.artista for m in LISTA_MUSICAS})
    artista = st.selectbox("Artista", artistas, index=artistas.index("Djavan") if "Djavan" in artistas else 0)
    st.markdown("**Passo 1.** Tentar a consulta na tabela de historico.")
    if st.button("Executar consulta"):
        try:
            repo.s.execute("SELECT usuario_id FROM reproducoes_por_usuario WHERE artista = %s", (artista,))
            st.warning("Inesperado: a consulta funcionou.")
        except InvalidRequest as e:
            st.error("Cassandra recusou (InvalidRequest):")
            st.code(str(e))
    st.markdown("**Passo 2.** Criar a tabela que responde a essa pergunta e preenche-la a partir dos contadores.")
    if st.button("Criar e preencher usuarios_por_artista"):
        repo.s.execute("CREATE TABLE IF NOT EXISTS usuarios_por_artista ("
                       "artista text, usuario_id text, PRIMARY KEY ((artista), usuario_id))")
        ins = repo.s.prepare("INSERT INTO usuarios_por_artista (artista, usuario_id) VALUES (?, ?)")
        sel = repo.s.prepare("SELECT artista FROM contagem_artistas_por_usuario WHERE usuario_id = ? AND ano = ?")
        n, barra = 0, st.progress(0.0)
        for i, u in enumerate(sorted(USUARIOS), 1):
            for r in repo.s.execute(sel, (u, ANO)):
                repo.s.execute(ins, (r.artista, u))
                n += 1
            barra.progress(i / len(USUARIOS))
        st.success(f"Tabela criada e preenchida com {n} pares (artista, usuario).")
    st.markdown("**Passo 3.** Consultar de novo.")
    if st.button("Consultar usuarios_por_artista"):
        try:
            rows = [r.usuario_id for r in repo.s.execute(
                "SELECT usuario_id FROM usuarios_por_artista WHERE artista = %s", (artista,))]
            st.success(f"{len(rows)} usuarios ouviram {artista}.")
            st.dataframe(pd.DataFrame({"usuario_id": rows, "nome": [USUARIOS.get(u, "") for u in rows]}),
                         width="stretch")
        except InvalidRequest as e:
            st.error(f"A tabela ainda nao existe: {e}")

elif pagina == "Desempenho":
    st.title("Desempenho: gravacao e retrospectiva")
    n = st.slider("Amostras por operacao", 50, 1000, 300, step=50)
    if st.button("Executar benchmark", type="primary"):
        barra = st.progress(0.0, text="Gravando...")
        grav, cons = [], []
        for _ in range(20):  # aquecimento
            gravar(uid, LISTA_MUSICAS[0])
        for i in range(n):
            grav.append(gravar(random.choice(list(USUARIOS)), random.choice(LISTA_MUSICAS)))
            if i % 10 == 0:
                barra.progress(i / (2 * n), text="Gravando...")
        for i in range(n):
            t0 = time.perf_counter()
            repo.retrospectiva(random.choice(list(USUARIOS)), ANO)
            cons.append((time.perf_counter() - t0) * 1000)
            if i % 10 == 0:
                barra.progress(0.5 + i / (2 * n), text="Consultando retrospectivas...")
        barra.progress(1.0, text="Concluido")

        def lin(nome, xs):
            xs = sorted(xs)
            return {"operacao": nome, "amostras": len(xs), "media (ms)": round(statistics.mean(xs), 2),
                    "mediana (ms)": round(statistics.median(xs), 2),
                    "p95 (ms)": round(xs[int(len(xs) * .95) - 1], 2), "max (ms)": round(xs[-1], 2)}
        tabela = pd.DataFrame([lin("Gravacao (RF02)", grav), lin("Retrospectiva (RF04)", cons)])
        st.dataframe(tabela, width="stretch", hide_index=True)
        dfl = pd.concat([pd.DataFrame({"ms": grav, "operacao": "Gravacao"}),
                         pd.DataFrame({"ms": cons, "operacao": "Retrospectiva"})])
        st.altair_chart(alt.Chart(dfl).mark_bar(opacity=0.8).encode(
            x=alt.X("ms:Q", bin=alt.Bin(maxbins=40), title="latencia (ms)"), y=alt.Y("count()", title="amostras"),
            color=alt.Color("operacao:N", scale=alt.Scale(range=[AZUL, CINZA])))
            .properties(height=260, title="Distribuicao das latencias"), width="stretch")
        st.caption("Copie a tabela para a secao 'Resultados de desempenho' do README.")
