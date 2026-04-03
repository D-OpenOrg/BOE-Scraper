"""
dashboard.py — Dashboard de visualización de subastas BOE con Streamlit.

Uso · Usage:
    streamlit run dashboard.py
    streamlit run dashboard.py -- --db subastas.db
    streamlit run dashboard.py -- --csv subastas_2023.csv
"""

import argparse
import os
import sys

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Configuración de página
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="BOE-Scraper · Dashboard",
    page_icon="🏛️",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Carga de datos
# ---------------------------------------------------------------------------

def _parse_source_args():
    """Extrae --db, --csv o --table de sys.argv (ignorando argumentos de Streamlit)."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--db", default=None)
    parser.add_argument("--csv", default=None)
    parser.add_argument("--table", default="subastas",
                        help="Nombre de la tabla SQLite a leer. Por defecto: subastas")
    # Streamlit passes its own args; parse_known_args silently ignores them
    args, _ = parser.parse_known_args()
    return args


@st.cache_data(show_spinner="Cargando datos…")
def load_data(source_db: str | None, source_csv: str | None, table: str) -> pd.DataFrame:
    if source_db and os.path.exists(source_db):
        from sqlalchemy import create_engine
        engine = create_engine(f"sqlite:///{source_db}")
        df = pd.read_sql(f"SELECT * FROM \"{table}\"", con=engine)
        return df
    if source_csv and os.path.exists(source_csv):
        return pd.read_csv(source_csv, sep=";", encoding="utf-8-sig")
    return pd.DataFrame()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

MONEY_COLS = ["Valor Subasta", "Valor Tasación", "Puja Mínima", "Puja Final",
              "Valor Subasta Lote", "Valor Tasación Lote"]


def _to_numeric(series: pd.Series) -> pd.Series:
    """Convierte columnas monetarias con formato español a float."""
    return (
        series.astype(str)
        .str.replace(r"\.", "", regex=True)
        .str.replace(",", ".", regex=False)
        .str.replace(r"\s*€.*", "", regex=True)
        .pipe(pd.to_numeric, errors="coerce")
    )


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    for col in MONEY_COLS:
        if col in df.columns:
            df[col] = _to_numeric(df[col])
    for col in ["Fecha de inicio", "Fecha de conclusión"]:
        if col in df.columns:
            df[col] = pd.to_datetime(
                df[col].astype(str).str.extract(r"(\d{2}-\d{2}-\d{4})")[0],
                format="%d-%m-%Y",
                errors="coerce",
            )
    return df


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

def main():
    args = _parse_source_args()
    df_raw = load_data(args.db, args.csv, args.table)

    st.title("🏛️ BOE-Scraper · Dashboard de Subastas")

    # ------------------------------------------------------------------
    # Carga manual si no se pasó fichero por argumento
    # ------------------------------------------------------------------
    if df_raw.empty:
        st.info(
            "No se ha cargado ningún fichero. Usa el panel lateral para cargar un CSV "
            "o pasa `--csv <ruta>` / `--db <ruta>` al arrancar Streamlit."
        )
        uploaded = st.sidebar.file_uploader("Cargar CSV de subastas", type=["csv"])
        if uploaded:
            df_raw = pd.read_csv(uploaded, sep=";", encoding="utf-8-sig")
        else:
            st.stop()

    df = _prepare(df_raw.copy())

    # ------------------------------------------------------------------
    # Métricas globales
    # ------------------------------------------------------------------
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total subastas", f"{len(df):,}")
    col2.metric("Provincias", df["Provincia"].nunique() if "Provincia" in df.columns else "—")

    if "Valor Subasta" in df.columns:
        media = df["Valor Subasta"].mean()
        col3.metric("Valor medio subasta", f"{media:,.0f} €" if pd.notna(media) else "—")
    else:
        col3.metric("Valor medio subasta", "—")

    if "Puja Final" in df.columns:
        puja_media = df["Puja Final"].mean()
        col4.metric("Puja final media", f"{puja_media:,.0f} €" if pd.notna(puja_media) else "—")
    else:
        col4.metric("Puja final media", "—")

    st.divider()

    # ------------------------------------------------------------------
    # Filtros
    # ------------------------------------------------------------------
    with st.sidebar:
        st.header("Filtros")

        if "Provincia" in df.columns:
            provincias = sorted(df["Provincia"].dropna().unique())
            sel_prov = st.multiselect("Provincia", provincias, default=[])
            if sel_prov:
                df = df[df["Provincia"].isin(sel_prov)]

        if "Tipo de subasta" in df.columns:
            tipos = sorted(df["Tipo de subasta"].dropna().unique())
            sel_tipo = st.multiselect("Tipo de subasta", tipos, default=[])
            if sel_tipo:
                df = df[df["Tipo de subasta"].isin(sel_tipo)]

        if "Fecha de inicio" in df.columns and df["Fecha de inicio"].notna().any():
            min_d = df["Fecha de inicio"].min()
            max_d = df["Fecha de inicio"].max()
            rango = st.date_input("Rango de fechas", value=(min_d, max_d))
            if len(rango) == 2:
                df = df[
                    (df["Fecha de inicio"] >= pd.Timestamp(rango[0]))
                    & (df["Fecha de inicio"] <= pd.Timestamp(rango[1]))
                ]

    # ------------------------------------------------------------------
    # Gráficos
    # ------------------------------------------------------------------
    tab1, tab2, tab3 = st.tabs(["📊 Distribución", "🗺️ Geografía", "📋 Datos"])

    with tab1:
        c1, c2 = st.columns(2)
        with c1:
            if "Provincia" in df.columns:
                st.subheader("Subastas por provincia")
                conteo = df["Provincia"].value_counts().head(20)
                st.bar_chart(conteo)

        with c2:
            if "Valor Subasta" in df.columns and df["Valor Subasta"].notna().any():
                st.subheader("Distribución del Valor de Subasta")
                hist_data = df["Valor Subasta"].dropna()
                st.bar_chart(hist_data.value_counts(bins=20).sort_index())

    with tab2:
        if "Provincia" in df.columns:
            st.subheader("Mapa de calor — subastas por provincia")
            prov_count = df["Provincia"].value_counts().reset_index()
            prov_count.columns = ["Provincia", "Subastas"]
            st.dataframe(prov_count, use_container_width=True)
        else:
            st.info("No hay datos de provincia disponibles.")

    with tab3:
        st.subheader(f"Tabla de datos ({len(df):,} filas)")
        st.dataframe(df, use_container_width=True, height=500)

        csv_bytes = df.to_csv(index=False, sep=";").encode("utf-8-sig")
        st.download_button(
            "⬇️ Descargar CSV filtrado",
            data=csv_bytes,
            file_name="subastas_filtrado.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
