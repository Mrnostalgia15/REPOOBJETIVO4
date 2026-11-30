# -*- coding: utf-8 -*-
"""
CORPORACIÓN REHOBOT | Dashboard dinámico de mejora operativa
8 páginas | 4 objetivos | Interactivo | Sin análisis financiero
Datos operativos preintegrados; no requiere libro Excel externo.
"""
from pathlib import Path
import io
import pickle
import re
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Corporación Rehobot | Mejora operativa",
                   page_icon="🏭", layout="wide", initial_sidebar_state="expanded")

# ----------------------------- CONFIGURACIÓN VISUAL -----------------------------
C = {
    "navy": "#142E50", "blue": "#2878E5", "teal": "#10A887",
    "orange": "#F28C28", "purple": "#8653D8", "pink": "#D94F83",
    "cyan": "#18A6C9", "yellow": "#F2C94C", "red": "#E45858",
    "green": "#25A66A", "slate": "#64748B", "light": "#F4F7FC"
}
OBJ = {
    "Objetivo 1": {"color": C["blue"], "name": "Optimización del flujo de preparación y despacho",
                   "short": "Preparación y despacho"},
    "Objetivo 2": {"color": C["teal"], "name": "Estandarización de procedimientos operativos",
                   "short": "Estandarización"},
    "Objetivo 3": {"color": C["orange"], "name": "Evaluación y mejora ergonómica",
                   "short": "Ergonomía"},
    "Objetivo 4": {"color": C["purple"], "name": "Control y exactitud del inventario",
                   "short": "Inventarios"},
}
FLOW = {
    "Objetivo 1": ["Diagnóstico del almacén", "Clasificación ABC", "Redistribución / Slotting",
                   "Señalización Kanban", "Preparación y despacho optimizados"],
    "Objetivo 2": ["Diagnóstico del servicio", "Análisis de operaciones", "Diseño del POE",
                   "Aplicación de 5S", "Ejecución estandarizada"],
    "Objetivo 3": ["Diagnóstico postural", "Evaluación OWAS", "Priorización de posturas",
                   "Estudio de tiempos y movimientos", "Adecuación y estandarización del trabajo"],
    "Objetivo 4": ["Diagnóstico del cuaderno", "Kardex", "Ubicaciones codificadas",
                   "Clasificación ABC", "Conteo cíclico y verificación"],
}
TOOLS = {
    "Objetivo 1": ["Clasificación ABC", "Redistribución / Slotting", "Kanban y gestión visual"],
    "Objetivo 2": ["Trabajo estandarizado – POE", "Metodología 5S", "Checklists y gestión visual"],
    "Objetivo 3": ["Método OWAS", "Medidas de ingeniería ergonómica", "Estudio de tiempos y movimientos"],
    "Objetivo 4": ["Kardex", "Ubicaciones codificadas", "ABC y conteo cíclico", "Control de salida y retorno"],
}
PAGES = [
    "01 · Resumen ejecutivo", "02 · Flujo integrado",
    "03 · Objetivo 1 | Preparación", "04 · Objetivo 2 | Estandarización",
    "05 · Objetivo 3 | Ergonomía", "06 · Objetivo 4 | Inventarios",
    "07 · Comparativa general", "08 · Seguimiento y control",
]
st.markdown("""
<style>
:root{--ink:#142E50}
.block-container{max-width:1600px;padding-top:1.15rem;padding-bottom:2.5rem}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#142E50 0%,#214D78 100%)}
[data-testid="stSidebar"] *{color:#F7FAFF}
.hero{padding:22px 26px;border-radius:18px;color:white;margin-bottom:16px;
background:linear-gradient(110deg,#142E50 0%,#214D78 48%,#2878E5 100%);
box-shadow:0 9px 26px rgba(20,46,80,.16)}
.hero .eyebrow{font-size:11px;font-weight:800;letter-spacing:1.5px;opacity:.85}
.hero h1{font-size:27px;line-height:1.15;margin:7px 0;color:white;font-weight:850}
.hero p{margin:0;color:#E0ECFA;font-size:13px}
.kpi{background:white;border:1px solid #E4EAF2;border-radius:15px;padding:15px 17px;
box-shadow:0 4px 16px rgba(25,45,75,.055);min-height:112px}
.kpi .lab{font-size:11px;color:#64748B;font-weight:700;text-transform:uppercase;letter-spacing:.5px}
.kpi .val{font-size:26px;color:#142E50;font-weight:850;line-height:1.35}
.kpi .sub{font-size:11px;color:#718096}
.section-head{font-weight:850;color:#142E50;font-size:19px;margin:10px 0 2px}
.subtle{color:#64748B;font-size:12px}
.tool-panel{border:1px solid #E3EAF3;border-radius:15px;background:#fff;padding:15px 17px;
box-shadow:0 3px 13px rgba(20,46,80,.04);height:100%}
.flow-stage{background:white;border:1px solid #E2E8F0;border-radius:13px;padding:12px 8px;
min-height:95px;text-align:center;box-shadow:0 3px 10px rgba(20,46,80,.035)}
.flow-dot{width:30px;height:30px;border-radius:50%;display:inline-flex;align-items:center;
justify-content:center;color:white;font-weight:800;margin-bottom:7px}
.flow-label{font-size:11px;font-weight:700;color:#233B5A;line-height:1.25}
.tag{display:inline-block;padding:5px 10px;border-radius:999px;font-size:10px;font-weight:800;color:white}
.note{padding:12px 14px;background:#EFF6FF;border:1px solid #BFDBFE;border-radius:12px;color:#1E3A8A;font-size:12px}
div[data-testid="stDataFrame"],div[data-testid="stDataEditor"]{border-radius:12px;overflow:hidden}
h2,h3{color:#142E50}
</style>
""", unsafe_allow_html=True)

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "datos_operativos.pkl"

class MiniCell:
    def __init__(self, value):
        self.value = value

class MiniSheet:
    def __init__(self, rows):
        self.rows = rows
    def cell(self, row, column):
        try:
            return MiniCell(self.rows[row-1][column-1])
        except (IndexError, TypeError):
            return MiniCell(None)
    def __getitem__(self, coordinate):
        m = re.fullmatch(r"([A-Za-z]+)([0-9]+)", coordinate)
        if not m:
            return MiniCell(None)
        letters, row = m.groups()
        col = 0
        for ch in letters.upper():
            col = col * 26 + ord(ch) - 64
        return self.cell(int(row), col)

class MiniBook:
    def __init__(self, data):
        self._sheets = {name: MiniSheet(rows) for name, rows in data.items()}
        self.sheetnames = list(self._sheets)
    def __getitem__(self, name):
        return self._sheets[name]

@st.cache_resource(show_spinner=False)
def load_operational_data(path):
    with open(path, "rb") as f:
        return MiniBook(pickle.load(f))

try:
    wb = load_operational_data(str(DATA_FILE))
except Exception as e:
    st.error(f"No se pudieron cargar los datos integrados del proyecto: {e}")
    st.stop()

@st.cache_data(show_spinner=False)
def cell(sheet, coord, default=None):
    try:
        x = wb[sheet][coord].value
        return default if x is None else x
    except Exception:
        return default

@st.cache_data(show_spinner=False)
def rng(sheet, r1, r2, c1, c2, headers=None):
    """Read a precompiled data rectangle; no Excel parsing occurs at runtime."""
    if sheet not in wb.sheetnames:
        return pd.DataFrame()
    ws = wb[sheet]
    rows = [[ws.cell(r,c).value for c in range(c1,c2+1)] for r in range(r1,r2+1)]
    df = pd.DataFrame(rows)
    df = df.dropna(how="all")
    if headers is not None and len(df):
        df.columns = headers
    return df.reset_index(drop=True)

def safe_float(v):
    try:
        if v is None or pd.isna(v): return np.nan
        if isinstance(v, str):
            v = v.replace("%","").replace(",",".").strip()
        return float(v)
    except Exception:
        return np.nan

def kpi(label, value, sub="", color=None):
    color = color or C["navy"]
    st.markdown(f'<div class="kpi"><div class="lab">{label}</div><div class="val" style="color:{color}">{value}</div><div class="sub">{sub}</div></div>', unsafe_allow_html=True)

def hero(title, subtitle, color=C["navy"]):
    st.markdown(f'<div class="hero" style="background:linear-gradient(110deg,#142E50 0%,{color} 100%)"><div class="eyebrow">CORPORACIÓN REHOBOT · GEESOP · 2026</div><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def section(title, subtitle=None):
    st.markdown(f'<div class="section-head">{title}</div>', unsafe_allow_html=True)
    if subtitle: st.caption(subtitle)

def style_fig(fig, height=390):
    fig.update_layout(height=height, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial", color="#243B53", size=11),
        margin=dict(l=18,r=18,t=52,b=28), title_font=dict(size=15, color=C["navy"]),
        legend_title_text="", hoverlabel=dict(bgcolor="white"))
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#E8EEF5", zeroline=False)
    return fig

def show_chart(fig, key=None):
    st.plotly_chart(style_fig(fig), use_container_width=True, key=key,
        config={"displaylogo":False, "displayModeBar":False, "scrollZoom":False, "responsive":True, "doubleClick":False})

def edit_table(df, key, height=330, help_text="Los cambios se mantienen en esta sesión y pueden descargarse."):
    if df is None or df.empty:
        st.info("No hay registros en este rango.")
        return pd.DataFrame()
    if key not in st.session_state:
        st.session_state[key] = df.copy()
    a,b = st.columns([1,5])
    with a:
        if st.button("↺ Restablecer", key=f"reset_{key}", use_container_width=True):
            st.session_state[key] = df.copy()
    with b: st.caption(help_text)
    edited = st.data_editor(st.session_state[key], key=f"editor_{key}", use_container_width=True,
                            height=height, num_rows="dynamic")
    st.session_state[key] = edited.copy()
    return edited

def download_df(df, filename, key):
    if df is not None and not df.empty:
        st.download_button("⬇ Descargar tabla CSV", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name=filename, mime="text/csv", key=key)

def gauge(value, title, max_value=100, suffix="%", color=None, threshold=None):
    color = color or C["teal"]
    val = max(0, min(float(value) if pd.notna(value) else 0, max_value))
    fig = go.Figure(go.Indicator(mode="gauge+number", value=val,
        number={"suffix":suffix,"font":{"size":30}}, title={"text":title,"font":{"size":13}},
        gauge={"axis":{"range":[0,max_value],"tickwidth":1},"bar":{"color":color},"bgcolor":"#F1F5F9",
        "steps":[{"range":[0,max_value*.5],"color":"#FDECEC"},{"range":[max_value*.5,max_value*.8],"color":"#FFF4D6"},{"range":[max_value*.8,max_value],"color":"#E4F7EE"}],
        "threshold":{"line":{"color":C["navy"],"width":4},"thickness":.8,"value":threshold if threshold is not None else max_value*.9}}))
    return style_fig(fig,270)

def flow_diagram(selected=None):
    for obj, steps in FLOW.items():
        color = OBJ[obj]["color"]
        st.markdown(f'<div style="font-weight:850;color:{color};margin:13px 0 7px">{obj} · {OBJ[obj]["name"]}</div>', unsafe_allow_html=True)
        cols = st.columns(len(steps)*2-1)
        for i, step in enumerate(steps):
            with cols[i*2]:
                st.markdown(f'<div class="flow-stage"><div class="flow-dot" style="background:{color}">{i+1}</div><div class="flow-label">{step}</div></div>', unsafe_allow_html=True)
            if i < len(steps)-1:
                with cols[i*2+1]:
                    st.markdown(f'<div style="text-align:center;color:{color};font-size:25px;padding-top:24px;font-weight:900">›</div>', unsafe_allow_html=True)

def make_waterfall(labels, values, title, color):
    fig=go.Figure(go.Waterfall(orientation="v",measure=["absolute"]+["relative"]*(len(values)-2)+["total"],
        x=labels,y=values,connector={"line":{"color":"#94A3B8"}},
        increasing={"marker":{"color":C["green"]}},decreasing={"marker":{"color":C["red"]}},totals={"marker":{"color":color}}))
    fig.update_layout(title=title)
    return fig



def make_pareto(df, category, value, title, color):
    """Pareto dinámico: barras ordenadas y porcentaje acumulado en eje secundario."""
    if df is None or df.empty or category not in df.columns or value not in df.columns:
        return go.Figure().update_layout(title=title, annotations=[dict(text="Sin datos suficientes para Pareto", showarrow=False)])
    d = df[[category, value]].copy()
    d[value] = pd.to_numeric(d[value], errors="coerce")
    d = d.dropna(subset=[category, value]).sort_values(value, ascending=False)
    if d.empty:
        return go.Figure().update_layout(title=title)
    d["Acumulado (%)"] = d[value].cumsum() / d[value].sum() * 100 if d[value].sum() else 0
    fig = go.Figure()
    fig.add_bar(x=d[category].astype(str), y=d[value], name="Valor anual",
                marker_color=color, yaxis="y")
    fig.add_scatter(x=d[category].astype(str), y=d["Acumulado (%)"], name="% acumulado",
                    mode="lines+markers+text", text=d["Acumulado (%)"].map(lambda x:f"{x:.1f}%"),
                    textposition="top center", line=dict(color=C["orange"], width=3),
                    marker=dict(size=7), yaxis="y2")
    fig.update_layout(title=title, yaxis=dict(title="Valor anual"),
                      yaxis2=dict(title="% acumulado", overlaying="y", side="right",
                                  range=[0,110], ticksuffix="%"),
                      legend=dict(orientation="h", y=1.12), bargap=.22)
    return fig


def make_heatmap(matrix, title, color):
    """Heatmap tolerante a celdas vacías/no numéricas de la matriz fuente."""
    m = pd.DataFrame(matrix).copy()
    m = m.apply(lambda col: pd.to_numeric(col, errors="coerce"))
    m = m.fillna(0)
    fig = px.imshow(m, text_auto=True, aspect="auto",
                    color_continuous_scale=[[0, "#F4F7FC"], [.5, color], [1, C["navy"]]],
                    title=title, labels=dict(color="Influencia"))
    fig.update_xaxes(side="bottom")
    return fig


def donut(df, names, values, title, color_sequence=None):
    fig=px.pie(df,names=names,values=values,hole=.55,title=title,
        color_discrete_sequence=color_sequence or [C["blue"],C["teal"],C["orange"],C["purple"],C["pink"]])
    fig.update_traces(textposition="inside",textinfo="label+percent")
    return fig

def stage_selector(obj, options, key):
    return st.selectbox("Explorar etapa o herramienta", options, key=key)

# ----------------------------- NAVEGACIÓN -----------------------------
st.sidebar.markdown("## 🏭 CORPORACIÓN REHOBOT")
st.sidebar.caption("Dashboard operativo · 4 objetivos")
st.sidebar.markdown("---")
page = st.sidebar.radio("NAVEGACIÓN", PAGES)
global_obj = st.sidebar.selectbox("Filtrar objetivo", ["Todos los objetivos"] + list(OBJ.keys()))
stage_filter = st.sidebar.selectbox("Etapa de análisis (resumen)", ["Comparación completa","Antes (AS-IS)","Durante","Después (TO-BE)"])
st.sidebar.caption("Datos operativos integrados en el programa · Sin carga manual · Sin análisis financiero")

# Datos operativos precargados y cacheados; las selecciones no vuelven a leer archivos.
# O1: horas improductivas and baseline process breakdown; ABC 14 resources; Vester; slotting and zone design.
o1_hours = pd.DataFrame([
    ["Horas improductivas mensuales", safe_float(cell("Insumos_Obj1","C20")), safe_float(cell("Insumos_Obj1","D20")), "h/mes"],
    ["Tiempo de preparación por solicitud", safe_float(cell("Insumos_Obj1","C9")), np.nan, "min/solicitud"],
    ["Distancia recorrida por ciclo", 120.0, np.nan, "m/ciclo"],
    ["Cumplimiento de preparación de recursos", 0.70, np.nan, "%"],
], columns=["Indicador","Antes","Después","Unidad"])
o1_activity = rng("Desarrollo Obj.1",58,62,12,15,["N.º","Actividad","Tiempo (min)","Naturaleza"])
o1_abc = rng("Desarrollo Obj.1",100,113,4,8,["Código","Recurso","Cantidad anual","Precio unitario","Valor anual"])
o1_pareto = rng("Desarrollo Obj.1",127,140,4,8,["Código","Valor anual","Participación","Acumulado","Clase"])
o1_vester = rng("Desarrollo Obj.1",11,19,8,16)
o1_zones = rng("Desarrollo Obj.1",189,194,4,6,["Secuencia","Actividad","Distancia"])
o1_reloc = rng("Desarrollo Obj.1",225,238,8,13,["Código","Recurso","Categoría","Ubicación actual","Ubicación propuesta","Estado"])
o1_timeline = rng("Desarrollo Obj.1",245,249,8,16,["N.º","Actividad","Descripción","Duración","Día 1","Día 2","Día 3","Día 4","Día 5"])



# ----------------------------- DATOS OPERATIVOS OBJETIVOS 2, 3 Y 4 -----------------------------
# Todos los rangos se extraen del libro fuente usado para construir datos_operativos.pkl.
# No se generan valores nuevos para reemplazar celdas vacías: se conservan como faltantes.

# Objetivo 2 · POE, auditoría 5S y estudio de tiempos
o2_5s = rng("DesarrolloObj.2",48,72,3,10,
            ["Dimensión","N.º","Criterio","Evidencia antes","Columna vacía","Antes (0-4)","Después (0-4)","Acción aplicada"])
if not o2_5s.empty:
    o2_5s = o2_5s.drop(columns=["Columna vacía"], errors="ignore")
    o2_5s["Dimensión"] = o2_5s["Dimensión"].ffill()

o2_poe = rng("DesarrolloObj.2",115,129,3,6,
             ["Paso","Actividad estándar","Punto clave (calidad/seguridad)","Tiempo objetivo (min)"])
o2_before = rng("DesarrolloObj.2",82,98,7,15,
                ["N.º","Actividad","Columna vacía","Clasificación","Causa","Obs. 1","Obs. 2","Promedio","Desv. estándar"])
if not o2_before.empty:
    o2_before = o2_before.drop(columns=["Columna vacía"], errors="ignore")
    o2_before = o2_before.dropna(subset=["Actividad"]).reset_index(drop=True)
o2_after = rng("DesarrolloObj.2",141,157,3,10,
               ["N.º","Actividad","Clasificación","Herramienta","Obs. 1","Obs. 2","Promedio","Desv. estándar"])
if not o2_after.empty:
    o2_after = o2_after.dropna(subset=["Actividad"]).reset_index(drop=True)
o2_time_mix = pd.DataFrame([
    ["VA",180.0,168.0],
    ["NVA",71.25,3.0],
    ["NVAN",120.0,117.0],
], columns=["Componente","Antes (min)","Después (min)"])
o2_metrics = pd.DataFrame([
    ["Tiempo de ciclo del servicio",371.25,288.0,"min/servicio"],
    ["Tiempo sin valor agregado (NVA)",71.25,3.0,"min/servicio"],
    ["Cumplimiento general 5S",14.0,78.0,"%"],
], columns=["Indicador","Antes","Después","Unidad"])

# Objetivo 3 · OWAS, medidas ergonómicas y tiempos
o3_owas = rng("DesarroloObje.3",93,97,3,11,
              ["Registro","Operación","Espalda","Brazos","Piernas","Carga","Código OWAS","Categoría","Acción"])
o3_back = rng("DesarroloObje.3",103,106,3,6,
              ["Código","Posición","Frecuencia","Frecuencia relativa"])
o3_arms = rng("DesarroloObje.3",129,131,3,7,
              ["Segmento","Posición","Frecuencia","Frecuencia relativa","Referencia"])
o3_legs = rng("DesarroloObje.3",112,118,3,6,
              ["Código","Posición","Frecuencia","Frecuencia relativa"])
o3_priority = rng("DesarroloObje.3",145,149,3,8,
                  ["Actividad","Categoría postural","Frecuencia","Duración","Viabilidad","Ponderación"])
o3_measures = rng("DesarroloObje.3",161,165,3,7,
                  ["Actividad","Hallazgo ergonómico","Causa operativa","Medida de ingeniería","Control administrativo"])
o3_verify = rng("DesarroloObje.3",173,177,9,13,
                ["Código","Elemento verificado","Criterio","Resultado","Cumplimiento"])
o3_before = rng("DesarroloObje.3",215,219,3,8,
                ["Código","Actividad","Categoría OWAS","Ciclos","Tiempo total","Tiempo promedio"])
o3_after = rng("DesarroloObje.3",271,275,3,7,
               ["Código","Actividad","Ciclos","Tiempo total","Tiempo promedio"])
o3_std_before = rng("DesarroloObje.3",244,248,3,8,
                    ["Actividad","TO (min)","FV","TN (min)","Suplemento","TE (min)"])
o3_std_after = rng("DesarroloObje.3",282,286,3,8,
                   ["Actividad","TO (min)","FV","TN (min)","Suplemento","TE (min)"])
o3_compare = rng("DesarroloObje.3",292,296,3,7,
                 ["Actividad","TE inicial","TE mejorado","Reducción (min)","Mejora (%)"])
for _df in [o3_owas, o3_priority, o3_measures, o3_before, o3_after, o3_std_before, o3_std_after, o3_compare]:
    if "Actividad" in _df.columns:
        _df.dropna(subset=["Actividad"], inplace=True)

# Objetivo 4 · Kardex, ABC, conteo cíclico y control de herramientas
o4_movements = rng("Copia de DesarrolloObj.4 1",281,360,2,9,
                   ["Fecha","Descripción","Código","Documento","Entrada","Salida","Saldo","Detalle"])
o4_abc = rng("Copia de DesarrolloObj.4 1",313,321,12,18,
             ["Código","Descripción","Consumo anual","Precio unitario","Valor anual","% valor","% acumulado"])
o4_cycle = rng("Copia de DesarrolloObj.4 1",434,481,2,11,
               ["Ronda","Descripción","Código","Fecha","Clase","Tolerancia","Según registro","Conteo físico","Diferencia","¿Exacto?"])
o4_tools = rng("Copia de DesarrolloObj.4 1",241,243,2,9,
               ["N.º","Código","Herramienta","Según cuaderno","Realidad al 30/09","Columna vacía","Veracidad","Qué pasó"])
if not o4_tools.empty:
    o4_tools = o4_tools.drop(columns=["Columna vacía"], errors="ignore")
o4_movements = o4_movements.dropna(subset=["Fecha","Descripción"]).reset_index(drop=True)
o4_abc = o4_abc.dropna(subset=["Código","Valor anual"]).reset_index(drop=True)
o4_compare = rng("Copia de DesarrolloObj.4 1",493,499,2,8,
                 ["Aspecto","Columna B","Antes (cuaderno)","Columna E","Columna F","Columna G","Después (Kardex + ABC)"])
if not o4_compare.empty:
    o4_compare = o4_compare[["Aspecto","Antes (cuaderno)","Después (Kardex + ABC)"]].dropna(subset=["Aspecto"]).reset_index(drop=True)
if not o4_cycle.empty:
    o4_cycle = o4_cycle.dropna(subset=["Ronda","Código"]).reset_index(drop=True)
    # Las rondas se nombran con su fecha para que coincidan con las tarjetas y los gráficos.
    RONDA_FECHA = {"1. Antes":"R1 · 30/09","2. Después":"R2 · 15/10",
                   "3. Control 31/10":"R3 · 31/10","4. Control 21/11":"R4 · 21/11"}
    o4_cycle["Ronda"] = o4_cycle["Ronda"].map(lambda x: RONDA_FECHA.get(str(x).strip(), x))
if not o4_cycle.empty:
    cyc_tmp = o4_cycle.copy()
    cyc_tmp["_exact"] = cyc_tmp["¿Exacto?"].astype(str).str.strip().str.lower().isin(["sí","si","true","1"])
    o4_rounds = cyc_tmp.groupby("Ronda", dropna=True).agg(
        **{"Ítems contados":("Código","count"),"Exactos":("_exact","sum")}
    ).reset_index()
    o4_rounds["ERI"] = o4_rounds["Exactos"] / o4_rounds["Ítems contados"].replace(0,np.nan)
else:
    o4_rounds = pd.DataFrame(columns=["Ronda","Ítems contados","Exactos","ERI"])

# Vales de herramientas (24 registros) y precios unitarios: ya estaban en la fuente y no
# se estaban leyendo. Sirven para la pestaña de herramientas y para valorizar en soles
# las diferencias del conteo cíclico.
o4_vales = rng("Copia de DesarrolloObj.4 1",377,400,2,11,
               ["N° vale","Herramienta","Código","Fecha salida","Obra","Responsable",
                "Retorno previsto","Retorno real","Situación","Días de retraso"])

def _estado_vale(situacion, dias):
    txt = str(situacion).strip().lower()
    if txt.startswith("devuelto"):
        d = safe_float(dias)
        return "Devuelto con retraso" if (pd.notna(d) and d > 0) else "Devuelto a tiempo"
    if txt.startswith("vencido"):
        return "Vencido sin devolver"
    return "En obra (vale vigente)"

if not o4_vales.empty:
    o4_vales = o4_vales.dropna(subset=["N° vale"]).reset_index(drop=True)
    o4_vales["Estado"] = [_estado_vale(x, y) for x, y in
                          zip(o4_vales["Situación"], o4_vales["Días de retraso"])]

o4_prices = rng("Copia de DesarrolloObj.4 1",506,517,2,4,["Código","Ítem","Precio unitario"])
if not o4_prices.empty:
    o4_prices = o4_prices.dropna(subset=["Código"]).reset_index(drop=True)
    o4_prices["Precio unitario"] = pd.to_numeric(o4_prices["Precio unitario"], errors="coerce")

# Clase ABC por código, tal como la asigna la fuente (incluye el ajuste por criticidad).
if not o4_cycle.empty and "Clase" in o4_cycle.columns:
    o4_clase = (o4_cycle.dropna(subset=["Código","Clase"])
                        .drop_duplicates(subset=["Código"])[["Código","Clase"]])
else:
    o4_clase = pd.DataFrame(columns=["Código","Clase"])


# ----------------------------- PÁGINA 1: RESUMEN EJECUTIVO -----------------------------
if page == PAGES[0]:
    hero("Centro de control de mejora operativa", "Resumen dinámico · Implementación y desempeño de los cuatro objetivos", C["navy"])
    section("Panel de control interactivo", "Los filtros de la barra lateral cambian el alcance de los indicadores y el resumen.")
    visible = list(OBJ.keys()) if global_obj=="Todos los objetivos" else [global_obj]
    k1,k2,k3,k4,k5=st.columns(5)
    with k1: kpi("Objetivos en vista",str(len(visible)),"De 4 objetivos",C["blue"])
    with k2: kpi("Herramientas",str(sum(len(TOOLS[x]) for x in visible)),"Módulos en la vista",C["teal"])
    with k3: kpi("Criterios 5S", "25" if "Objetivo 2" in visible else "—","Evaluación documentada",C["green"])
    with k4: kpi("Registros OWAS","400" if "Objetivo 3" in visible else "—","Observaciones posturales",C["orange"])
    with k5: kpi("Rondas de inventario","4" if "Objetivo 4" in visible else "—","Conteo cíclico",C["purple"])
    st.markdown("---")
    section("Flujo integrado de los cuatro objetivos", "La secuencia se mantiene visible como eje principal del proyecto.")
    flow_diagram()
    st.markdown("---")
    section("Resumen comparativo de indicadores principales")
    summary = pd.DataFrame([
        ["Objetivo 1","Horas improductivas mensuales",31.25,15.60,"h/mes","Reducción"],
        ["Objetivo 2","Tiempo de ciclo del servicio",371.25,288.00,"min/servicio","Reducción"],
        ["Objetivo 2","Cumplimiento general 5S",14,78,"%","Incremento"],
        ["Objetivo 3","Tiempo estándar por operación",72.94,56.47,"min/operación","Reducción"],
        ["Objetivo 4","Exactitud ERI",58.33,100,"%","Incremento"],
        ["Objetivo 4","Herramientas devueltas a tiempo",33.3,75,"%","Incremento"],
    ],columns=["Objetivo","Indicador","Antes","Después","Unidad","Tipo de mejora"])
    if global_obj!="Todos los objetivos": summary=summary[summary["Objetivo"]==global_obj]
    if stage_filter == "Antes (AS-IS)":
        summary_view = summary[["Objetivo","Indicador","Antes","Unidad"]].copy()
    elif stage_filter == "Después (TO-BE)":
        summary_view = summary[["Objetivo","Indicador","Después","Unidad"]].copy()
    elif stage_filter == "Durante":
        summary_view = pd.DataFrame([
            ["Objetivo 1","Clasificación, reubicación y señalización","14 recursos; zonas ZA/ZB/ZC","Etapa de implementación"],
            ["Objetivo 2","POE y 5S","15 pasos POE; 25 criterios 5S","Etapa de implementación"],
            ["Objetivo 3","Intervención ergonómica","5 medidas y 5 registros de verificación (resultado simulado en matriz)","Etapa de implementación"],
            ["Objetivo 4","Kardex, ubicaciones y conteo cíclico","4 rondas de control","Etapa de implementación"],
        ],columns=["Objetivo","Implementación","Evidencia documentada","Etapa"])
        if global_obj != "Todos los objetivos":
            summary_view = summary_view[summary_view["Objetivo"]==global_obj]
    else:
        summary_view = summary
    summary=edit_table(summary_view,f"summary_main_{stage_filter}_{global_obj}",300)
    csum1,csum2=st.columns(2)
    with csum1: kpi("Registros en vista",str(len(summary)),"Según filtros activos",C["blue"])
    with csum2: kpi("Valores posteriores disponibles",str(int(summary["Después"].notna().sum())) if "Después" in summary.columns else "—","No se imputan valores ausentes",C["teal"])
    chart_choice=st.radio("Cambiar visualización del resumen",
        ["Barras agrupadas","Dot plot","Heatmap","Radar normalizado","Treemap"], horizontal=True, key="summary_chart_type")
    if stage_filter == "Durante":
        fig=px.treemap(summary,path=["Objetivo","Implementación"],title="Mapa de actividades documentadas durante la implementación",
                       color="Objetivo",color_discrete_map={k:v["color"] for k,v in OBJ.items()})
    elif stage_filter == "Antes (AS-IS)" or stage_filter == "Después (TO-BE)":
        col = "Antes" if stage_filter == "Antes (AS-IS)" else "Después"
        fig=px.bar(summary,x="Indicador",y=col,color="Objetivo",
                   color_discrete_map={k:v["color"] for k,v in OBJ.items()},
                   title=f"Indicadores en etapa: {stage_filter}")
    elif chart_choice=="Barras agrupadas":
        m=summary.melt(id_vars=["Objetivo","Indicador","Unidad"],value_vars=["Antes","Después"],var_name="Etapa",value_name="Valor")
        fig=px.bar(m,x="Indicador",y="Valor",color="Etapa",barmode="group",
                   color_discrete_map={"Antes":"#AAB6C5","Después":C["teal"]},facet_col="Objetivo",facet_col_wrap=2,
                   title="Comparación AS-IS / TO-BE por indicador")
    elif stage_filter == "Durante":
        pass
    elif stage_filter == "Antes (AS-IS)" or stage_filter == "Después (TO-BE)":
        pass
    elif chart_choice=="Dot plot":
        fig=go.Figure()
        for _,r in summary.iterrows():
            fig.add_trace(go.Scatter(x=[r["Antes"],r["Después"]],y=[r["Indicador"]]*2,
                                     mode="lines+markers",name=r["Objetivo"],
                                     line=dict(width=4,color=OBJ[r["Objetivo"]]["color"]),
                                     marker=dict(size=12)))
        fig.update_layout(title="Desplazamiento de cada indicador entre etapas")
    elif chart_choice=="Heatmap":
        tmp=summary.copy()
        raw=(tmp["Después"]-tmp["Antes"])/tmp["Antes"].replace(0,np.nan)*100
        tmp["Mejora favorable (%)"]=np.where(tmp["Tipo de mejora"].eq("Reducción"),-raw,raw)
        fig=px.imshow(tmp.pivot_table(index="Objetivo",columns="Indicador",values="Mejora favorable (%)"),
                      color_continuous_scale="RdYlGn",text_auto=".1f",title="Mapa de calor · Mejora favorable (%)",aspect="auto")
    elif chart_choice=="Radar normalizado":
        tmp=summary.copy()
        tmp["Índice antes"]=100.0
        tmp["Índice después"]=np.where(
            tmp["Tipo de mejora"].eq("Reducción"),
            tmp["Antes"]/tmp["Después"]*100,
            tmp["Después"]/tmp["Antes"]*100
        )
        fig=go.Figure()
        for col,colr in [("Índice antes","#AAB6C5"),("Índice después",C["teal"])]:
            fig.add_trace(go.Scatterpolar(r=tmp[col].tolist(),theta=tmp["Indicador"].tolist(),fill="toself",name=col,line_color=colr))
        fig.update_layout(title="Índice de desempeño normalizado (antes = 100; mayor = mejor)")
    else:
        tmp=summary.copy()
        tmp["Cambio absoluto"]=abs(tmp["Después"]-tmp["Antes"])
        fig=px.treemap(tmp,path=["Objetivo","Indicador"],values="Cambio absoluto",color="Objetivo",
                       color_discrete_map={k:v["color"] for k,v in OBJ.items()},title="Magnitud absoluta de variación por indicador")
    show_chart(fig, "summary_chart")
    section("Lectura ejecutiva")
    st.info("El resumen compara indicadores operativos con sus unidades originales. No se suman minutos, porcentajes y unidades físicas en un único índice. La magnitud de mejora debe interpretarse dentro de cada indicador.")
    download_df(summary,"resumen_indicadores_operativos.csv","dl_summary")

# ----------------------------- PÁGINA 2: FLUJO INTEGRADO -----------------------------
elif page == PAGES[1]:
    hero("Flujo integrado de implementación", "Secuencia visual de los cuatro objetivos · Selecciona una etapa para explorar su contenido", C["cyan"])
    flow_diagram()
    st.markdown("---")
    left,right=st.columns([1,1])
    with left:
        chosen_obj=st.selectbox("Seleccionar objetivo",list(OBJ.keys()),key="flow_obj")
        chosen_step=st.selectbox("Seleccionar etapa",FLOW[chosen_obj],key="flow_step")
        idx=FLOW[chosen_obj].index(chosen_step)
        st.markdown(f'<div class="tool-panel"><span class="tag" style="background:{OBJ[chosen_obj]["color"]}">{chosen_obj}</span><h3>{chosen_step}</h3><p class="subtle">Etapa {idx+1} de {len(FLOW[chosen_obj])}</p><div style="height:9px;background:#E7EDF5;border-radius:20px"><div style="width:{(idx+1)/len(FLOW[chosen_obj])*100}%;height:9px;background:{OBJ[chosen_obj]["color"]};border-radius:20px"></div></div><p style="margin-top:12px">Herramientas relacionadas: {", ".join(TOOLS[chosen_obj])}</p></div>',unsafe_allow_html=True)
    with right:
        # Sankey map of each objective's sequence, using nodes/links from actual flow definitions.
        labels=[]; srcs=[]; tgts=[]; vals=[]; colors=[]
        for obj,steps in FLOW.items():
            base=len(labels); labels.extend([f"{obj}: {x}" for x in steps])
            for j in range(len(steps)-1):
                srcs.append(base+j);tgts.append(base+j+1);vals.append(1);colors.append(OBJ[obj]["color"])
        fig=go.Figure(go.Sankey(node=dict(label=labels,pad=15,thickness=14,
                         color=[OBJ[o]["color"] for o in FLOW for _ in FLOW[o]]),
                         link=dict(source=srcs,target=tgts,value=vals,
                                    color=[f"rgba({int(c[1:3],16)},{int(c[3:5],16)},{int(c[5:7],16)},0.32)" for c in colors])))
        fig.update_layout(title="Sankey · Secuencia de etapas por objetivo")
        show_chart(fig,"integrated_sankey")
    st.markdown("---")
    section("Cronograma de redistribución del Objetivo 1")
    if not o1_timeline.empty:
        gantt=o1_timeline.copy()
        gantt["Inicio"]=range(len(gantt))
        gantt["Fin"]=gantt["Inicio"]+1
        fig=px.timeline(gantt,x_start="Inicio",x_end="Fin",y="Actividad",color="Actividad",
                         title="Programación de las cinco actividades de redistribución")
        fig.update_yaxes(autorange="reversed")
        show_chart(fig,"o1_gantt")
        show_df=o1_timeline
        st.dataframe(show_df,use_container_width=True,hide_index=True)
    else:
        st.info("No se identificó cronograma estructurado para esta etapa.")

# ----------------------------- PÁGINA 3: OBJETIVO 1 -----------------------------
elif page == PAGES[2]:
    hero("Objetivo 1 · Optimización del flujo de preparación y despacho", "Clasificación ABC · Redistribución / Slotting · Kanban y gestión visual", C["blue"])
    k1,k2,k3,k4=st.columns(4)
    with k1:kpi("Horas improductivas antes","31.25 h/mes","Línea base",C["blue"])
    with k2:kpi("Horas improductivas después","15.60 h/mes","Dato registrado",C["green"])
    with k3:kpi("Reducción","50.08 %","31.25 → 15.60 h/mes",C["teal"])
    with k4:kpi("Recursos ABC","14","Valor anual listado: S/ 99,000",C["purple"])
    tabs=st.tabs(["ABC y Pareto","Slotting y zonas","Kanban y preparación","Diagnóstico Vester"])
    with tabs[0]:
        section("Clasificación ABC · Pareto de recursos","14 recursos representativos del inventario, con valor anual y participación acumulada.")
        abc_edit=edit_table(o1_pareto,"o1_abc_table",330)
        if not abc_edit.empty:
            col1,col2=st.columns([1.5,1])
            with col1: show_chart(make_pareto(abc_edit,"Código","Valor anual","Pareto de valor anual por recurso",C["blue"]),"o1_pareto")
            with col2:
                if "Clase" in abc_edit:
                    cls=abc_edit.groupby("Clase",dropna=False)["Valor anual"].sum().reset_index()
                    show_chart(donut(cls,"Clase","Valor anual","Participación del valor por clase",[C["red"],C["yellow"],C["green"]]),"o1_abc_donut")
            treemap=px.treemap(abc_edit,path=["Clase","Código"],values="Valor anual",color="Clase",
                               color_discrete_map={"A":C["red"],"B":C["yellow"],"C":C["green"]},
                               title="Treemap · Jerarquía de recursos ABC")
            show_chart(treemap,"o1_abc_treemap")
            download_df(abc_edit,"objetivo1_clasificacion_abc.csv","dl_o1_abc")
    with tabs[1]:
        section("Slotting · Recorrido y redistribución")
        if not o1_zones.empty:
            zones=edit_table(o1_zones,"o1_zones_table",270)
            if not zones.empty:
                d=zones.copy()
                d["Distancia numérica"]=d["Distancia"].astype(str).str.extract(r"([0-9.]+)")[0].astype(float)
                show_chart(px.bar(d,x="Actividad",y="Distancia numérica",color="Actividad",
                                  color_discrete_sequence=px.colors.qualitative.Bold,
                                  title="Distancia por actividad del recorrido actual",text="Distancia numérica"),"o1_zone_bar")
                show_chart(px.scatter(d,x="Secuencia",y="Distancia numérica",size="Distancia numérica",
                                      color="Actividad",symbol="Actividad",title="Dispersión del recorrido por secuencia"),"o1_zone_scatter")
        section("Mapa de reubicación de recursos")
        rel=edit_table(o1_reloc,"o1_relocation",330)
        if not rel.empty:
            rel["Zona"] = rel["Ubicación propuesta"].astype(str).str.extract(r"^(ZA|ZB|ZC)")
            counts=rel.groupby(["Categoría","Zona"],dropna=False).size().reset_index(name="Recursos")
            show_chart(px.sunburst(counts,path=["Categoría","Zona"],values="Recursos",
                                   color="Categoría",color_discrete_map={"A":C["red"],"B":C["yellow"],"C":C["green"]},
                                   title="Sunburst · Distribución propuesta por categoría y zona"),"o1_sunburst")
            download_df(rel,"objetivo1_matriz_reubicacion.csv","dl_o1_reloc")
        st.caption("La matriz base muestra la ubicación actual como 'Por levantar' y las ubicaciones propuestas ZA/ZB/ZC. El dashboard conserva ese estado sin asumir que la ejecución física ya fue verificada.")
    with tabs[2]:
        section("Kanban y gestión visual")
        stages=pd.DataFrame([["Pendiente",1],["En preparación",1],["Liberada",1]],columns=["Estado","Tarjeta de referencia"])
        st.markdown("""
        <div style="display:flex;gap:12px;flex-wrap:wrap">
        <div style="flex:1;min-width:150px;background:#FFF5D9;border:1px solid #F2D27B;padding:15px;border-radius:13px"><b>🟡 PENDIENTE</b><p>Solicitud recibida y por atender.</p></div>
        <div style="flex:1;min-width:150px;background:#E8F2FF;border:1px solid #A9C9F2;padding:15px;border-radius:13px"><b>🔵 EN PREPARACIÓN</b><p>Recursos en consolidación y verificación.</p></div>
        <div style="flex:1;min-width:150px;background:#E5F8EF;border:1px solid #9BDDBB;padding:15px;border-radius:13px"><b>🟢 LIBERADA</b><p>Solicitud lista para despacho.</p></div></div>
        """,unsafe_allow_html=True)
        section("Composición del tiempo inicial de preparación")
        act=edit_table(o1_activity,"o1_activity_table",280)
        if not act.empty:
            act["Tiempo (min)"]=pd.to_numeric(act["Tiempo (min)"],errors="coerce")
            c1,c2=st.columns(2)
            with c1: show_chart(donut(act,"Naturaleza","Tiempo (min)","Distribución del tiempo por naturaleza"),"o1_activity_donut")
            with c2: show_chart(px.funnel(act,x="Tiempo (min)",y="Actividad",title="Funnel · Etapas de preparación"),"o1_activity_funnel")
            download_df(act,"objetivo1_tiempos_preparacion.csv","dl_o1_activity")
        section("Indicadores operativos AS-IS / TO-BE")
        m=edit_table(o1_hours,"o1_metrics_table",240)
        if not m.empty:
            show_chart(px.bar(m.melt(id_vars=["Indicador","Unidad"],value_vars=["Antes","Después"],var_name="Etapa",value_name="Valor"),
                              x="Indicador",y="Valor",color="Etapa",barmode="group",
                              title="Indicadores operativos documentados",
                              color_discrete_map={"Antes":"#AAB6C5","Después":C["teal"]}),"o1_metrics")
            st.warning("La información disponible no registra una medición posterior explícita para el tiempo de preparación por solicitud ni para la distancia del recorrido. Solo las horas improductivas tienen comparación antes/después.")
    with tabs[3]:
        section("Matriz Vester · Influencia entre problemas")
        if not o1_vester.empty:
            v=o1_vester.copy()
            # Labels and matrix are kept from source cells, with blank/non-numeric cells treated as 0 for the heatmap.
            matrix=v.iloc[:,1:].copy()
            matrix.columns=[str(x) for x in v.iloc[0,1:]]
            matrix=matrix.iloc[1:9]
            matrix.index=[str(x) for x in v.iloc[1:9,0]]
            show_chart(make_heatmap(matrix,"Heatmap de influencia directa · Vester",C["blue"]),"o1_vester")
            st.dataframe(v,use_container_width=True,hide_index=True)
        section("Problemas y relación con herramientas")
        st.write("La matriz Vester identifica dificultades de priorización, ubicación y delimitación de una zona de preparación. La relación problema-herramienta se mantiene según la documentación del objetivo.")
    st.markdown("---")
    section("Resumen de la herramienta y estado de evidencia")
    st.info("Evidencia disponible: clasificación ABC de 14 recursos, recorrido actual de 120 m, distribución propuesta de zonas y reducción de horas improductivas mensuales. No se infiere un nuevo tiempo o distancia de recorrido sin una medición posterior documentada.")

# ----------------------------- PÁGINA 4: OBJETIVO 2 -----------------------------
elif page == PAGES[3]:
    hero("Objetivo 2 · Estandarización de procedimientos operativos", "POE · Metodología 5S · Checklists y gestión visual", C["teal"])
    k1,k2,k3,k4=st.columns(4)
    with k1:kpi("Tiempo de ciclo","371.25 → 288 min","Reducción 22.42 %",C["teal"])
    with k2:kpi("NVA","71.25 → 3 min","Reducción 95.79 %",C["green"])
    with k3:kpi("Cumplimiento 5S","14 % → 78 %","+64 puntos porcentuales",C["orange"])
    with k4:kpi("POE","15 pasos","Procedimiento estándar documentado",C["blue"])
    tabs=st.tabs(["POE y secuencia","5S y auditoría","Tiempos y movimientos","Checklists"])
    with tabs[0]:
        section("Procedimiento operativo estándar · 15 pasos")
        poe=edit_table(o2_poe,"o2_poe_table",390)
        if not poe.empty:
            poe["Tiempo objetivo (min)"]=pd.to_numeric(poe["Tiempo objetivo (min)"],errors="coerce")
            c1,c2=st.columns(2)
            with c1: show_chart(px.bar(poe,x="Tiempo objetivo (min)",y="Actividad estándar",orientation="h",
                                       color="Tiempo objetivo (min)",color_continuous_scale="Teal",
                                       title="Tiempo objetivo por paso del POE"),"o2_poe_bar")
            with c2: show_chart(px.treemap(poe,path=["Paso","Actividad estándar"],values="Tiempo objetivo (min)",
                                           color="Tiempo objetivo (min)",color_continuous_scale="Teal",
                                           title="Treemap · Distribución de tiempo objetivo"),"o2_poe_tree")
            download_df(poe,"objetivo2_poe_15_pasos.csv","dl_o2_poe")
    with tabs[1]:
        section("Auditoría 5S · 25 criterios")
        s5=edit_table(o2_5s,"o2_5s_table",480)
        if not s5.empty:
            # Summarize score by S using the criteria in the source; retain 0-4 scale.
            s5["Antes (0-4)"]=pd.to_numeric(s5["Antes (0-4)"],errors="coerce")
            s5["Después (0-4)"]=pd.to_numeric(s5["Después (0-4)"],errors="coerce")
            dims=s5.groupby("Dimensión",dropna=True)[["Antes (0-4)","Después (0-4)"]].mean().reset_index()
            c1,c2=st.columns(2)
            with c1:
                fig=go.Figure()
                fig.add_trace(go.Scatterpolar(r=dims["Antes (0-4)"],theta=dims["Dimensión"],fill="toself",name="Antes",line_color="#9AA8B8"))
                fig.add_trace(go.Scatterpolar(r=dims["Después (0-4)"],theta=dims["Dimensión"],fill="toself",name="Después",line_color=C["teal"]))
                fig.update_layout(title="Radar · Puntaje promedio por S",polar=dict(radialaxis=dict(range=[0,4])))
                show_chart(fig,"o2_5s_radar")
            with c2:
                pivot=s5.pivot_table(index="Dimensión",columns="Criterio",values="Después (0-4)",aggfunc="mean")
                show_chart(px.imshow(pivot,color_continuous_scale="YlGn",aspect="auto",
                                     title="Heatmap · Puntaje posterior por criterio",text_auto=".0f"),"o2_5s_heat")
            show_chart(px.bar(dims.melt(id_vars="Dimensión",value_vars=["Antes (0-4)","Después (0-4)"],var_name="Etapa",value_name="Puntaje"),
                              x="Dimensión",y="Puntaje",color="Etapa",barmode="group",
                              title="Comparación por dimensión 5S",
                              color_discrete_map={"Antes (0-4)":"#AAB6C5","Después (0-4)":C["teal"]}),"o2_5s_bar")
            download_df(s5,"objetivo2_auditoria_5s.csv","dl_o2_5s")
    with tabs[2]:
        section("Composición del ciclo del servicio")
        c1,c2=st.columns(2)
        with c1: show_chart(donut(o2_time_mix,"Componente","Antes (min)","Composición inicial VA / NVA / NVAN"),"o2_mix_before")
        with c2: show_chart(donut(o2_time_mix,"Componente","Después (min)","Composición mejorada VA / NVA / NVAN"),"o2_mix_after")
        show_chart(px.bar(o2_time_mix.melt(id_vars="Componente",value_vars=["Antes (min)","Después (min)"],var_name="Etapa",value_name="Minutos"),
                          x="Componente",y="Minutos",color="Etapa",barmode="group",
                          title="Comparación de componentes del tiempo de ciclo",
                          color_discrete_map={"Antes (min)":"#AAB6C5","Después (min)":C["teal"]}),"o2_time_mix")
        section("Tiempos por actividad · AS-IS y TO-BE")
        b=edit_table(o2_before,"o2_before_table",280)
        a=edit_table(o2_after,"o2_after_table",280)
        if not b.empty and not a.empty:
            left=b[["Actividad","Promedio"]].rename(columns={"Promedio":"Antes"})
            right=a[["Actividad","Promedio"]].rename(columns={"Promedio":"Después"})
            cmp=left.merge(right,on="Actividad",how="outer")
            show_chart(px.bar(cmp.melt(id_vars="Actividad",value_vars=["Antes","Después"],var_name="Etapa",value_name="Minutos"),
                              x="Actividad",y="Minutos",color="Etapa",barmode="group",
                              title="Tiempo promedio por actividad antes y después",
                              color_discrete_map={"Antes":"#AAB6C5","Después":C["teal"]}),"o2_activity_times")
            download_df(cmp,"objetivo2_comparacion_tiempos.csv","dl_o2_times")
        show_chart(make_waterfall(["Ciclo inicial","Reducción del ciclo","Ciclo mejorado"],[371.25,-83.25,288],
                                  "Waterfall · Reducción del tiempo de ciclo",C["teal"]),"o2_waterfall")
    with tabs[3]:
        section("Checklist y controles visuales")
        checks=pd.DataFrame([
            ["Orden de trabajo estándar","Formato OT", "Incluido en POE"],
            ["Retiro de herramientas","Vale firmado", "Incluido en POE"],
            ["Preparación del kit","Checklist por tipo de servicio", "Incluido en POE"],
            ["Verificación de energía","Confirmación previa y LOTO", "Incluido en POE"],
            ["Cierre del servicio","Registro de mediciones y firma", "Incluido en POE"],
        ],columns=["Punto de control","Evidencia / formato","Vinculación"])
        checks=edit_table(checks,"o2_checklist",300)
        show_chart(px.funnel(checks,x=[5,4,3,2,1],y="Punto de control",title="Secuencia de controles del servicio"),"o2_check_funnel")
        download_df(checks,"objetivo2_checklist.csv","dl_o2_checks")
    section("Indicadores operativos del Objetivo 2")
    m=edit_table(o2_metrics,"o2_metrics_table",250)
    if not m.empty:
        show_chart(px.bar(m,x="Indicador",y=["Antes","Después"],barmode="group",
                          title="Indicadores de desempeño antes y después",
                          color_discrete_sequence=["#AAB6C5",C["teal"]]),"o2_metrics_chart")

# ----------------------------- PÁGINA 5: OBJETIVO 3 -----------------------------
elif page == PAGES[4]:
    hero("Objetivo 3 · Evaluación y mejora ergonómica", "OWAS · Medidas de ingeniería ergonómica · Estudio de tiempos y movimientos", C["orange"])
    k1,k2,k3,k4=st.columns(4)
    with k1:kpi("Observaciones OWAS","400","5 fases × 80 registros",C["orange"])
    with k2:kpi("Operaciones evaluadas","5","10 ciclos por operación",C["blue"])
    with k3:kpi("Tiempo estándar","72.94 → 56.47 min","Reducción 22.58 %",C["green"])
    with k4:kpi("Registros de verificación","5","Resultado simulado consignado en la matriz",C["purple"])
    tabs=st.tabs(["Evaluación OWAS","Prioridad y medidas","Tiempos por operación","Estándar antes/después"])
    with tabs[0]:
        section("Registros de evaluación OWAS")
        ow=edit_table(o3_owas,"o3_owas_table",280)
        if not ow.empty:
            cat=ow.groupby("Categoría").size().reset_index(name="Registros")
            c1,c2=st.columns(2)
            with c1: show_chart(donut(cat,"Categoría","Registros","Distribución de categorías OWAS"),"o3_owas_donut")
            with c2: show_chart(px.bar(cat,x="Categoría",y="Registros",color="Categoría",
                                       title="Frecuencia de categorías OWAS"),"o3_owas_bar")
        section("Frecuencia de segmentos corporales")
        f1,f2,f3=st.columns(3)
        with f1:
            st.markdown("**Espalda**")
            show_chart(px.bar(o3_back,x="Posición",y="Frecuencia",color="Posición",title="Frecuencia · Espalda"),"o3_back")
        with f2:
            st.markdown("**Brazos**")
            show_chart(px.bar(o3_arms,x="Posición",y="Frecuencia",color="Posición",title="Frecuencia · Brazos"),"o3_arms")
        with f3:
            st.markdown("**Piernas**")
            show_chart(px.bar(o3_legs,x="Posición",y="Frecuencia",color="Posición",title="Frecuencia · Piernas"),"o3_legs")
        # Heatmap by body segment and posture counts, sourced frequencies
        posture=pd.concat([
            o3_back.assign(Segmento="Espalda")[["Segmento","Posición","Frecuencia"]],
            o3_arms.assign(Segmento="Brazos")[["Segmento","Posición","Frecuencia"]],
            o3_legs.assign(Segmento="Piernas")[["Segmento","Posición","Frecuencia"]],
        ],ignore_index=True)
        if not posture.empty:
            piv=posture.pivot_table(index="Segmento",columns="Posición",values="Frecuencia",aggfunc="sum",fill_value=0)
            show_chart(px.imshow(piv,color_continuous_scale="OrRd",text_auto=True,aspect="auto",
                                 title="Heatmap · Exposición postural por segmento"),"o3_posture_heat")
    with tabs[1]:
        section("Matriz de priorización de actividades")
        pr=edit_table(o3_priority,"o3_priority_table",260)
        if not pr.empty:
            pr["Ponderación"]=pd.to_numeric(pr["Ponderación"],errors="coerce")
            show_chart(px.scatter(pr,x="Frecuencia",y="Duración",size="Ponderación",color="Actividad",
                                  hover_data=["Viabilidad","Categoría postural"],
                                  title="Dispersión de criticidad · Frecuencia vs duración"),"o3_priority_scatter")
            show_chart(px.bar(pr.sort_values("Ponderación"),x="Ponderación",y="Actividad",orientation="h",
                              color="Ponderación",color_continuous_scale="Oranges",
                              title="Ranking de ponderación por actividad"),"o3_priority_rank")
        section("Medidas de ingeniería ergonómica")
        ms=edit_table(o3_measures,"o3_measures_table",280)
        if not ms.empty:
            show_chart(px.treemap(ms,path=["Actividad","Medida de ingeniería"],
                                  title="Mapa de medidas por actividad"),"o3_measures_tree")
        section("Verificación de implementación")
        ver=edit_table(o3_verify,"o3_verify_table",230)
        if not ver.empty:
            show_chart(gauge(float(pd.to_numeric(ver["Cumplimiento"],errors="coerce").mean()*100),
                             "Cumplimiento de elementos verificados",100,"%",C["orange"],100),"o3_verify_gauge")
    with tabs[2]:
        section("Tiempo observado por actividad · 10 ciclos por operación")
        b=edit_table(o3_before,"o3_before_time",250)
        a=edit_table(o3_after,"o3_after_time",250)
        if not b.empty and not a.empty:
            cmp=b[["Actividad","Tiempo promedio"]].merge(a[["Actividad","Tiempo promedio"]],on="Actividad",suffixes=(" antes"," después"))
            cmp.columns=["Actividad","Antes","Después"]
            show_chart(px.bar(cmp.melt(id_vars="Actividad",var_name="Etapa",value_name="Minutos"),
                              x="Actividad",y="Minutos",color="Etapa",barmode="group",
                              title="Tiempo promedio observado por operación",
                              color_discrete_map={"Antes":"#AAB6C5","Después":C["orange"]}),"o3_observed_bar")
            show_chart(px.scatter(cmp,x="Antes",y="Después",text="Actividad",color="Actividad",
                                  title="Dispersión · Tiempo observado antes vs después"),"o3_observed_scatter")
            download_df(cmp,"objetivo3_tiempos_observados.csv","dl_o3_observed")
    with tabs[3]:
        section("Tiempo estándar por actividad")
        std_b=edit_table(o3_std_before,"o3_std_before",250)
        std_a=edit_table(o3_std_after,"o3_std_after",250)
        if not std_b.empty and not std_a.empty:
            cmp=std_b[["Actividad","TE (min)"]].merge(std_a[["Actividad","TE (min)"]],on="Actividad",suffixes=(" antes"," después"))
            cmp.columns=["Actividad","Antes","Después"]
            show_chart(px.bar(cmp.melt(id_vars="Actividad",var_name="Etapa",value_name="TE (min)"),
                              x="Actividad",y="TE (min)",color="Etapa",barmode="group",
                              title="Tiempo estándar por operación",
                              color_discrete_map={"Antes":"#AAB6B8","Después":C["orange"]}),"o3_std_bar")
            show_chart(px.area(cmp,x="Actividad",y=["Antes","Después"],title="Área comparativa del tiempo estándar"),"o3_std_area")
            show_chart(make_waterfall(["Tiempo estándar inicial","Reducción","Tiempo estándar mejorado"],
                                      [72.94,-16.47,56.47],"Waterfall · Mejora del tiempo estándar",C["orange"]),"o3_std_waterfall")
            download_df(cmp,"objetivo3_tiempo_estandar.csv","dl_o3_std")
        section("Comparación de mejora por operación")
        cmp2=edit_table(o3_compare,"o3_compare_table",260)
        if not cmp2.empty:
            cmp2["Mejora (%)"]=pd.to_numeric(cmp2["Mejora (%)"],errors="coerce")*100
            show_chart(px.bar(cmp2,x="Actividad",y="Mejora (%)",color="Mejora (%)",
                              color_continuous_scale="Oranges",title="Mejora porcentual por operación"),"o3_improvement")

# ----------------------------- PÁGINA 6: OBJETIVO 4 -----------------------------
elif page == PAGES[5]:
    hero("Objetivo 4 · Control y exactitud del inventario", "Kardex · Ubicaciones codificadas · ABC y conteo cíclico · Control de salida y retorno", C["purple"])
    k1,k2,k3,k4=st.columns(4)
    with k1:kpi("ERI antes","58.33 %","7 de 12 ítems coinciden",C["red"])
    with k2:kpi("ERI después","100 %","Última ronda 21/11",C["green"])
    with k3:kpi("Promedio rondas 2–4","97.22 %","Tres controles posteriores",C["purple"])
    with k4:kpi("Vales devueltos a tiempo","75 %","18 de 24 vales · meta 70 %",C["blue"])
    tabs=st.tabs(["Kardex y movimientos","ABC y ubicaciones","Conteo cíclico","Control de herramientas"])
    with tabs[0]:
        section("Registro de entradas y salidas")
        mov=edit_table(o4_movements,"o4_movements_table",400)
        if not mov.empty:
            mov["Entrada"]=pd.to_numeric(mov["Entrada"],errors="coerce").fillna(0)
            mov["Salida"]=pd.to_numeric(mov["Salida"],errors="coerce").fillna(0)
            daily=mov.groupby("Fecha")[["Entrada","Salida"]].sum().reset_index()
            por_item=(mov.groupby("Código",as_index=False)[["Entrada","Salida"]].sum()
                         .sort_values("Salida"))
            por_item=por_item.melt(id_vars="Código",value_vars=["Entrada","Salida"],
                                   var_name="Movimiento",value_name="Unidades")
            c1,c2=st.columns(2)
            with c1:
                show_chart(px.bar(por_item,x="Unidades",y="Código",color="Movimiento",
                                  orientation="h",barmode="group",text_auto=".0f",
                                  color_discrete_map={"Entrada":C["teal"],"Salida":C["purple"]},
                                  title="Entradas y salidas acumuladas por ítem",
                                  labels={"Código":""}),"o4_mov_item")
            with c2:
                show_chart(px.bar(daily,x="Fecha",y=["Entrada","Salida"],barmode="group",
                                  color_discrete_sequence=[C["teal"],C["purple"]],
                                  title="Movimientos registrados por fecha",
                                  labels={"value":"Unidades","Fecha":""}),"o4_mov_fecha")
            download_df(mov,"objetivo4_movimientos_kardex.csv","dl_o4_mov")
    with tabs[1]:
        section("Clasificación ABC del inventario")
        abc=edit_table(o4_abc,"o4_abc_table",300)
        if not abc.empty:
            abc["Valor anual"]=pd.to_numeric(abc["Valor anual"],errors="coerce")
            abc=abc[abc["Código"].astype(str).str.strip().str.upper()!="TOTAL"]
            if not o4_clase.empty:
                abc=abc.merge(o4_clase,on="Código",how="left")
            if "Clase" not in abc.columns: abc["Clase"]="Sin clase"
            abc["Clase"]=abc["Clase"].fillna("Sin clase")
            COLOR_CLASE={"A":C["red"],"B":C["yellow"],"C":C["green"],"Sin clase":C["slate"]}
            c1,c2=st.columns([3,2])
            with c1:
                show_chart(px.bar(abc.sort_values("Valor anual"),x="Valor anual",y="Código",
                                  orientation="h",color="Clase",text_auto=",.0f",
                                  color_discrete_map=COLOR_CLASE,
                                  category_orders={"Clase":["A","B","C","Sin clase"]},
                                  hover_data=["Descripción","Consumo anual"],
                                  title="Valor anual por ítem y clase ABC",
                                  labels={"Valor anual":"Valor anual (S/)","Código":""}),"o4_abc_bar")
            with c2:
                porclase=(abc.groupby("Clase",as_index=False)["Valor anual"].sum()
                             .sort_values("Clase"))
                show_chart(donut(porclase,"Clase","Valor anual",
                                 "Participación del valor por clase",
                                 [COLOR_CLASE.get(x,C["slate"]) for x in porclase["Clase"]]),
                           "o4_abc_donut")
            st.caption("La clase no se decide solo por el valor acumulado: EL-03 (kit de empalme) "
                       "es clase A por criticidad aunque represente el 1.6 % del valor, y HI-01 "
                       "queda en B. Por eso la tabla manda sobre cualquier curva acumulada.")
            st.caption("El ABC clasifica los 9 materiales de consumo. Las 3 herramientas "
                       "(HE-01, HE-02 y HE-03) no se consumen: se controlan con vales y se cuentan "
                       "en todas las rondas. Por eso el ERI se mide sobre 12 ítems y el ABC sobre 9.")
        section("Mapa de ubicaciones E-N-P")
        loc=pd.DataFrame([
            ["E01","N1","P1","EB-01","Electrobomba sumergible"],
            ["E01","N1","P2","EL-02","Tablero de control"],
            ["E01","N2","P1","EL-01","Cable sumergible"],
            ["E01","N2","P2","EL-03","Kit de empalme"],
            ["E02","N1","P1","HI-01","Tubería HDPE"],
            ["E02","N2","P1","HI-02","Válvula check"],
            ["E03","N2","P1","HI-03","Pernos"],
            ["E03","N2","P2","HI-04","Codo PVC"],
            ["E04","N1","P1","HE-01","Tecle"],
            ["E04","N2","P1","HE-02","Megóhmetro"],
            ["E04","N2","P2","HE-03","Llaves Stillson"],
        ],columns=["Estante","Nivel","Posición","Código","Recurso"])
        loc=edit_table(loc,"o4_locations",300)
        if not loc.empty:
            loc["Ubicación"]=loc["Estante"]+"-"+loc["Nivel"]+"-"+loc["Posición"]
            show_chart(px.scatter(loc,x="Estante",y="Nivel",color="Estante",symbol="Posición",
                                  hover_data=["Código","Recurso","Ubicación"],
                                  title="Mapa de ubicaciones codificadas"),"o4_location_map")
            download_df(loc,"objetivo4_ubicaciones.csv","dl_o4_loc")
    with tabs[2]:
        section("Evolución de la exactitud en las cuatro rondas",
                "Rondas registradas: 30/09, 15/10, 31/10 y 21/11/2026. La fuente reporta 97.22 % como promedio de las tres rondas posteriores.")
        rounds=edit_table(o4_rounds,"o4_rounds_table",240)
        if not rounds.empty:
            rr=rounds.copy()
            rr["ERI"]=pd.to_numeric(rr["ERI"],errors="coerce")
            rr["Etiqueta"]=(rr["ERI"]*100).map(lambda x:f"{x:.1f} %" if pd.notna(x) else "")
            fig_eri=px.line(rr,x="Ronda",y="ERI",markers=True,text="Etiqueta",
                            title="Evolución del ERI por ronda de conteo",
                            color_discrete_sequence=[C["purple"]])
            fig_eri.update_traces(textposition="top center")
            fig_eri.update_yaxes(tickformat=".0%",range=[.5,1.08])
            fig_eri.add_hline(y=.9,line_dash="dash",line_color=C["slate"],
                              annotation_text="Meta 90 %",annotation_position="bottom right")
            show_chart(fig_eri,"o4_eri_line")
            show_chart(gauge(float(rounds.iloc[-1]["ERI"])*100,"ERI última ronda",100,"%",C["purple"],90),"o4_eri_gauge")
            show_chart(px.bar(rounds,x="Ronda",y=["Ítems contados","Exactos"],barmode="group",
                              title="Ítems contados frente a registros exactos",
                              color_discrete_sequence=["#B9C5D3",C["purple"]]),"o4_rounds_bar")
        cyc=edit_table(o4_cycle,"o4_cycle_detail",420)
        if not cyc.empty:
            cyc["Diferencia"]=pd.to_numeric(cyc["Diferencia"],errors="coerce")
            diff=cyc.groupby(["Ronda","Código","Descripción"],as_index=False)["Diferencia"].sum()
            val=pd.DataFrame()
            if not o4_prices.empty:
                val=diff.merge(o4_prices[["Código","Precio unitario"]],on="Código",how="left")
                val["Valor de la diferencia (S/)"]=(val["Diferencia"].abs()*
                                                    val["Precio unitario"]).round(2)
                val=val[val["Valor de la diferencia (S/)"]>0]
            if not val.empty:
                show_chart(px.bar(val.sort_values("Valor de la diferencia (S/)"),
                                  x="Valor de la diferencia (S/)",y="Descripción",
                                  orientation="h",color="Ronda",barmode="group",text_auto=",.0f",
                                  hover_data=["Código","Diferencia","Precio unitario"],
                                  title="Valor de las diferencias por artículo y ronda (S/)",
                                  labels={"Descripción":""}),"o4_cycle_diff_valor")
                st.caption("Se muestra el valor en soles y no las unidades: 50 m de cable y "
                           "1 electrobomba no son comparables en el mismo eje. En soles sí, y ahí "
                           "se ve que la electrobomba centrífuga es la pérdida mayor (S/ 620) "
                           "aunque sea un solo equipo.")
                st.caption("Un ítem puede tener diferencia y aun así contar como exacto si queda "
                           "dentro de su tolerancia (A 0 %, B 2 %, C 5 %). Por eso en R3 aparecen "
                           "cuatro barras y el ERI de esa ronda es 11 de 12.")
            else:
                show_chart(px.bar(diff,x="Descripción",y="Diferencia",color="Ronda",barmode="group",
                                  title="Diferencias físicas por artículo y ronda"),"o4_cycle_diff")
            download_df(cyc,"objetivo4_conteo_ciclico.csv","dl_o4_cycle")
    with tabs[3]:
        section("Situación de los 24 vales de herramientas",
                "Un vale por cada salida, con su fecha de retorno prevista y la real.")
        vales=edit_table(o4_vales,"o4_vales_table",330)
        if not vales.empty and "Estado" in vales.columns:
            est=vales.groupby("Estado",as_index=False).size().rename(columns={"size":"Vales"})
            ORDEN=["Devuelto a tiempo","Devuelto con retraso","Vencido sin devolver",
                   "En obra (vale vigente)"]
            est["_o"]=est["Estado"].map({k:i for i,k in enumerate(ORDEN)}).fillna(9)
            est=est.sort_values("_o").drop(columns="_o")
            PAL={"Devuelto a tiempo":C["green"],"Devuelto con retraso":C["yellow"],
                 "Vencido sin devolver":C["red"],"En obra (vale vigente)":C["slate"]}
            c1,c2=st.columns([2,3])
            with c1:
                show_chart(donut(est,"Estado","Vales","Situación de los 24 vales",
                                 [PAL.get(x,C["slate"]) for x in est["Estado"]]),"o4_vales_donut")
            with c2:
                ret=vales.copy()
                ret["Días de retraso"]=pd.to_numeric(ret["Días de retraso"],errors="coerce").fillna(0)
                porresp=(ret.groupby("Responsable",as_index=False)["Días de retraso"].sum()
                            .sort_values("Días de retraso"))
                show_chart(px.bar(porresp,x="Días de retraso",y="Responsable",orientation="h",
                                  text_auto=".0f",color_discrete_sequence=[C["purple"]],
                                  title="Días de retraso acumulados por responsable",
                                  labels={"Responsable":""}),"o4_vales_resp")
            download_df(vales,"objetivo4_vales_herramientas.csv","dl_o4_vales")

        section("Auditoría del cuaderno al 30/09 · las tres herramientas")
        tools=edit_table(o4_tools,"o4_tools_table",220)
        if not tools.empty and "Veracidad" in tools.columns:
            ver=tools.groupby("Veracidad",as_index=False).size().rename(columns={"size":"Herramientas"})
            show_chart(donut(ver,"Veracidad","Herramientas",
                             "¿El cuaderno decía dónde estaba la herramienta?",
                             [C["green"] if str(x).strip().lower().startswith("s") else C["red"]
                              for x in ver["Veracidad"]]),"o4_tools_donut")
            st.caption("De las 3 herramientas auditadas el 30/09, solo 1 tenía un registro veraz: "
                       "ese es el 33.3 % que aparece como punto de partida. Se cuentan herramientas, "
                       "no vales.")
        st.markdown("""
        <div class="tool-panel">
        <b>Comparación de la gestión de herramientas</b>
        <ul>
        <li><b>Antes:</b> salidas sin vale formal y retornos que no siempre se registraban.</li>
        <li><b>Después:</b> vale de salida y retorno, fecha prevista de devolución y alerta de vencimiento.</li>
        </ul>
        </div>""",unsafe_allow_html=True)
        # Actual operational indicators; no cost values.
        show_chart(go.Figure(go.Bar(x=["Antes","Después"],y=[33.3,75],
                                    marker_color=["#AAB6C5",C["purple"]],
                                    text=["33.3%","75.0%"],textposition="outside")).update_layout(
                                    title="Herramientas devueltas a tiempo (%)",yaxis_title="%"),"o4_return_bar")
        st.caption("Las dos barras no tienen la misma base: el 33.3 % son herramientas con registro "
                   "veraz (1 de 3 auditadas el 30/09) y el 75 % son vales devueltos a tiempo "
                   "(18 de 24). La fuente los reporta como un solo indicador; conviene unificar el "
                   "criterio en el Excel antes de la sustentación.")
    section("Comparación del sistema de inventario")
    if not o4_compare.empty:
        st.dataframe(o4_compare,use_container_width=True,hide_index=True)

# ----------------------------- PÁGINA 7: COMPARATIVA GENERAL -----------------------------
elif page == PAGES[6]:
    hero("Comparativa general · Impacto de los cuatro objetivos", "Lectura transversal de los resultados operativos AS-IS / TO-BE", C["pink"])
    comp=pd.DataFrame([
        ["O1","Horas improductivas mensuales",31.25,15.60,"h/mes","Menor es mejor"],
        ["O2","Tiempo de ciclo del servicio",371.25,288.00,"min/servicio","Menor es mejor"],
        ["O2","Tiempo sin valor eliminable (NVA)",71.25,3.00,"min/servicio","Menor es mejor"],
        ["O2","Cumplimiento general 5S",14.0,78.0,"%","Mayor es mejor"],
        ["O3","Tiempo estándar por operación",72.94,56.47,"min/operación","Menor es mejor"],
        ["O4","Exactitud del registro (ERI)",58.33,100.0,"%","Mayor es mejor"],
        ["O4","Herramientas devueltas a tiempo",33.3,75.0,"%","Mayor es mejor"],
    ],columns=["Objetivo","Indicador","Antes","Después","Unidad","Criterio"])
    comp["Variación absoluta"]=comp["Después"]-comp["Antes"]
    comp["Variación relativa (%)"]=np.where(comp["Antes"]!=0,(comp["Después"]-comp["Antes"])/comp["Antes"]*100,np.nan)
    comp=edit_table(comp,"comparative_table",420)
    section("Visualización comparativa configurable")
    metric_sel=st.selectbox("Selecciona indicador",comp["Indicador"].tolist(),key="comp_metric")
    row=comp[comp["Indicador"]==metric_sel].iloc[0]
    c1,c2,c3=st.columns(3)
    with c1:kpi("Antes",f'{row["Antes"]:,.2f}',row["Unidad"],C["slate"])
    with c2:kpi("Después",f'{row["Después"]:,.2f}',row["Unidad"],C["teal"])
    with c3:kpi("Variación",f'{row["Variación relativa (%)"]:+.2f}%',"Cambio relativo",C["pink"])
    chart_type=st.radio("Tipo de gráfico",
        ["Barras agrupadas","Waterfall","Dot plot","Gauge de mejora","Bullet comparativo","Heatmap por objetivo"],
        horizontal=True, key="comparison_chart_type")
    if chart_type=="Barras agrupadas":
        fig=go.Figure()
        fig.add_bar(x=["Antes","Después"],y=[row["Antes"],row["Después"]],marker_color=["#AAB6C5",OBJ.get("Objetivo "+row["Objetivo"][-1],{}).get("color",C["pink"])],text=[row["Antes"],row["Después"]],textposition="outside")
        fig.update_layout(title=metric_sel,yaxis_title=row["Unidad"])
    elif chart_type=="Waterfall":
        diff=row["Después"]-row["Antes"]
        fig=go.Figure(go.Waterfall(x=["Antes","Variación","Después"],y=[row["Antes"],diff,row["Después"]],
                                   measure=["absolute","relative","total"],
                                   increasing={"marker":{"color":C["green"]}},decreasing={"marker":{"color":C["red"]}},
                                   totals={"marker":{"color":C["pink"]}}))
        fig.update_layout(title=f"Waterfall · {metric_sel}")
    elif chart_type=="Dot plot":
        fig=go.Figure(go.Scatter(x=[row["Antes"],row["Después"]],y=["Antes","Después"],mode="lines+markers+text",
                                 text=[f'{row["Antes"]:.2f}',f'{row["Después"]:.2f}'],
                                 textposition="top center",line=dict(color=C["pink"],width=4),marker=dict(size=15)))
        fig.update_layout(title=f"Dot plot · {metric_sel}",xaxis_title=row["Unidad"])
    elif chart_type=="Gauge de mejora":
        improvement=abs(row["Variación relativa (%)"])
        fig=gauge(improvement,f"Magnitud del cambio · {metric_sel}",max(100,improvement*1.15),"%",C["pink"])
    elif chart_type=="Bullet comparativo":
        fig=go.Figure(go.Indicator(mode="number+gauge",value=row["Después"],
                                   title={"text":f'{metric_sel} · Después'},
                                   gauge={"shape":"bullet","axis":{"range":[0,max(row["Antes"],row["Después"])*1.2]},
                                          "bar":{"color":C["pink"]},
                                          "steps":[{"range":[0,row["Antes"]],"color":"#E8EDF3"}],
                                          "threshold":{"line":{"color":C["navy"],"width":3},"value":row["Antes"]}}))
        fig.update_layout(height=250)
    else:
        pivot=comp.pivot_table(index="Objetivo",columns="Indicador",values="Variación relativa (%)",aggfunc="mean")
        fig=px.imshow(pivot,color_continuous_scale="RdYlGn",text_auto=".1f",aspect="auto",
                      title="Heatmap de variación relativa por objetivo e indicador")
    show_chart(fig,"comp_dynamic_chart")
    section("Comparación del impacto principal por objetivo")
    main=pd.DataFrame([
        ["Objetivo 1","Horas improductivas mensuales",31.25,15.60,"h/mes",50.08],
        ["Objetivo 2","Tiempo de ciclo del servicio",371.25,288.00,"min/servicio",22.42],
        ["Objetivo 3","Tiempo estándar por operación",72.94,56.47,"min/operación",22.58],
        ["Objetivo 4","Exactitud ERI",58.33,100.00,"%","71.44"],
    ],columns=["Objetivo","Indicador principal","Antes","Después","Unidad","Cambio relativo (%)"])
    st.dataframe(main,use_container_width=True,hide_index=True)
    show_chart(px.bar(main,x="Objetivo",y="Cambio relativo (%)",color="Objetivo",
                      color_discrete_map={k:v["color"] for k,v in OBJ.items()},
                      text="Cambio relativo (%)",title="Variación relativa de los indicadores principales"),"comp_main")
    st.caption("El 71.44 % del Objetivo 4 corresponde al aumento relativo del ERI desde 58.33 % hasta 100 %. No es un índice global del objetivo. Las unidades de los indicadores son distintas y no deben sumarse.")
    section("Matriz de contribución de herramientas")
    contribution=pd.DataFrame([
        ["O1","Clasificación ABC","Priorizar recursos por valor anual","Pareto y clase ABC"],
        ["O1","Slotting","Reorganizar zonas y ubicaciones","Distancia y mapa de zonas"],
        ["O1","Kanban / gestión visual","Visualizar el estado de solicitudes","Estados de preparación"],
        ["O2","POE","Estandarizar la secuencia del servicio","Tiempo de ciclo"],
        ["O2","5S","Clasificar, ordenar, limpiar y sostener","Auditoría de 25 criterios"],
        ["O3","OWAS","Clasificar exposición postural","Categorías y frecuencias"],
        ["O3","Medidas ergonómicas","Modificar condiciones de operación","Matriz de medidas"],
        ["O3","Estudio de tiempos","Medir y comparar operaciones","Tiempo estándar"],
        ["O4","Kardex / ubicaciones","Controlar movimientos y localización","Registro y saldos"],
        ["O4","ABC / conteo cíclico","Priorizar y verificar existencias","ERI por ronda"],
        ["O4","Control de retorno","Registrar devolución de herramientas","Devolución a tiempo"],
    ],columns=["Objetivo","Herramienta","Función","Evidencia / indicador"])
    contribution=edit_table(contribution,"contribution_table",350)
    download_df(comp,"comparativa_operativa_cuatro_objetivos.csv","dl_comp")

# ----------------------------- PÁGINA 8: SEGUIMIENTO -----------------------------
elif page == PAGES[7]:
    hero("Seguimiento y control operativo", "Edición de indicadores, metas y registros de seguimiento · Sin modificar los datos base", C["navy"])
    st.info("Los valores ingresados en esta página se guardan en la sesión de Streamlit. Puedes descargar los registros editados en CSV; los datos integrados del proyecto no se modifican.")
    monitor=st.selectbox("Objetivo para seguimiento",list(OBJ.keys()),key="monitor_obj")
    color=OBJ[monitor]["color"]
    if monitor=="Objetivo 1":
        base=pd.DataFrame({"Mes":["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"],
                           "Horas improductivas reales":[np.nan]*12,"Meta (h/mes)":[15.6]*12})
        indicator="Horas improductivas mensuales"; unit="h/mes"; lower=True
    elif monitor=="Objetivo 2":
        base=pd.DataFrame({"Mes":["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"],
                           "Cumplimiento 5S real (%)":[np.nan]*12,"Meta (%)":[78.0]*12})
        indicator="Cumplimiento 5S"; unit="%"; lower=False
    elif monitor=="Objetivo 3":
        base=pd.DataFrame({"Mes":["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"],
                           "Tiempo estándar real (min)":[np.nan]*12,"Meta (min)":[56.47]*12})
        indicator="Tiempo estándar por operación"; unit="min"; lower=True
    else:
        base=pd.DataFrame({"Mes":["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"],
                           "ERI real (%)":[np.nan]*12,"Meta (%)":[90.0]*12})
        indicator="Exactitud del registro (ERI)"; unit="%"; lower=False
    edited=edit_table(base,f"monitor_{monitor}",390,
                      "Introduce únicamente mediciones reales. Los espacios vacíos significan que no hay registro.")
    value_col=[c for c in edited.columns if "real" in c.lower()][0]
    edited[value_col]=pd.to_numeric(edited[value_col],errors="coerce")
    valid=edited.dropna(subset=[value_col]).copy()
    if not valid.empty:
        avg=valid[value_col].mean()
        target_col=[c for c in edited.columns if "Meta" in c][0]
        target=edited[target_col].iloc[0]
        met= (avg<=target) if lower else (avg>=target)
        c1,c2,c3=st.columns(3)
        with c1:kpi("Promedio registrado",f"{avg:.2f}",unit,color)
        with c2:kpi("Meta",f"{target:.2f}",unit,C["navy"])
        with c3:kpi("Estado","CUMPLE" if met else "NO CUMPLE","Según promedio registrado",C["green"] if met else C["red"])
        fig=px.line(edited,x="Mes",y=[value_col,target_col],markers=True,
                    title=f"Seguimiento mensual · {indicator}",
                    color_discrete_sequence=[color,C["yellow"]])
        show_chart(fig,"monitor_line")
        edited["Desviación"]=edited[value_col]-edited[target_col]
        show_chart(px.bar(edited.dropna(subset=[value_col]),x="Mes",y="Desviación",
                          color="Desviación",color_continuous_scale="RdYlGn",
                          title="Desviación mensual respecto a la meta"),"monitor_deviation")
        download_df(edited,f"seguimiento_{monitor.lower().replace(' ','_')}.csv",f"dl_monitor_{monitor}")
    else:
        st.warning("Todavía no se han ingresado datos reales de seguimiento. El dashboard no rellenará los meses con valores simulados.")
    section("Panel de metas documentadas")
    goals=pd.DataFrame([
        ["Objetivo 1","Horas improductivas mensuales",15.6,"h/mes","≤"],
        ["Objetivo 2","Cumplimiento general 5S",78,"%","≥"],
        ["Objetivo 3","Tiempo estándar por operación",56.47,"min","≤"],
        ["Objetivo 4","Exactitud ERI",90,"%","≥"],
        ["Objetivo 4","Herramientas devueltas a tiempo",70,"%","≥"],
    ],columns=["Objetivo","Indicador","Meta","Unidad","Criterio"])
    st.dataframe(goals,use_container_width=True,hide_index=True)
    show_chart(px.bar(goals,x="Indicador",y="Meta",color="Objetivo",
                      color_discrete_map={k:v["color"] for k,v in OBJ.items()},
                      title="Metas operativas por indicador"),"goals_chart")

st.markdown("---")
st.caption("Corporación Rehobot · Dashboard dinámico de mejora operativa · Datos operativos integrados en el programa. No se muestran inversiones, costos, VAN, TIR, COK, ROI, B/C, PRI ni flujos de caja.")
