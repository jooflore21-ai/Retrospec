"""Tema visual do painel: preto, laranja e osso (concreto claro), tipografia bruta.

Fontes auto-hospedadas em app/fontes (Big Shoulders Display e Archivo, variaveis), embutidas no CSS
em base64 para o painel funcionar sem internet na sala de aula.
"""
import base64
import pathlib
from functools import lru_cache

import altair as alt

PRETO = "#0B0B0B"
LARANJA = "#E4500F"
LARANJA_TXT = "#A8340A"      # laranja escuro: texto pequeno sobre osso (contraste ~5:1)
OSSO = "#F0ECE2"             # terceira cor: fundo de concreto claro
OSSO_CLARO = "#FBF9F4"
TINTA_SUAVE = "#3F3B33"      # texto secundario sobre osso (contraste ~9:1)

FONTES = pathlib.Path(__file__).resolve().parent / "fontes"


@lru_cache(maxsize=1)
def _font_faces() -> str:
    def b64(nome):
        return base64.b64encode((FONTES / nome).read_bytes()).decode()

    return (
        "@font-face{font-family:'Big Shoulders Display';font-style:normal;font-weight:100 900;font-display:swap;"
        f"src:url(data:font/woff2;base64,{b64('big-shoulders-display-latin.woff2')}) format('woff2');}}"
        "@font-face{font-family:'Archivo';font-style:normal;font-weight:100 900;font-display:swap;"
        f"src:url(data:font/woff2;base64,{b64('archivo-latin.woff2')}) format('woff2');}}"
    )


@lru_cache(maxsize=1)
def _icone_ondas_b64() -> str:
    """Emblema vetorial: 5 barras acusticas / colunares (streaming + wide-column Cassandra)."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 36" width="44" height="36">'
        '<rect x="3" y="17" width="5" height="14" rx="2.5" fill="#0B0B0B"/>'
        '<rect x="11.5" y="8" width="5" height="24" rx="2.5" fill="#0B0B0B"/>'
        '<rect x="20" y="3" width="5" height="30" rx="2.5" fill="#0B0B0B"/>'
        '<rect x="28.5" y="11" width="5" height="20" rx="2.5" fill="#0B0B0B"/>'
        '<rect x="37" y="6" width="5" height="26" rx="2.5" fill="#0B0B0B"/>'
        "</svg>"
    )
    return base64.b64encode(svg.encode("utf-8")).decode("ascii")


@lru_cache(maxsize=4)
def logo_html(ano: int = 2026) -> str:
    """Cartucho retangular horizontal (3 modulos: emblema sonoro | wordmark | canhoto de edicao)."""
    icone = _icone_ondas_b64()
    return (
        f"<div class='marca-cartucho' role='img' aria-label='Retrospectiva {ano} — Streaming em Apache Cassandra (NoSQL)'>"
        f"<span class='marca-icone'><img src='data:image/svg+xml;base64,{icone}' alt='' /></span>"
        f"<span class='marca-miolo'>"
        f"<span class='marca-kicker'><i class='marca-dot'></i>RETROSPECTIVA · STREAMING</span>"
        f"<span class='marca-titulo'>CASSANDRA</span>"
        f"</span>"
        f"<span class='marca-canhoto'>"
        f"<span class='marca-edicao'>EDIÇÃO</span>"
        f"<span class='marca-ano'>{ano}</span>"
        f"</span>"
        f"</div>"
    )


def registrar_altair():
    """Tema dos graficos: sem moldura, tipografia do painel, barras pretas."""
    def raw():
        return {
            "config": {
                "background": "transparent", "padding": {"left": 4, "right": 28, "top": 6, "bottom": 6}, "autosize": {"type": "fit", "contains": "padding"},
                "view": {"stroke": "transparent"},
                "font": "Archivo",
                "title": {"font": "Big Shoulders Display", "fontSize": 22, "fontWeight": 900, "anchor": "start",
                          "color": PRETO},
                "axis": {"labelFont": "Archivo", "titleFont": "Archivo", "labelColor": PRETO, "titleColor": PRETO,
                         "domainColor": PRETO, "tickColor": PRETO, "gridColor": "#C9C3B3", "labelFontSize": 12},
                "range": {"category": [PRETO, LARANJA, "#6B665A"]},
            }
        }

    alt.themes.register("raw", raw)
    alt.themes.enable("raw")


def css() -> str:
    return f"""
<style>
{_font_faces()}
:root {{
    --preto: {PRETO}; --laranja: {LARANJA}; --laranja-txt: {LARANJA_TXT}; --grad: linear-gradient(135deg, #F7701F 0%, #E4500F 50%, #BF3A08 100%);
    --osso: {OSSO}; --osso-claro: {OSSO_CLARO}; --suave: {TINTA_SUAVE};
    --corpo: 'Archivo', system-ui, sans-serif;
    --display: 'Big Shoulders Display', 'Arial Narrow', sans-serif;
    --texto: 'Archivo', system-ui, sans-serif;
}}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background: var(--osso) !important;
    color: var(--preto);
    font-family: var(--texto);
}}
.stApp, .stApp p, .stApp li, .stApp label, .stApp span, .stApp div {{ font-family: var(--texto); }}
header[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{ display: none; }}
.block-container {{ padding: 0 0.9rem 3rem !important; max-width: none !important; }}
@media (min-width: 768px) {{ .block-container {{ padding: 0 2rem 3rem !important; }} }}
hr {{ border: 0 !important; border-top: 1px solid rgba(10,10,10,.16) !important; margin: 1rem 0 !important; opacity: 1 !important; }}

h1, h2, h3, h4 {{
    font-family: var(--display) !important; font-weight: 900 !important; 
    letter-spacing: 0.005em; line-height: 0.98 !important; color: var(--preto); text-wrap: balance;
}}
h1 {{ font-size: clamp(2.4rem, 5vw, 4rem) !important; }}
h2 {{ font-size: clamp(1.9rem, 3.4vw, 2.8rem) !important; }}
h3 {{ font-size: clamp(1.4rem, 2.4vw, 1.9rem) !important; }}
a {{ color: var(--laranja-txt); }}
code {{ font-family: ui-monospace, Consolas, monospace; background: var(--osso-claro); color: var(--preto);
    border: 1.5px solid var(--preto); border-radius: 14px; padding: 0.02rem 0.35rem; font-size: 0.88em; }}

/* ---------- foco visivel e alvos de toque ---------- */
button[kind], div[data-baseweb="select"] > div {{ min-height: 46px !important; }}
button:focus-visible, [tabindex]:focus-visible, input:focus-visible {{
    outline: 4px solid var(--laranja) !important; outline-offset: 2px !important; }}
::selection {{ background: var(--grad); color: var(--preto); }}

/* ---------- botoes ---------- */
button[data-testid^="stBaseButton"] {{
    border: 1px solid rgba(10,10,10,.16) !important; border-radius: 10px !important;
    font-family: var(--display) !important; font-weight: 800 !important; 
    letter-spacing: 0.04em; font-size: 1.1rem !important; box-shadow: 0 2px 14px rgba(10,10,10,.08);
    transition: transform 0.12s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.12s cubic-bezier(0.16, 1, 0.3, 1);
}}
button[data-testid="stBaseButton-secondary"] {{ background: var(--osso-claro) !important; color: var(--preto) !important; }}
button[data-testid="stBaseButton-primary"] {{ background: var(--grad) !important; color: var(--preto) !important; }}
button[data-testid^="stBaseButton"]:hover {{  box-shadow: 0 2px 14px rgba(10,10,10,.08); }}
button[data-testid^="stBaseButton"]:active {{  box-shadow: 0 2px 14px rgba(10,10,10,.08); }}
button[data-testid^="stBaseButton"] p {{ font-family: var(--corpo) !important; font-weight: 700 !important; font-size: 0.95rem !important; letter-spacing: 0.01em; }}

/* ---------- campos ---------- */
div[data-baseweb="select"] > div, [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input {{
    border: 1px solid rgba(10,10,10,.16) !important; border-radius: 10px !important; background: var(--osso-claro) !important; }}
[data-testid="stWidgetLabel"] p {{ font-weight: 700; color: var(--preto); }}
[data-testid="stSlider"] [role="slider"] {{ background: var(--grad) !important; border: 1px solid rgba(10,10,10,.16); }}

/* ---------- cabecalho fixo: marca + troca de modo ---------- */
[data-testid="stLayoutWrapper"]:has(> .st-key-cab) {{ position: sticky; top: 0; z-index: 999; margin: 0 -2rem; width: calc(100% + 4rem) !important; max-width: none !important; }}
[data-testid="stMain"], [data-testid="stMainBlockContainer"] {{ overflow-x: clip !important; }}
.st-key-cab, [class*="st-key-cab_"] {{ gap: 0 !important; box-sizing: border-box !important; width: 100% !important; }}
[class*="st-key-cab_topo"] {{
    background: var(--preto); padding: 0.5rem 2rem;
    flex-direction: row !important; align-items: center !important; gap: 1.2rem !important;
    border-bottom: 4px solid var(--laranja);
}}
[class*="st-key-cab_secoes"] {{ background: var(--osso); border-bottom: 1px solid rgba(10,10,10,.16); padding: 0.6rem 2rem; gap: 0.4rem !important; }}
@media (max-width: 767px) {{
    [data-testid="stLayoutWrapper"]:has(> .st-key-cab) {{ position: static !important; margin: 0 -0.9rem; width: calc(100% + 1.8rem) !important; max-width: none !important; }}
    [class*="st-key-cab_topo"] {{ padding: 0.5rem 0.9rem; flex-wrap: wrap; }}
    [class*="st-key-cab_secoes"] {{ padding: 0.5rem 0.9rem; }}
}}
/* ---------- Logo retangular horizontal (cartucho 3 modulos) ---------- */
[class*="st-key-cab_topo"] [data-testid="stMarkdownContainer"],
[class*="st-key-cab_topo"] [data-testid="stMarkdownContainer"] p {{ margin: 0 !important; padding: 0 !important; line-height: 1 !important; }}
.marca-cartucho {{
    display: inline-flex; align-items: stretch; height: 54px;
    border-radius: 10px; border: 1.5px solid rgba(240, 236, 226, 0.34);
    background: #141414; overflow: hidden; position: relative;
    box-shadow: 0 3px 12px rgba(0, 0, 0, 0.4); user-select: none;
}}
.marca-icone {{
    display: inline-flex; align-items: center; justify-content: center;
    width: 52px; background: var(--grad); border-right: 1.5px solid #0B0B0B; flex-shrink: 0;
}}
.marca-icone img {{ width: 32px; height: 26px; display: block; }}
.marca-miolo {{
    display: inline-flex; flex-direction: column; justify-content: center;
    padding: 3px 15px 2px 13px; background: #141414; white-space: nowrap;
}}
.marca-kicker {{
    display: inline-flex; align-items: center; gap: 5px;
    font-family: var(--corpo) !important; font-size: 0.66rem !important; font-weight: 800 !important;
    letter-spacing: 0.16em !important; text-transform: uppercase; color: #CFC9BC !important; line-height: 1 !important;
    margin-bottom: 5px;
}}
@keyframes pulsoMarca {{ 0%, 100% {{ opacity: 1; transform: scale(1); }} 50% {{ opacity: 0.45; transform: scale(0.82); }} }}
.marca-dot {{
    width: 6px; height: 6px; border-radius: 999px; background: var(--laranja);
    box-shadow: 0 0 0 3px rgba(228, 80, 15, 0.28); display: inline-block;
    animation: pulsoMarca 2.4s ease-in-out infinite;
}}
.marca-titulo {{
    font-family: var(--display) !important; font-size: 1.75rem !important; font-weight: 900 !important;
    letter-spacing: 0.1em !important; text-transform: uppercase; color: #FBF9F4 !important; line-height: 0.92 !important;
}}
.marca-canhoto {{
    display: inline-flex; flex-direction: column; align-items: center; justify-content: center;
    padding: 3px 13px 2px; min-width: 68px; background: var(--osso);
    border-left: 1.5px dashed rgba(11, 11, 11, 0.34); position: relative; white-space: nowrap;
}}
.marca-canhoto::before, .marca-canhoto::after {{
    content: ""; position: absolute; left: -5px; width: 8px; height: 8px;
    border-radius: 999px; background: var(--preto);
}}
.marca-canhoto::before {{ top: -5px; }}
.marca-canhoto::after {{ bottom: -5px; }}
.marca-edicao {{
    font-family: var(--corpo) !important; font-size: 0.64rem !important; font-weight: 800 !important;
    letter-spacing: 0.16em !important; text-transform: uppercase; color: var(--laranja-txt) !important; line-height: 1 !important;
    margin-bottom: 5px;
}}
.marca-ano {{
    font-family: var(--display) !important; font-size: 1.62rem !important; font-weight: 900 !important;
    letter-spacing: 0.04em !important; color: var(--preto) !important; line-height: 0.92 !important;
}}
@media (max-width: 640px) {{
    .marca-cartucho {{ height: 46px; }}
    .marca-icone {{ width: 42px; }}
    .marca-icone img {{ width: 26px; height: 21px; }}
    .marca-miolo {{ padding: 2px 10px; }}
    .marca-kicker, .marca-edicao {{ font-size: 0.54rem !important; letter-spacing: 0.1em !important; }}
    .marca-titulo {{ font-size: 1.35rem !important; letter-spacing: 0.06em !important; }}
    .marca-canhoto {{ min-width: 54px; padding: 2px 9px; }}
    .marca-ano {{ font-size: 1.32rem !important; }}
}}
[class*="st-key-cab_topo"] [data-testid="stButtonGroup"] {{ margin-left: auto; }}
[class*="st-key-cab_topo"] > [data-testid="stElementContainer"] {{ flex: 0 0 auto !important; width: max-content !important; max-width: none !important; }}
[class*="st-key-cab_topo"] > [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]) {{ margin-left: auto; }}
[class*="st-key-cab_topo"] [role="radiogroup"] {{ flex-wrap: nowrap !important; width: auto !important; gap: 0 !important; }}
[class*="st-key-cab_topo"] [data-testid="stWidgetLabel"] {{ display: none; }}
[class*="st-key-cab_topo"] button[role="radio"] {{ border: 1.5px solid rgba(255,255,255,.7) !important; box-shadow: none !important;
    border-radius: 10px !important; background: transparent !important; color: #ffffff !important;
    font-family: var(--display) !important; font-weight: 800 !important; 
    letter-spacing: 0.05em; padding: 0.3rem 1rem !important; margin: 0 0 0 8px !important; }}
[class*="st-key-cab_topo"] button[role="radio"] p {{ font-family: var(--corpo) !important; font-weight: 700 !important; font-size: 0.95rem !important; color: inherit !important; }}
[class*="st-key-cab_topo"] button[role="radio"][aria-checked="true"] {{
    background: var(--grad) !important; color: var(--preto) !important; border-color: var(--laranja) !important; z-index: 1; }}
[class*="st-key-cab_secoes"] [data-testid="stWidgetLabel"] {{ display: none; }}
[class*="st-key-cab_secoes"] [role="radiogroup"] {{ flex-wrap: wrap; gap: 0 !important; }}
[class*="st-key-cab_secoes"] button[role="radio"] {{
    border: 1px solid rgba(10,10,10,.16) !important; box-shadow: none !important; background: transparent !important;
    color: var(--preto) !important; border-radius: 10px !important; margin: 0 6px 6px 0 !important; padding: 0.15rem 1rem !important; }}
[class*="st-key-cab_secoes"] button[role="radio"] p {{ font-family: var(--corpo) !important; font-weight: 600 !important; font-size: 0.95rem !important;
     color: inherit !important; }}
[class*="st-key-cab_secoes"] button[role="radio"][aria-checked="true"] {{ background: var(--preto) !important; color: var(--laranja) !important; z-index: 1; }}

[class*="st-key-cab"] button[role="radio"], [class*="st-key-cab"] button[role="radio"] > div, [class*="st-key-cab"] button[role="radio"] p {{
    max-width: none !important; overflow: visible !important; text-overflow: clip !important; white-space: nowrap !important; }}
[data-testid="stAlert"] {{ background: var(--osso-claro) !important; border: 1px solid rgba(10,10,10,.16) !important;
    border-left: 5px solid var(--laranja) !important; border-radius: 10px !important; }}
[data-testid="stAlert"], [data-testid="stAlert"] > div, [data-testid="stAlertContainer"] {{ background: var(--osso-claro) !important; }}
[data-testid="stAlert"] * {{ color: var(--preto) !important; }}
[class*="st-key-cab_topo"] [data-testid="stButtonGroup"] {{ margin-right: 0; max-width: 100%; }}


[data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"] {{ box-sizing: border-box; width: calc(100% - 36px) !important; margin-left: 6px; overflow: visible !important; }}

/* ---------- controle segmentado (fora do cabecalho) ---------- */
[data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"] {{
    border: 1px solid rgba(10,10,10,.3) !important; background: var(--osso-claro) !important; color: var(--preto) !important;
    font-family: var(--corpo) !important; font-weight: 600 !important; padding: 0.35rem 1rem !important; }}
[data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"]:first-of-type {{ border-radius: 10px 0 0 10px !important; }}
[data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"]:last-of-type {{ border-radius: 0 10px 10px 0 !important; }}
[data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] {{
    background: var(--preto) !important; color: var(--laranja) !important; border-color: var(--preto) !important; }}
[data-testid="stMain"] [data-testid="stButtonGroup"] button[data-variant="segmented_control"] p {{ font-family: var(--corpo) !important; color: inherit !important; }}

/* ---------- kpis, cards e blocos (classes usadas pelo painel) ---------- */
.badge-row {{ display: flex; flex-wrap: wrap; gap: 0.4rem; }}
.badge {{ display: inline-flex; padding: 0.2rem 0.6rem; font-size: 0.8rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.04em; background: var(--osso-claro); border: 1px solid rgba(10,10,10,.16); color: var(--preto); }}
.badge--ok {{ background: var(--grad); }}
.kpi-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.8rem; margin: 0.8rem 0 1.1rem; }}
@media (min-width: 768px) {{ .kpi-grid {{ grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }} }}
.kpi-card {{ background: var(--osso-claro); border: 1px solid rgba(10,10,10,.16); border-radius: 14px; padding: 0.7rem 0.9rem;
    box-shadow: 0 2px 14px rgba(10,10,10,.08); }}
.kpi-card__label {{ font-size: 0.78rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em;
    color: var(--suave); margin-bottom: 0.2rem; }}
.kpi-card__val {{ font-family: var(--display); font-weight: 900; font-size: clamp(1.25rem, 1.9vw, 2.1rem); line-height: 1.05;
    color: var(--preto); font-variant-numeric: tabular-nums; overflow-wrap: break-word; hyphens: auto; }}
.kpi-card__delta {{ display: inline-block; margin-top: 0.35rem; font-size: 0.78rem; font-weight: 800; color: var(--preto);
    background: var(--grad); border: 1px solid rgba(10,10,10,.16); padding: 0.05rem 0.45rem; }}

@keyframes cardReveal {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
.wrapped-hero {{ background: var(--preto); color: #ffffff; border: 1px solid rgba(10,10,10,.16); border-radius: 14px;
    padding: 1.3rem 1.3rem; margin: 0.7rem 0 1.1rem; box-shadow: 0 8px 30px rgba(10,10,10,.18);
    animation: cardReveal 0.4s cubic-bezier(0.16, 1, 0.3, 1); }}
.wrapped-hero__eyebrow {{ font-size: 0.8rem;  letter-spacing: 0.1em; color: var(--laranja); font-weight: 800; }}
.wrapped-hero__big {{ font-family: var(--display); font-size: clamp(2.8rem, 6vw, 4.8rem); font-weight: 900; line-height: 0.95;
    margin: 0.25rem 0; font-variant-numeric: tabular-nums;  }}
.wrapped-hero__grid {{ display: grid; grid-template-columns: 1fr; gap: 0.7rem; margin-top: 1rem; padding-top: 0.9rem;
    border-top: 2px solid var(--laranja); }}
@media (min-width: 640px) {{ .wrapped-hero__grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
.wrapped-stat__k {{ font-size: 0.78rem; color: #d9d4c7; text-transform: uppercase; letter-spacing: 0.05em; }}
.wrapped-stat__v {{ font-size: 1.05rem; font-weight: 800; color: #ffffff; overflow-wrap: anywhere; }}

.schema-grid {{ display: grid; grid-template-columns: 1fr; gap: 0.9rem; margin: 0.8rem 0 1.1rem; }}
@media (min-width: 640px) {{ .schema-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (min-width: 1024px) {{ .schema-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
.schema-card {{ background: var(--osso-claro); border: 1px solid rgba(10,10,10,.16); border-radius: 14px; padding: 0.85rem 0.95rem;
    box-shadow: 0 2px 14px rgba(10,10,10,.08); }}
.schema-card--missing {{ background: var(--grad); }}
.schema-card__q {{ font-family: var(--display); font-size: 1.25rem; font-weight: 900; 
    line-height: 1; margin-bottom: 0.45rem; color: var(--preto); }}
.schema-card__tbl {{ font-family: ui-monospace, Consolas, monospace; font-size: 0.82rem; font-weight: 800; color: var(--preto);
    background: #ffffff; border: 1px solid rgba(10,10,10,.16); padding: 0.1rem 0.4rem; display: inline-block; margin-bottom: 0.4rem;
    word-break: break-all; }}
.schema-card__pk {{ font-size: 0.85rem; color: var(--suave); line-height: 1.4; }}
.schema-card--missing .schema-card__pk {{ color: var(--preto); }}

.feed-list {{ list-style: none; padding: 0; margin: 0.4rem 0 0; border: 1px solid rgba(10,10,10,.16); background: var(--osso-claro);
    box-shadow: 0 2px 14px rgba(10,10,10,.08); }}
.feed-item {{ padding: 0.6rem 0.85rem; border-bottom: 1px solid rgba(10,10,10,.16); display: flex; flex-direction: column; gap: 0.2rem; }}
.feed-item:last-child {{ border-bottom: none; }}
@media (min-width: 640px) {{ .feed-item {{ flex-direction: row; justify-content: space-between; align-items: center; gap: 0.75rem; }} }}
.feed-item__main {{ font-size: 0.95rem; min-width: 0; overflow-wrap: anywhere; }}
.feed-item__meta {{ font-size: 0.82rem; color: var(--suave); font-variant-numeric: tabular-nums; white-space: nowrap; }}
@keyframes entra {{ from {{ opacity: 0; transform: translateX(-14px); background: var(--grad); }}
    to {{ opacity: 1; transform: none; background: var(--osso-claro); }} }}
.novo {{ animation: entra 0.7s cubic-bezier(0.16, 1, 0.3, 1); }}

.step-header {{ display: flex; align-items: center; gap: 0.6rem; margin: 0.4rem 0 0.25rem; }}
.step-num {{ width: 34px; height: 34px; background: var(--grad); color: var(--preto); border: 1px solid rgba(10,10,10,.16);
    font-family: var(--display); font-weight: 900; font-size: 1.2rem; display: inline-flex; align-items: center;
    justify-content: center; flex-shrink: 0; }}

[data-testid="stGraphVizChart"], [data-testid="stVegaLiteChart"], [data-testid="stDataFrame"] {{
    overflow-x: auto; background: var(--osso-claro); border: 1px solid rgba(10,10,10,.16); border-radius: 14px; padding: 0.5rem; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border: 1px solid rgba(10,10,10,.16) !important; border-radius: 10px !important;
    background: var(--osso-claro); }}
[data-testid="stAlert"] {{ border: 1px solid rgba(10,10,10,.16); border-radius: 14px; background: var(--osso-claro); color: var(--preto); }}
[data-testid="stMetric"] {{ border: 1px solid rgba(10,10,10,.16); border-radius: 14px; background: var(--osso-claro); padding: 10px 14px; }}
[data-testid="stProgress"] > div > div {{ background: var(--grad) !important; }}

@media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{ animation-duration: 0.01ms !important; animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important; scroll-behavior: auto !important; }}
}}
</style>
"""
