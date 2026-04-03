"""
upload_to_db.py — Carga el CSV generado por los extractores en una base de datos SQLite.

Uso · Usage:
    python upload_to_db.py --input subastas_2023.csv
    python upload_to_db.py --input subastas_2023.csv --db subastas.db --table subastas
"""

import re

import argparse
import logging
import os
import sys

import pandas as pd
from sqlalchemy import create_engine, inspect, text

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Carga un CSV de subastas del BOE en una base de datos SQLite."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Ruta al fichero CSV de entrada (separador ';', codificación UTF-8-BOM).",
    )
    parser.add_argument(
        "--db",
        default="subastas.db",
        help="Ruta a la base de datos SQLite de destino. Por defecto: subastas.db",
    )
    parser.add_argument(
        "--table",
        default="subastas",
        help="Nombre de la tabla de destino. Por defecto: subastas",
    )
    parser.add_argument(
        "--if-exists",
        choices=["fail", "replace", "append"],
        default="append",
        help="Comportamiento si la tabla ya existe: fail | replace | append (por defecto).",
    )
    return parser.parse_args()


_SAFE_TABLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_table_name(name: str) -> str:
    """Raises ValueError if *name* is not a safe SQL identifier."""
    if not _SAFE_TABLE_RE.match(name):
        raise ValueError(
            f"Invalid table name '{name}'. Only letters, digits, and underscores are allowed."
        )
    return name


def load_csv(path: str) -> pd.DataFrame:
    """Lee el CSV generado por los scrapers con separador ';' y BOM UTF-8."""
    if not os.path.exists(path):
        logger.error(f"Fichero no encontrado: {path}")
        sys.exit(1)
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig")
    logger.info(f"CSV cargado: {len(df)} filas, {len(df.columns)} columnas.")
    return df


def upload(df: pd.DataFrame, db_path: str, table: str, if_exists: str) -> None:
    """Escribe el DataFrame en la tabla SQLite indicada."""
    table = _validate_table_name(table)
    engine = create_engine(f"sqlite:///{db_path}")
    df.to_sql(table, con=engine, if_exists=if_exists, index=False)
    with engine.connect() as conn:
        # Table name is validated above; quoting it with double-quotes is safe.
        count = conn.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar()
    logger.info(f"Tabla '{table}' en '{db_path}': {count} filas en total.")


def main():
    args = parse_args()
    df = load_csv(args.input)
    upload(df, args.db, args.table, args.if_exists)
    logger.info("Carga completada.")


if __name__ == "__main__":
    main()
