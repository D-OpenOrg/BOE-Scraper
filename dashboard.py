import os
import glob
import pandas as pd
import streamlit as st

st.set_page_config(page_title="BOE Subastas · Dashboard", page_icon="🏛️", layout="wide")

st.title("🏛️ BOE Subastas — Dashboard de Análisis")
st.markdown("Visualización interactiva de datos de subastas del Boletín Oficial del Estado.")

# --- Data loading ---
@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(path)
    return pd.read_csv(path, sep=";", encoding="utf-8-sig")

# Find available data files
csv_files = glob.glob("*.csv") + glob.glob("*.xlsx")
if not csv_files:
    st.warning("No se encontraron ficheros de datos (*.csv / *.xlsx) en el directorio actual.")
    st.info("Ejecuta uno de los scripts de extracción primero:\n```bash\npython boescraper_v2.py\n```")
    st.stop()

selected_file = st.sidebar.selectbox("📂 Fichero de datos", sorted(csv_files))
df = load_data(selected_file)

st.sidebar.markdown("---")
st.sidebar.markdown(f"**Filas cargadas:** {len(df):,}")
st.sidebar.markdown(f"**Columnas:** {len(df.columns)}")

# --- Filters ---
st.sidebar.header("🔍 Filtros")

if "Provincia" in df.columns:
    provincias = ["Todas"] + sorted(df["Provincia"].dropna().unique().tolist())
    prov_sel = st.sidebar.selectbox("Provincia", provincias)
    if prov_sel != "Todas":
        df = df[df["Provincia"] == prov_sel]

if "Tipo de subasta" in df.columns:
    tipos = ["Todos"] + sorted(df["Tipo de subasta"].dropna().unique().tolist())
    tipo_sel = st.sidebar.selectbox("Tipo de subasta", tipos)
    if tipo_sel != "Todos":
        df = df[df["Tipo de subasta"] == tipo_sel]

# --- KPIs ---
col1, col2, col3 = st.columns(3)
col1.metric("Total subastas", f"{len(df):,}")

if "Valor Subasta" in df.columns:
    def parse_monetary(s):
        try:
            return float(str(s).replace(".", "").replace(",", ".").replace(" €", "").strip())
        except Exception:
            return None
    df["_valor_num"] = df["Valor Subasta"].apply(parse_monetary)
    total_valor = df["_valor_num"].sum()
    col2.metric("Valor total subastas", f"{total_valor:,.0f} €" if total_valor else "N/A")
    col3.metric("Valor medio", f"{df['_valor_num'].mean():,.0f} €" if df['_valor_num'].mean() else "N/A")

st.markdown("---")

# --- Charts ---
col_a, col_b = st.columns(2)

with col_a:
    if "Provincia" in df.columns:
        st.subheader("📍 Subastas por Provincia (Top 15)")
        top_prov = df["Provincia"].value_counts().head(15)
        st.bar_chart(top_prov)

with col_b:
    if "Tipo de subasta" in df.columns:
        st.subheader("📋 Subastas por Tipo")
        tipo_counts = df["Tipo de subasta"].value_counts()
        st.bar_chart(tipo_counts)

# Valor distribution
if "_valor_num" in df.columns and df["_valor_num"].dropna().shape[0] > 0:
    st.subheader("💰 Distribución de Valor de Subasta")
    valor_data = df["_valor_num"].dropna()
    st.bar_chart(valor_data.value_counts(bins=20, sort=False))

# --- Raw data ---
st.subheader("📄 Datos cargados")
st.dataframe(df.drop(columns=["_valor_num"], errors="ignore"), use_container_width=True)
