"""
Tests unitarios para BOE-Scraper.
Cubren la lógica de utilidades sin necesidad de un navegador real.
"""

import os
import csv
import tempfile
import pytest
import pandas as pd
from datetime import date, timedelta


# ---------------------------------------------------------------------------
# Helpers importados directamente de los módulos (sin lanzar Selenium)
# ---------------------------------------------------------------------------

# boescraper_v2 — guardar_csv, extraer_puja_final (lógica sin driver)
import importlib.util
import sys

def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v2 = _load_module("boescraper_v2", os.path.join(BASE, "boescraper_v2.py"))
multi = _load_module("multi_scraper", os.path.join(BASE, "multi_scraper.py"))


# ---------------------------------------------------------------------------
# Tests de guardar_csv (boescraper_v2)
# ---------------------------------------------------------------------------

class TestGuardarCsv:
    def test_creates_csv(self, tmp_path):
        datos = [{"Número de subasta": "SUB-001", "Lote": "1", "Descripción": "Piso",
                  "IDUFIR": "AAA", "Referencia Catastral": "RC1", "Puja Final": "50000"}]
        ruta = str(tmp_path / "salida.csv")
        v2.guardar_csv(datos, ruta)
        assert os.path.exists(ruta)
        df = pd.read_csv(ruta, sep=";", encoding="utf-8-sig")
        assert len(df) == 1
        assert df.iloc[0]["Número de subasta"] == "SUB-001"

    def test_appends_on_existing_csv(self, tmp_path):
        ruta = str(tmp_path / "salida.csv")
        fila = {"Número de subasta": "SUB-001", "Lote": "1", "Descripción": "A",
                "IDUFIR": "X", "Referencia Catastral": "Y", "Puja Final": "0"}
        v2.guardar_csv([fila], ruta)
        v2.guardar_csv([{**fila, "Número de subasta": "SUB-002"}], ruta)
        df = pd.read_csv(ruta, sep=";", encoding="utf-8-sig")
        assert len(df) == 2

    def test_empty_data_does_not_create_csv(self, tmp_path):
        ruta = str(tmp_path / "vacio.csv")
        v2.guardar_csv([], ruta)
        assert not os.path.exists(ruta)

    def test_missing_required_fields_filled_with_na(self, tmp_path):
        ruta = str(tmp_path / "na.csv")
        v2.guardar_csv([{"Lote": "1"}], ruta)
        # Read raw to check the stored value (pandas re-reads "N/A" as NaN)
        with open(ruta, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter=";")
            row = next(reader)
        assert row["Número de subasta"] == "N/A"


# ---------------------------------------------------------------------------
# Tests de guardar_csv (multi_scraper)
# ---------------------------------------------------------------------------

class TestGuardarCsvMulti:
    def test_creates_csv_with_all_columns(self, tmp_path):
        ruta = str(tmp_path / "multi.csv")
        datos = [{"Identificador": "ID1", "Tipo de subasta": "Notarial",
                  "Fecha de inicio": "01-01-2022", "Fecha de conclusión": "31-01-2022",
                  "Lote": "N/A", "Puja Final": "10000"}]
        multi.guardar_csv(datos, ruta)
        df = pd.read_csv(ruta, sep=";", encoding="utf-8-sig")
        assert "Identificador" in df.columns
        assert df.iloc[0]["Identificador"] == "ID1"

    def test_empty_data_does_not_create_csv(self, tmp_path):
        ruta = str(tmp_path / "vacio_multi.csv")
        multi.guardar_csv([], ruta)
        assert not os.path.exists(ruta)


# ---------------------------------------------------------------------------
# Tests de dividir_enlaces (multi_scraper)
# ---------------------------------------------------------------------------

class TestDividirEnlaces:
    def test_splits_evenly(self):
        enlaces = [f"http://example.com/{i}" for i in range(10)]
        grupos = multi.dividir_enlaces(enlaces, 2)
        assert len(grupos) == 2
        assert all(len(g) == 5 for g in grupos)

    def test_handles_fewer_links_than_processes(self):
        enlaces = ["http://a.com", "http://b.com"]
        grupos = multi.dividir_enlaces(enlaces, 5)
        total = sum(len(g) for g in grupos)
        assert total == 2

    def test_zero_processes_returns_one_group(self):
        enlaces = ["http://a.com"]
        grupos = multi.dividir_enlaces(enlaces, 0)
        assert len(grupos) == 1

    def test_empty_list(self):
        grupos = multi.dividir_enlaces([], 3)
        assert grupos == []


# ---------------------------------------------------------------------------
# Tests de parse_args — boescraper_v2
# ---------------------------------------------------------------------------

class TestParseArgsV2:
    def test_defaults(self, monkeypatch):
        monkeypatch.setattr("sys.argv", ["boescraper_v2.py"])
        args = v2.parse_args()
        assert args.start_date == "2023-01-01"
        assert args.end_date == "2023-03-31"
        assert args.output == "subastas_2023.csv"
        assert not args.no_headless

    def test_custom_dates(self, monkeypatch):
        monkeypatch.setattr("sys.argv", [
            "boescraper_v2.py",
            "--start-date", "2024-06-01",
            "--end-date", "2024-06-30",
            "--output", "test_out.csv",
            "--no-headless",
        ])
        args = v2.parse_args()
        assert args.start_date == "2024-06-01"
        assert args.end_date == "2024-06-30"
        assert args.output == "test_out.csv"
        assert args.no_headless


# ---------------------------------------------------------------------------
# Tests de parse_args — multi_scraper
# ---------------------------------------------------------------------------

class TestParseArgsMulti:
    def test_defaults(self, monkeypatch):
        monkeypatch.setattr("sys.argv", ["multi_scraper.py"])
        args = multi.parse_args()
        assert args.start_date == "2022-01-01"
        assert args.end_date == "2022-03-31"
        assert args.output == "subastas_2022.csv"

    def test_custom(self, monkeypatch):
        monkeypatch.setattr("sys.argv", [
            "multi_scraper.py",
            "--start-date", "2021-01-01",
            "--end-date", "2021-12-31",
            "--output", "custom.csv",
        ])
        args = multi.parse_args()
        assert args.start_date == "2021-01-01"
        assert args.output == "custom.csv"


# ---------------------------------------------------------------------------
# Tests de lógica de rangos de fechas
# ---------------------------------------------------------------------------

class TestDateRangeLogic:
    def test_weekly_range_does_not_exceed_end(self):
        inicio = date(2023, 3, 28)
        fin_max = date(2023, 3, 31)
        paso = timedelta(days=7)
        fin_rango = min(inicio + paso - timedelta(days=1), fin_max)
        assert fin_rango == fin_max

    def test_weekly_range_normal(self):
        inicio = date(2023, 1, 1)
        fin_max = date(2023, 3, 31)
        paso = timedelta(days=7)
        fin_rango = min(inicio + paso - timedelta(days=1), fin_max)
        assert fin_rango == date(2023, 1, 7)
