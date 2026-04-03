import argparse
import logging
import os
import pandas as pd
import sqlite3

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def upload_to_db(df: pd.DataFrame, db_path: str, table_name: str, if_exists: str = "append") -> int:
    """Upload a DataFrame to a SQLite database table. Returns the number of rows inserted."""
    db_dir = os.path.dirname(os.path.abspath(db_path))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        df.to_sql(table_name, conn, if_exists=if_exists, index=False)
    rows = len(df)
    logger.info(f"Inserted {rows} rows into '{table_name}' in {db_path}")
    return rows


def main():
    parser = argparse.ArgumentParser(description="Upload BOE auction data to a SQLite database.")
    parser.add_argument("--input", required=True, help="Path to the input CSV or Excel file")
    parser.add_argument("--db", default="subastas.db", help="SQLite database file path (default: subastas.db)")
    parser.add_argument("--table", default="subastas", help="Table name (default: subastas)")
    parser.add_argument("--if-exists", choices=["fail", "replace", "append"], default="append",
                        help="Action if the table already exists (default: append)")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        logger.error(f"Input file not found: {args.input}")
        raise SystemExit(1)

    ext = os.path.splitext(args.input)[1].lower()
    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(args.input)
    else:
        df = pd.read_csv(args.input, sep=";", encoding="utf-8-sig")

    upload_to_db(df, args.db, args.table, if_exists=args.if_exists)


if __name__ == "__main__":
    main()
