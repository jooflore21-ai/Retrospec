"""Painel da Retrospectiva (Apache Cassandra) - Interface Mobile-First & Acessivel (WCAG AA).
Uso (na pasta do projeto):  streamlit run app/painel.py
"""
import html
import math
import pathlib
import random
import statistics
import sys
import time
import types
from datetime import timedelta

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "py"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from cassandra import InvalidRequest  # noqa: E402

from config import ANO, conectar  # noqa: E402
from repositorio import Repositorio, agora_utc  # noqa: E402
from apresentacao import render as render_apresentacao  # noqa: E402

# Paleta validada para contraste WCAG 2.1 AA/AAA sobre fundo claro (#ffffff / #f8fafc)
AZUL = "#16324f"       # Contraste ~12.5:1
TEAL = "#0f766e"       # Contraste ~5.4:1 (substitui cinza de baixo contraste #9aa5b1)
ARDOSIA = "#475569"    # Contraste ~7.5:1 para textos secundarios/bordas
VERM = "#9b2c2c"       # Contraste ~7.7:1 para alertas/erros

SECOES = [
    "Apresentacao",
    "Arquitetura",
    "Ao vivo",
    "Retrospectiva do usuario",
    "Musica por dia",
    "Pergunta 4 (modelagem)",
    "Desempenho",
]
ROTULOS_SECOES = {
    "Apresentacao": "🎤 Apresentação",
    "Arquitetura": "🏗️ Arquitetura",
    "Ao vivo": "📡 Ao vivo",
    "Retrospectiva do usuario": "🎧 Retrospectiva",
    "Musica por dia": "📅 Música por dia",
    "Pergunta 4 (modelagem)": "🧩 Pergunta 4",
    "Desempenho": "⚡ Desempenho",
}

st.set_page_config(
    page_title="Retrospectiva | Cassandra",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
/* ---------- Mobile-first layout & tipografia ---------- */
.block-container {
    padding: 3.5rem 0.9rem 3.5rem;
    max-width: 1200px;
}
@media (min-width: 768px) {
    .block-container {
        padding: 3.5rem 2rem 3rem;
    }
}
hr {
    margin: 0.9rem 0 !important;
}

h1, h2, h3 {
    color: #0f172a;
    letter-spacing: -0.01em;
    line-height: 1.25;
}
h1 { font-size: 1.55rem; }
h2 { font-size: 1.25rem; }
h3 { font-size: 1.08rem; }
@media (min-width: 768px) {
    h1 { font-size: 2rem; }
    h2 { font-size: 1.45rem; }
}

/* ---------- Acessibilidade: alvos de toque >= 44px e foco visivel ---------- */
button[kind],
div[data-baseweb="select"] > div,
div[role="radiogroup"] label {
    min-height: 44px !important;
}
button:focus-visible,
[tabindex]:focus-visible,
input:focus-visible,
select:focus-visible {
    outline: 3px solid #1d4ed8 !important;
    outline-offset: 2px !important;
}

/* ---------- Cabecalho Mobile-First ---------- */
.app-banner {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 5px solid #16324f;
    border-radius: 12px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.75rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
@media (min-width: 640px) {
    .app-banner {
        flex-direction: row;
        align-items: center;
        justify-content: space-between;
        padding: 1rem 1.25rem;
    }
}
.app-banner__title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #0f172a;
    margin: 0;
}
.app-banner__sub {
    font-size: 0.88rem;
    color: #475569;
    margin: 0.15rem 0 0;
}
.badge-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
}
.badge {
    display: inline-flex;
    align-items: center;
    padding: 0.22rem 0.6rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    background: #eef2f6;
    color: #16324f;
    border: 1px solid #cbd5e1;
    white-space: nowrap;
}
.badge--ok {
    background: #ecfdf5;
    color: #065f46;
    border-color: #a7f3d0;
}

/* ---------- Grade de KPIs responsiva (2x2 no celular, 4 col no desktop) ---------- */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.65rem;
    margin: 0.65rem 0 1rem;
}
@media (min-width: 768px) {
    .kpi-grid {
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.9rem;
    }
}
.kpi-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 0.75rem 0.85rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.kpi-card__label {
    font-size: 0.8rem;
    font-weight: 600;
    color: #475569;
    margin-bottom: 0.25rem;
}
.kpi-card__val {
    font-size: 1.3rem;
    font-weight: 700;
    color: #0f172a;
    font-variant-numeric: tabular-nums;
    line-height: 1.2;
    overflow-wrap: anywhere;
}
@media (min-width: 768px) {
    .kpi-card__val { font-size: 1.5rem; }
}
.kpi-card__delta {
    display: inline-block;
    margin-top: 0.3rem;
    font-size: 0.76rem;
    font-weight: 600;
    color: #065f46;
    background: #ecfdf5;
    border: 1px solid #a7f3d0;
    padding: 0.1rem 0.45rem;
    border-radius: 999px;
}

/* ---------- Hero Card "Wrapped" (Retrospectiva) ---------- */
@keyframes cardReveal {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
}
.wrapped-hero {
    background: linear-gradient(135deg, #0f2942 0%, #16324f 58%, #0f766e 100%);
    color: #ffffff;
    border-radius: 14px;
    padding: 1.15rem 1.1rem;
    margin: 0.6rem 0 1rem;
    animation: cardReveal 0.35s ease-out;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.14);
}
@media (min-width: 768px) {
    .wrapped-hero { padding: 1.5rem 1.75rem; }
}
.wrapped-hero__eyebrow {
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #e2e8f0;
    font-weight: 600;
}
.wrapped-hero__big {
    font-size: 2.1rem;
    font-weight: 800;
    line-height: 1.1;
    margin: 0.25rem 0;
    font-variant-numeric: tabular-nums;
}
@media (min-width: 768px) {
    .wrapped-hero__big { font-size: 2.75rem; }
}
.wrapped-hero__grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 0.65rem;
    margin-top: 0.9rem;
    padding-top: 0.85rem;
    border-top: 1px solid rgba(255, 255, 255, 0.22);
}
@media (min-width: 640px) {
    .wrapped-hero__grid {
        grid-template-columns: repeat(3, minmax(0, 1fr));
    }
}
.wrapped-stat__k {
    font-size: 0.76rem;
    color: #e2e8f0;
}
.wrapped-stat__v {
    font-size: 1rem;
    font-weight: 700;
    color: #ffffff;
    overflow-wrap: anywhere;
}

/* ---------- Cards de Modelagem (Arquitetura Mobile-First) ---------- */
.schema-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 0.7rem;
    margin: 0.75rem 0 1rem;
}
@media (min-width: 640px) {
    .schema-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (min-width: 1024px) {
    .schema-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
.schema-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 0.85rem 0.95rem;
}
.schema-card--missing {
    border: 1.5px dashed #9b2c2c;
    background: #fff5f5;
}
.schema-card__q {
    font-size: 0.86rem;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 0.35rem;
}
.schema-card--missing .schema-card__q {
    color: #9b2c2c;
}
.schema-card__tbl {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.82rem;
    font-weight: 700;
    color: #16324f;
    background: #f1f5f9;
    padding: 0.18rem 0.45rem;
    border-radius: 5px;
    display: inline-block;
    margin-bottom: 0.35rem;
    word-break: break-all;
}
.schema-card--missing .schema-card__tbl {
    color: #9b2c2c;
    background: #fee2e2;
}
.schema-card__pk {
    font-size: 0.8rem;
    color: #475569;
    line-height: 1.35;
}

/* ---------- Feed Ao Vivo Acessivel ---------- */
.feed-list {
    list-style: none;
    padding: 0;
    margin: 0.35rem 0 0;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    background: #ffffff;
    overflow: hidden;
}
.feed-item {
    padding: 0.65rem 0.85rem;
    border-bottom: 1px solid #e2e8f0;
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
}
.feed-item:last-child { border-bottom: none; }
@media (min-width: 640px) {
    .feed-item {
        flex-direction: row;
        justify-content: space-between;
        align-items: center;
        gap: 0.75rem;
    }
}
.feed-item__main {
    font-size: 0.9rem;
    color: #0f172a;
    min-width: 0;
    overflow-wrap: anywhere;
}
.feed-item__meta {
    font-size: 0.8rem;
    color: #475569;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}
@keyframes entra {
    from { opacity: 0; transform: translateX(-12px); background: #e0f2fe; }
    to { opacity: 1; transform: none; background: #ffffff; }
}
.novo { animation: entra 0.7s ease-out; }

/* ---------- Stepper da Pergunta 4 ---------- */
.step-header {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    margin: 0.4rem 0 0.25rem;
}
.step-num {
    width: 28px;
    height: 28px;
    border-radius: 999px;
    background: #16324f;
    color: #ffffff;
    font-weight: 700;
    font-size: 0.85rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

/* ---------- Container rolavel para diagramas largos no celular ---------- */
[data-testid="stGraphVizChart"] {
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 0.5rem;
}

[data-testid="stMetric"] {
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 10px 14px;
    background: #ffffff;
}

/* ---------- Respeito estrito a prefers-reduced-motion (WCAG 2.3.3) ---------- */
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Conectando ao Apache Cassandra...")
def get_repo():
    _, session = conectar(tentativas=4, espera=2)
    return Repositorio(session)


@st.cache_data(ttl=30, show_spinner=False)
def carregar_catalogo():
    r = get_repo()
    usuarios = {u.usuario_id: u.nome for u in r.listar_usuarios()}
    # Converte Row dinamico do cassandra-driver para dict puro (serializavel por st.cache_data)
    musicas = [
        {
            "musica_id": m.musica_id,
            "titulo": m.titulo,
            "artista": m.artista,
            "genero": m.genero,
            "duracao_seg": m.duracao_seg,
        }
        for m in r.listar_musicas()
    ]
    return usuarios, musicas


# ------------------------------------------------------------------ conexao resiliente
try:
    repo = get_repo()
    USUARIOS, _musicas_raw = carregar_catalogo()
    LISTA_MUSICAS = [types.SimpleNamespace(**m) for m in _musicas_raw]
except Exception:
    st.error("Não foi possível conectar ao Apache Cassandra em `localhost:9042`.")
    st.markdown(
        "**Como iniciar o ambiente local:**\n"
        "```powershell\n"
        "docker compose up -d\n"
        "python py/aplicar_schema.py cql/01_schema.cql\n"
        "python py/gerar_dados.py\n"
        "```"
    )
    if st.button("🔄 Tentar reconectar", type="primary"):
        st.cache_resource.clear()
        st.cache_data.clear()
        st.rerun()
    st.stop()

MUSICAS = {m.musica_id: m for m in LISTA_MUSICAS}
if not USUARIOS or not LISTA_MUSICAS:
    st.warning("O banco está conectado, mas ainda não possui dados de demonstração.")
    st.markdown("Execute `python gerar_dados.py` dentro da pasta `py/` e recarregue abaixo.")
    if st.button("↻ Recarregar catálogo", type="primary"):
        st.cache_data.clear()
        st.rerun()
    st.stop()

# ------------------------------------------------------------------ estado da sessao
S = st.session_state
DEFAULTS = dict(
    total=0,
    lat=[],
    feed=[],
    por_artista={},
    tempo_ativo=0.0,
    ultimo_tick=None,
    tick=0,
    rodando=False,
    min_ant=None,
    uid_ant=None,
    ret_cache=None,
)
for k, v in DEFAULTS.items():
    S.setdefault(k, v)


# ------------------------------------------------------------------ helpers de UI e graficos
def esc(valor) -> str:
    """Escapa strings dinamicas antes de interpolar em HTML customizado (previne XSS)."""
    return html.escape(str(valor), quote=True)


def fmt_num(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_int(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def render_kpis(itens: list[tuple[str, str, str | None]]):
    """Renderiza grade responsiva de KPIs (2 colunas no mobile, 4 no desktop)."""
    cards = []
    for rotulo, valor, delta in itens:
        delta_html = f"<span class='kpi-card__delta'>▲ {esc(delta)}</span>" if delta else ""
        cards.append(
            f"<div class='kpi-card'>"
            f"<div class='kpi-card__label'>{esc(rotulo)}</div>"
            f"<div class='kpi-card__val'>{esc(valor)}</div>"
            f"{delta_html}"
            f"</div>"
        )
    st.markdown("<div class='kpi-grid'>" + "".join(cards) + "</div>", unsafe_allow_html=True)


def barras_h(df: pd.DataFrame, x: str, y: str, titulo: str, cor: str = AZUL):
    return (
        alt.Chart(df)
        .mark_bar(color=cor, cornerRadiusEnd=4)
        .encode(
            x=alt.X(x, title=None),
            y=alt.Y(y, sort="-x", title=None, axis=alt.Axis(labelLimit=190)),
            tooltip=list(df.columns),
        )
        .properties(height=max(165, 38 * len(df)), title=titulo)
    )


def dot_modelo(direcao: str = "TB") -> str:
    return f"""digraph G {{ rankdir={direcao}; bgcolor="transparent"; nodesep=0.32; ranksep=0.75;
    node [fontname="Helvetica", fontsize=11, shape=box, style="rounded,filled", fillcolor="#f8fafc", color="#475569", fontcolor="#0f172a"];
    edge [color="#16324f", arrowsize=0.8, penwidth=1.4];
    q1 [label="P1 · Ultimas N musicas\\nouvidas no mes?", shape=note, fillcolor="#ffffff"];
    q2 [label="P2a · Top musicas\\ndo ano?", shape=note, fillcolor="#ffffff"];
    q3 [label="P2b · Top artistas e\\nminutos do ano?", shape=note, fillcolor="#ffffff"];
    q4 [label="P3 · Quantas vezes a musica\\ntocou por dia?", shape=note, fillcolor="#ffffff"];
    q5 [label="P4 · Quem ouviu o\\nartista X?", shape=note, fillcolor="#fff5f5", color="#9b2c2c", fontcolor="#9b2c2c"];
    t1 [label="reproducoes_por_usuario\\nPK ((usuario_id, ano_mes), tocada_em DESC)"];
    t2 [label="contagem_musicas_por_usuario\\nPK ((usuario_id, ano), musica_id)\\ncounters: vezes, segundos"];
    t3 [label="contagem_artistas_por_usuario\\nPK ((usuario_id, ano), artista)\\ncounters: vezes, segundos"];
    t4 [label="reproducoes_por_musica_dia\\nPK ((musica_id), dia)\\ncounter: vezes"];
    t5 [label="usuarios_por_artista\\nPK ((artista), usuario_id)\\n(criada sob demanda na Pergunta 4)", style="rounded,dashed,filled", fillcolor="#fff5f5", color="#9b2c2c", fontcolor="#9b2c2c"];
    q1->t1; q2->t2; q3->t3; q4->t4; q5->t5 [color="#9b2c2c", style=dashed]; }}"""


def dot_fluxo(n_hist, n_cont, pulso: bool, direcao: str = "TB") -> str:
    pw = "3.0" if pulso else "1.5"
    cor_aresta = TEAL if pulso else AZUL
    return f"""digraph G {{ rankdir={direcao}; bgcolor="transparent"; nodesep=0.25; ranksep=0.6;
    node [fontname="Helvetica", fontsize=10, shape=box, style="rounded,filled", fillcolor="#f8fafc", color="#475569", fontcolor="#0f172a"];
    edge [color="{cor_aresta}", penwidth={pw}, arrowsize=0.75];
    app [label="Aplicacao\\nregistrar_reproducao()", fillcolor="#16324f", fontcolor="#ffffff", color="#16324f"];
    b1 [label="INSERT historico", shape=ellipse, fillcolor="#ffffff"];
    b2 [label="BatchType.COUNTER", shape=ellipse, fillcolor="#ffffff"];
    t1 [label="reproducoes_por_usuario\\n{n_hist} gravacoes"];
    t2 [label="contagem_musicas_por_usuario\\n{n_cont} incrementos"];
    t3 [label="contagem_artistas_por_usuario\\n{n_cont} incrementos"];
    t4 [label="reproducoes_por_musica_dia\\n{n_cont} incrementos"];
    app->b1; app->b2; b1->t1; b2->t2; b2->t3; b2->t4; }}"""


def gravar(uid_alvo: str, musica) -> float:
    seg = int(musica.duracao_seg * random.uniform(0.4, 1.0))
    t0 = time.perf_counter()
    repo.registrar_reproducao(uid_alvo, musica, agora_utc(), seg)
    return (time.perf_counter() - t0) * 1000


def _resetar_delta_usuario():
    S.min_ant = None
    S.ret_cache = None


# ------------------------------------------------------------------ cabecalho & navegacao mobile-first
st.markdown(
    f"""
    <header class="app-banner" role="banner">
        <div>
            <p class="app-banner__title">🎵 Retrospectiva {ANO} · Apache Cassandra</p>
            <p class="app-banner__sub">Streaming em tempo real e modelagem orientada a consultas</p>
        </div>
        <div class="badge-row" aria-label="Status da arquitetura">
            <span class="badge badge--ok">● Cluster ativo</span>
            <span class="badge">1 nó · RF = 1</span>
            <span class="badge">0 ALLOW FILTERING</span>
        </div>
    </header>
    """,
    unsafe_allow_html=True,
)

pagina = st.pills(
    "Seção do painel",
    SECOES,
    default=SECOES[0],
    selection_mode="single",
    required=True,
    wrap=True,
    format_func=lambda s: ROTULOS_SECOES[s],
    label_visibility="collapsed",
)

# Barra de contexto inline (acessivel com o polegar no mobile sem abrir gaveta lateral)
ctx1, ctx2 = st.columns([3, 1], vertical_alignment="bottom")
with ctx1:
    uid = st.selectbox(
        "Usuário em foco",
        sorted(USUARIOS),
        format_func=lambda x: f"{x} · {USUARIOS[x]}",
        on_change=_resetar_delta_usuario,
    )
with ctx2:
    if st.button("↻ Atualizar lista", width="stretch", help="Recarrega usuários e músicas cadastrados via cqlsh"):
        st.cache_data.clear()
        st.rerun()

if S.uid_ant != uid:
    S.uid_ant = uid
    S.min_ant = None

# Sidebar opcional mantida enxuta como apoio rapido para apresentacao em desktop
with st.sidebar:
    st.markdown("### Guia rápido")
    st.caption("Apache Cassandra 5.0 · SimpleStrategy · RF = 1")
    st.markdown(
        f"- **Usuários no catálogo:** {len(USUARIOS)}\n"
        f"- **Músicas no catálogo:** {len(LISTA_MUSICAS)}\n"
        f"- **Ano de referência:** {ANO}"
    )
    st.caption("Dica: a navegação principal e o seletor de usuário ficam no topo para facilitar o uso no celular.")

st.divider()

# ================================================================== 1. ARQUITETURA
if pagina == "Apresentacao":
    render_apresentacao(repo, USUARIOS, MUSICAS, uid, ANO)

# ================================================================== 1. ARQUITETURA
elif pagina == "Arquitetura":
    st.title("Uma tabela por pergunta")
    st.markdown(
        "No Cassandra a modelagem nasce das consultas: **cada pergunta tem sua própria tabela** "
        "e os dados se repetem de propósito para garantir leitura em **uma única partição**."
    )

    # Cards mobile-first escaneaveis em telas estreitas e projetores
    st.markdown(
        """
        <section class="schema-grid" aria-label="Mapeamento entre perguntas e tabelas">
            <article class="schema-card">
                <div class="schema-card__q">1. Últimas N músicas do mês? (RF03)</div>
                <span class="schema-card__tbl">reproducoes_por_usuario</span>
                <div class="schema-card__pk"><b>Partição:</b> (usuario_id, ano_mes)<br><b>Ordem:</b> tocada_em DESC</div>
            </article>
            <article class="schema-card">
                <div class="schema-card__q">2a. Top 5 músicas do ano? (RF04)</div>
                <span class="schema-card__tbl">contagem_musicas_por_usuario</span>
                <div class="schema-card__pk"><b>Partição:</b> (usuario_id, ano) · <b>Cluster:</b> musica_id<br><b>Counters:</b> vezes, segundos</div>
            </article>
            <article class="schema-card">
                <div class="schema-card__q">2b. Top 5 artistas e minutos? (RF04)</div>
                <span class="schema-card__tbl">contagem_artistas_por_usuario</span>
                <div class="schema-card__pk"><b>Partição:</b> (usuario_id, ano) · <b>Cluster:</b> artista<br><b>Counters:</b> vezes, segundos</div>
            </article>
            <article class="schema-card">
                <div class="schema-card__q">3. Execuções da música por dia? (RF05)</div>
                <span class="schema-card__tbl">reproducoes_por_musica_dia</span>
                <div class="schema-card__pk"><b>Partição:</b> musica_id · <b>Cluster:</b> dia<br><b>Counter:</b> vezes</div>
            </article>
            <article class="schema-card">
                <div class="schema-card__q">Catálogo base (RF01)</div>
                <span class="schema-card__tbl">usuarios · musicas</span>
                <div class="schema-card__pk"><b>Chaves:</b> usuario_id e musica_id<br>Leitura direta O(1) por chave primária</div>
            </article>
            <article class="schema-card schema-card--missing">
                <div class="schema-card__q">4. Quem ouviu o artista X? (Pergunta 4)</div>
                <span class="schema-card__tbl">usuarios_por_artista</span>
                <div class="schema-card__pk"><b>Não existe inicialmente!</b><br>Criada na aba <i>Pergunta 4</i> com PK ((artista), usuario_id).</div>
            </article>
        </section>
        """,
        unsafe_allow_html=True,
    )

    orientacao = st.segmented_control(
        "Orientação dos diagramas",
        options=["TB", "LR"],
        default="TB",
        format_func=lambda v: "📱 Vertical (Mobile)" if v == "TB" else "🖥️ Horizontal (Projetor)",
    ) or "TB"

    st.subheader("Diagrama Pergunta → Tabela")
    st.graphviz_chart(dot_modelo(orientacao), width="stretch")

    st.subheader("Caminho de uma gravação (RF02)")
    st.graphviz_chart(dot_fluxo("1", "1", False, orientacao), width="stretch")
    st.caption(
        "Nota técnica: colunas `counter` não podem compartilhar o mesmo batch com `INSERT` regular; "
        "por isso `Repositorio.registrar_reproducao()` executa o `INSERT` do histórico seguido de um `BatchType.COUNTER`."
    )

# ================================================================== 2. AO VIVO
elif pagina == "Ao vivo":
    st.title("Gravação em tempo real (RF06)")

    c1, c2, c3 = st.columns([1.2, 2, 1.3], vertical_alignment="bottom")
    novo_estado = c1.toggle("Simular tráfego", value=S.rodando)
    if novo_estado != S.rodando:
        S.rodando = novo_estado
        S.ultimo_tick = time.perf_counter() if S.rodando else None
        st.rerun()

    S.taxa = c2.slider("Reproduções por segundo", 1, 40, S.get("taxa", 8))
    if c3.button("Zerar sessão", width="stretch"):
        S.total, S.lat, S.feed, S.por_artista = 0, [], [], {}
        S.tempo_ativo, S.ultimo_tick, S.min_ant = 0.0, (time.perf_counter() if S.rodando else None), None
        st.rerun()

    intervalo_frag = 2 if S.rodando else None

    @st.fragment(run_every=intervalo_frag)
    def ao_vivo():
        novos = []
        if S.rodando:
            agora_perf = time.perf_counter()
            if S.ultimo_tick is not None:
                S.tempo_ativo += max(0.0, agora_perf - S.ultimo_tick)
            S.ultimo_tick = agora_perf

            t_inicio_lote = time.perf_counter()
            for _ in range(int(S.taxa * 2)):
                alvo = uid if random.random() < 0.5 else random.choice(list(USUARIOS))
                m = random.choice(LISTA_MUSICAS)
                ms = gravar(alvo, m)
                S.total += 1
                S.lat.append(ms)
                S.por_artista[m.artista] = S.por_artista.get(m.artista, 0) + 1
                novos.append((agora_utc().strftime("%H:%M:%S"), alvo, m.titulo, m.artista, ms))
                # Evita empilhar reruns no mobile caso o banco demore mais que a janela de 2s
                if time.perf_counter() - t_inicio_lote > 1.65:
                    break

            S.tempo_ativo += time.perf_counter() - t_inicio_lote
            S.ultimo_tick = time.perf_counter()
            S.lat = S.lat[-300:]
            S.feed = (novos[::-1] + S.feed)[:10]
            S.tick += 1

        vazao_txt = f"{fmt_num(S.total / S.tempo_ativo, 1)} /s" if S.tempo_ativo > 0.5 else "—"
        lat_med_txt = f"{fmt_num(statistics.mean(S.lat[-100:]), 1)} ms" if S.lat else "—"
        lat_ult_txt = f"{fmt_num(S.lat[-1], 1)} ms" if S.lat else "—"

        render_kpis([
            ("Reproduções gravadas", fmt_int(S.total), f"+{len(novos)} agora" if novos else None),
            ("Vazão efetiva", vazao_txt, "Ativo" if S.rodando else None),
            ("Latência média (100 últ.)", lat_med_txt, None),
            ("Última gravação", lat_ult_txt, None),
        ])

        esq, dir_ = st.columns([3, 2])
        with esq:
            st.subheader(f"Retrospectiva ao vivo · {USUARIOS[uid]} ({uid})")
            ret = repo.retrospectiva(uid, ANO)
            delta = None if S.min_ant is None else round(ret["minutos_totais"] - S.min_ant, 1)
            S.min_ant = ret["minutos_totais"]

            render_kpis([
                (
                    f"Minutos em {ANO}",
                    f"{fmt_num(ret['minutos_totais'], 1)} min",
                    f"+{fmt_num(delta, 1)} min" if delta and delta > 0 else None,
                ),
                ("Artista #1", ret["top_artistas"][0]["artista"] if ret["top_artistas"] else "—", None),
                ("Música #1", ret["top_musicas"][0]["titulo"] if ret["top_musicas"] else "—", None),
                (
                    "Execuções do Top 1",
                    f"{ret['top_artistas'][0]['vezes']}x" if ret["top_artistas"] else "0x",
                    None,
                ),
            ])

            if ret["top_artistas"]:
                df_art = pd.DataFrame(ret["top_artistas"])[["artista", "vezes"]]
                st.altair_chart(
                    barras_h(df_art, "vezes:Q", "artista:N", "Top 5 artistas (contadores em tempo real)"),
                    width="stretch",
                    alt=f"Gráfico de barras com os 5 artistas mais ouvidos por {USUARIOS[uid]}",
                )
            if S.lat:
                df_lat = pd.DataFrame({"gravacao": range(1, len(S.lat) + 1), "ms": S.lat})
                grafico_lat = (
                    alt.Chart(df_lat)
                    .mark_line(color=TEAL, strokeWidth=2)
                    .encode(
                        x=alt.X("gravacao:Q", title="Amostra recente"),
                        y=alt.Y("ms:Q", title="Latência (ms)"),
                        tooltip=["gravacao:Q", alt.Tooltip("ms:Q", format=".2f")],
                    )
                    .properties(height=180, title="Latência por gravação (ms)")
                )
                st.altair_chart(
                    grafico_lat,
                    width="stretch",
                    alt="Gráfico de linha mostrando a latência em milissegundos das gravações recentes",
                )

        with dir_:
            st.subheader("Fluxo de escrita e feed")
            st.graphviz_chart(
                dot_fluxo(fmt_int(S.total), fmt_int(S.total), bool(S.rodando and S.tick % 2), "TB"),
                width="stretch",
            )
            st.markdown("**Últimas reproduções registradas**")
            if S.feed:
                itens_html = []
                for i, (hora, u, tit, art, ms) in enumerate(S.feed):
                    cls = "feed-item novo" if i < len(novos) else "feed-item"
                    itens_html.append(
                        f"<li class='{cls}'>"
                        f"<span class='feed-item__main'><b>{esc(tit)}</b> · {esc(art)} "
                        f"<span class='feed-item__meta'>({esc(u)})</span></span>"
                        f"<span class='feed-item__meta'>{esc(hora)} UTC · {ms:.1f} ms</span>"
                        f"</li>"
                    )
                st.markdown(
                    "<ul class='feed-list' role='log' aria-live='polite' aria-relevant='additions' "
                    "aria-label='Últimas reproduções gravadas'>" + "".join(itens_html) + "</ul>",
                    unsafe_allow_html=True,
                )
            else:
                st.info("Ative **Simular tráfego** acima para acompanhar as gravações entrando em tempo real.")

    ao_vivo()

# ================================================================== 3. RETROSPECTIVA DO USUARIO
elif pagina == "Retrospectiva do usuario":
    st.title(f"Retrospectiva {ANO}")
    st.caption(f"Usuário selecionado: **{USUARIOS[uid]}** (`{uid}`)")

    gerar_clicado = st.button("✨ Gerar retrospectiva", type="primary")
    if gerar_clicado or S.ret_cache is None or S.ret_cache[0] != uid:
        t0 = time.perf_counter()
        ret_dados = repo.retrospectiva(uid, ANO)
        ms_ret = (time.perf_counter() - t0) * 1000
        S.ret_cache = (uid, ret_dados, ms_ret)

    _, ret, ms = S.ret_cache
    total_min = ret["minutos_totais"]
    horas_eq = total_min / 60.0
    top_art_nome = ret["top_artistas"][0]["artista"] if ret["top_artistas"] else "Nenhum registro"
    top_mus_nome = (
        f"{ret['top_musicas'][0]['titulo']} · {ret['top_musicas'][0]['artista']}"
        if ret["top_musicas"]
        else "Nenhum registro"
    )

    st.markdown(
        f"""
        <section class="wrapped-hero" aria-label="Resumo anual de {esc(USUARIOS[uid])}">
            <div class="wrapped-hero__eyebrow">Resumo anual · {esc(USUARIOS[uid])} ({esc(uid)})</div>
            <div class="wrapped-hero__big">{esc(fmt_num(total_min, 1))} minutos</div>
            <div class="wrapped-stat__k">Equivalente a {esc(fmt_num(horas_eq, 1))} horas de música em {ANO} · consulta em {ms:.1f} ms</div>
            <div class="wrapped-hero__grid">
                <div>
                    <div class="wrapped-stat__k">Artista mais ouvido</div>
                    <div class="wrapped-stat__v">🏆 {esc(top_art_nome)}</div>
                </div>
                <div>
                    <div class="wrapped-stat__k">Música mais tocada</div>
                    <div class="wrapped-stat__v">🎵 {esc(top_mus_nome)}</div>
                </div>
                <div>
                    <div class="wrapped-stat__k">Leitura no Cassandra</div>
                    <div class="wrapped-stat__v">⚡ 2 partições ({ms:.1f} ms)</div>
                </div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    if ret["top_musicas"]:
        e, d = st.columns(2)
        dfm = pd.DataFrame(ret["top_musicas"])
        dfm["rotulo"] = dfm["titulo"] + " · " + dfm["artista"]
        e.altair_chart(
            barras_h(dfm[["rotulo", "vezes", "minutos"]], "vezes:Q", "rotulo:N", "Top 5 músicas", AZUL),
            width="stretch",
            alt=f"Top 5 músicas mais ouvidas por {USUARIOS[uid]} em {ANO}",
        )
        dfa = pd.DataFrame(ret["top_artistas"])[["artista", "vezes", "minutos"]]
        d.altair_chart(
            barras_h(dfa, "vezes:Q", "artista:N", "Top 5 artistas", TEAL),
            width="stretch",
            alt=f"Top 5 artistas mais ouvidos por {USUARIOS[uid]} em {ANO}",
        )
    else:
        st.info(f"Ainda não há reproduções contabilizadas para **{USUARIOS[uid]}** em {ANO}.")

    st.divider()
    st.subheader("Histórico mensal recente (RF03)")

    mes_atual = agora_utc().strftime("%Y-%m")
    meses_opcoes = sorted({mes_atual, *[f"{ANO}-{m:02d}" for m in range(1, 13)]}, reverse=True)

    f1, f2 = st.columns([1, 2])
    mes = f1.selectbox("Mês (partição `ano_mes`)", meses_opcoes, index=meses_opcoes.index(mes_atual))
    limite = f2.slider("Últimas N reproduções", 5, 50, 20)

    t0 = time.perf_counter()
    linhas = repo.ultimas_do_mes(uid, mes, limite)
    ms_hist = (time.perf_counter() - t0) * 1000
    st.caption(
        f"Partição lida: `(usuario_id='{uid}', ano_mes='{mes}')` · `LIMIT {limite}` · **{ms_hist:.1f} ms**"
    )

    if linhas:
        df_hist = pd.DataFrame([
            {
                "Quando (UTC)": r.tocada_em.strftime("%d/%m/%Y %H:%M:%S"),
                "Música": r.titulo,
                "Artista": r.artista,
                "Ouvido (s)": r.segundos_ouvidos,
            }
            for r in linhas
        ])
        st.dataframe(
            df_hist,
            width="stretch",
            hide_index=True,
            column_config={
                "Ouvido (s)": st.column_config.NumberColumn("Ouvido (s)", format="%d s"),
            },
            alt=f"Tabela com as últimas {len(linhas)} músicas ouvidas por {USUARIOS[uid]} em {mes}",
        )
    else:
        st.info(
            f"Nenhuma reprodução encontrada para **{USUARIOS[uid]}** em **{mes}**. "
            "Experimente selecionar outro mês acima ou ativar o tráfego na aba **Ao vivo**."
        )

# ================================================================== 4. MUSICA POR DIA
elif pagina == "Musica por dia":
    st.title("Execuções da música por dia (RF05)")

    c_m, c_d = st.columns([2, 1])
    mid = c_m.selectbox(
        "Selecione a música",
        sorted(MUSICAS),
        format_func=lambda x: f"{MUSICAS[x].titulo} · {MUSICAS[x].artista} ({x})",
    )
    dias = c_d.slider("Janela (últimos N dias)", 3, 30, 7)

    hoje = agora_utc().date()
    inicio = hoje - timedelta(days=dias - 1)
    serie = repo.tocadas_por_dia(mid, inicio, hoje)
    df = pd.DataFrame(serie, columns=["dia", "vezes"])

    total_periodo = int(df["vezes"].sum())
    pico_row = df.loc[df["vezes"].idxmax()]
    media_dia = total_periodo / len(df)

    render_kpis([
        ("Total no período", f"{fmt_int(total_periodo)}x", None),
        ("Média diária", f"{fmt_num(media_dia, 1)} /dia", None),
        ("Pico diário", f"{int(pico_row['vezes'])}x", pico_row["dia"].strftime("%d/%m")),
        ("Duração da faixa", f"{MUSICAS[mid].duracao_seg} s", MUSICAS[mid].genero),
    ])

    df["dia_str"] = df["dia"].apply(lambda d: d.strftime("%d/%m"))
    base = alt.Chart(df).encode(
        x=alt.X("dia:T", title="Data", axis=alt.Axis(format="%d/%m")),
        y=alt.Y("vezes:Q", title="Reproduções"),
        tooltip=[alt.Tooltip("dia:T", title="Data", format="%d/%m/%Y"), alt.Tooltip("vezes:Q", title="Vezes")],
    )
    grafico_dia = (
        base.mark_bar(color=AZUL, cornerRadiusEnd=4, size=22)
        + base.mark_line(color=TEAL, strokeWidth=2.5, point=alt.OverlayMarkDef(color=TEAL, size=65))
    ).properties(height=280, title=f"{MUSICAS[mid].titulo} — {MUSICAS[mid].artista}")

    st.altair_chart(
        grafico_dia,
        width="stretch",
        alt=f"Série diária de reproduções da música {MUSICAS[mid].titulo} nos últimos {dias} dias",
    )
    st.caption(
        "Tabela `reproducoes_por_musica_dia`: partição por `musica_id`, agrupamento ordenado por `dia`, "
        "contador `vezes`. Zero `ALLOW FILTERING`."
    )

# ================================================================== 5. PERGUNTA 4 (MODELAGEM)
elif pagina == "Pergunta 4 (modelagem)":
    st.title("Quem ouviu o artista X?")
    st.markdown(
        "Demonstração prática da regra de ouro do Cassandra: **quando surge uma nova pergunta de negócio "
        "cuja chave não é chave de partição, cria-se uma nova tabela orientada a essa consulta**."
    )

    artistas = sorted({m.artista for m in LISTA_MUSICAS})
    artista = st.selectbox("Escolha o artista", artistas, index=artistas.index("Djavan") if "Djavan" in artistas else 0)

    with st.container(border=True):
        st.markdown(
            "<div class='step-header'><span class='step-num'>1</span>"
            "<b>Tentar filtrar direto na tabela de histórico</b></div>",
            unsafe_allow_html=True,
        )
        st.caption(f"Consulta tentada: `SELECT usuario_id FROM reproducoes_por_usuario WHERE artista = '{artista}';`")
        if st.button("Executar consulta na tabela errada", key="p4_passo1"):
            try:
                repo.s.execute("SELECT usuario_id FROM reproducoes_por_usuario WHERE artista = %s", (artista,))
                st.warning("Inesperado: a consulta retornou sem erro.")
            except InvalidRequest as e:
                st.error("O Cassandra recusou a consulta para evitar varredura completa do cluster (`InvalidRequest`):")
                st.code(str(e), language="text")

    with st.container(border=True):
        st.markdown(
            "<div class='step-header'><span class='step-num'>2</span>"
            "<b>Criar e popular a tabela orientada à nova pergunta</b></div>",
            unsafe_allow_html=True,
        )
        st.caption("Nova tabela: `usuarios_por_artista` com `PRIMARY KEY ((artista), usuario_id)`.")
        if st.button("Criar e preencher usuarios_por_artista", key="p4_passo2", type="primary"):
            repo.s.execute(
                "CREATE TABLE IF NOT EXISTS usuarios_por_artista ("
                "artista text, usuario_id text, PRIMARY KEY ((artista), usuario_id))"
            )
            ins = repo.s.prepare("INSERT INTO usuarios_por_artista (artista, usuario_id) VALUES (?, ?)")
            sel = repo.s.prepare("SELECT artista FROM contagem_artistas_por_usuario WHERE usuario_id = ? AND ano = ?")
            n, barra = 0, st.progress(0.0, text="Preenchendo projeção por artista...")
            for i, u in enumerate(sorted(USUARIOS), 1):
                for r in repo.s.execute(sel, (u, ANO)):
                    repo.s.execute(ins, (r.artista, u))
                    n += 1
                barra.progress(i / len(USUARIOS), text=f"Processando usuário {i}/{len(USUARIOS)}...")
            barra.empty()
            st.success(f"Tabela `usuarios_por_artista` pronta com **{fmt_int(n)}** pares `(artista, usuario_id)`.")

    with st.container(border=True):
        st.markdown(
            "<div class='step-header'><span class='step-num'>3</span>"
            "<b>Consultar diretamente pela chave de partição</b></div>",
            unsafe_allow_html=True,
        )
        st.caption(f"Consulta otimizada: `SELECT usuario_id FROM usuarios_por_artista WHERE artista = '{artista}';`")
        if st.button("Consultar usuarios_por_artista", key="p4_passo3"):
            try:
                t0 = time.perf_counter()
                rows = [
                    r.usuario_id
                    for r in repo.s.execute(
                        "SELECT usuario_id FROM usuarios_por_artista WHERE artista = %s", (artista,)
                    )
                ]
                ms_p4 = (time.perf_counter() - t0) * 1000
                if rows:
                    st.success(f"**{len(rows)}** ouvintes encontrados para **{artista}** em **{ms_p4:.1f} ms**.")
                    st.dataframe(
                        pd.DataFrame({"ID": rows, "Nome": [USUARIOS.get(u, "—") for u in rows]}),
                        width="stretch",
                        hide_index=True,
                        alt=f"Lista de usuários que ouviram {artista}",
                    )
                else:
                    st.info(f"A tabela existe, mas nenhum usuário ouviu **{artista}** ainda (execute o Passo 2 para popular).")
            except InvalidRequest:
                st.error("A tabela `usuarios_por_artista` ainda não existe. Execute o **Passo 2** acima primeiro.")

# ================================================================== 6. DESEMPENHO
elif pagina == "Desempenho":
    st.title("Desempenho: gravação e retrospectiva (RNF05)")
    st.markdown(
        "Mede a latência ponta a ponta de **gravação (`RF02`)** e **consulta de retrospectiva (`RF04`)** "
        "após aquecimento do driver e dos *prepared statements*."
    )

    c_sl, c_bt = st.columns([2, 1], vertical_alignment="bottom")
    n = c_sl.slider("Amostras por operação", 50, 1000, 300, step=50)
    iniciar = c_bt.button("🚀 Executar benchmark", type="primary", width="stretch")

    if iniciar:
        barra = st.progress(0.0, text="Aquecendo conexão e prepared statements...")
        grav, cons = [], []
        lista_uids = list(USUARIOS)

        for _ in range(20):
            gravar(uid, LISTA_MUSICAS[0])
            repo.retrospectiva(uid, ANO)

        for i in range(n):
            grav.append(gravar(random.choice(lista_uids), random.choice(LISTA_MUSICAS)))
            if i % 15 == 0:
                barra.progress(i / (2 * n), text=f"Gravando reproduções ({i}/{n})...")

        for i in range(n):
            t0 = time.perf_counter()
            repo.retrospectiva(random.choice(lista_uids), ANO)
            cons.append((time.perf_counter() - t0) * 1000)
            if i % 15 == 0:
                barra.progress(0.5 + i / (2 * n), text=f"Consultando retrospectivas ({i}/{n})...")

        barra.empty()

        def resumo_metricas(nome: str, xs: list[float]) -> dict:
            xs_ord = sorted(xs)
            idx_p95 = max(0, math.ceil(len(xs_ord) * 0.95) - 1)
            return {
                "Operação": nome,
                "Amostras": len(xs_ord),
                "Média (ms)": round(statistics.mean(xs_ord), 2),
                "Mediana (ms)": round(statistics.median(xs_ord), 2),
                "P95 (ms)": round(xs_ord[idx_p95], 2),
                "Máx (ms)": round(xs_ord[-1], 2),
            }

        r_grav = resumo_metricas("Gravação (RF02)", grav)
        r_cons = resumo_metricas("Retrospectiva (RF04)", cons)

        render_kpis([
            ("Gravação · Média", f"{fmt_num(r_grav['Média (ms)'], 2)} ms", f"P95 {fmt_num(r_grav['P95 (ms)'], 2)} ms"),
            ("Gravação · Mediana", f"{fmt_num(r_grav['Mediana (ms)'], 2)} ms", None),
            ("Retrospectiva · Média", f"{fmt_num(r_cons['Média (ms)'], 2)} ms", f"P95 {fmt_num(r_cons['P95 (ms)'], 2)} ms"),
            ("Retrospectiva · Mediana", f"{fmt_num(r_cons['Mediana (ms)'], 2)} ms", None),
        ])

        tabela = pd.DataFrame([r_grav, r_cons])
        st.dataframe(
            tabela,
            width="stretch",
            hide_index=True,
            alt="Tabela resumo de latência média, mediana, P95 e máxima para gravação e retrospectiva",
        )

        dfl = pd.concat([
            pd.DataFrame({"ms": grav, "Operação": "Gravação (RF02)"}),
            pd.DataFrame({"ms": cons, "Operação": "Retrospectiva (RF04)"}),
        ])
        hist = (
            alt.Chart(dfl)
            .mark_bar(opacity=0.82, cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
            .encode(
                x=alt.X("ms:Q", bin=alt.Bin(maxbins=35), title="Latência (ms)"),
                y=alt.Y("count()", title="Quantidade de amostras"),
                color=alt.Color(
                    "Operação:N",
                    scale=alt.Scale(domain=["Gravação (RF02)", "Retrospectiva (RF04)"], range=[AZUL, TEAL]),
                    legend=alt.Legend(orient="top"),
                ),
                tooltip=["Operação:N", "count()"],
            )
            .properties(height=270, title="Distribuição das latências")
        )
        st.altair_chart(
            hist,
            width="stretch",
            alt="Histograma comparando a distribuição de latência entre gravação e consulta de retrospectiva",
        )
        st.caption("Dica: copie os números acima para a seção 'Resultados de desempenho' do `README.md`.")
