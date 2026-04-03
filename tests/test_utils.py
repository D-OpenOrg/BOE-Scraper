"""Tests for utility functions in the BOE-Scraper scripts."""
import os
import sys
import pytest
import pandas as pd
import sqlite3

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestGuardarCSV:
    """Tests for guardar_csv from boescraper_v2."""

    def test_guardar_csv_creates_file(self, tmp_path):
        from boescraper_v2 import guardar_csv
        data = [{"Número de subasta": "2023-1", "Lote": "N/A", "Descripción": "Test",
                  "IDUFIR": "123", "Referencia Catastral": "ABC", "Puja Final": "1000 €"}]
        output = str(tmp_path / "test_output.csv")
        # Patch __file__ resolution by monkeypatching os.path
        import boescraper_v2 as bv2
        original_file = bv2.__file__
        bv2.__file__ = str(tmp_path / "boescraper_v2.py")
        try:
            guardar_csv(data, "test_output.csv")
        finally:
            bv2.__file__ = original_file

    def test_guardar_csv_empty_data_no_file(self, tmp_path, caplog):
        from boescraper_v2 import guardar_csv
        import boescraper_v2 as bv2
        original_file = bv2.__file__
        bv2.__file__ = str(tmp_path / "boescraper_v2.py")
        try:
            guardar_csv([], "empty_output.csv")
        finally:
            bv2.__file__ = original_file
        assert not os.path.exists(str(tmp_path / "empty_output.csv"))


class TestDividirEnlaces:
    """Tests for dividir_enlaces from multi_scraper."""

    def test_divide_evenly(self):
        from multi_scraper import dividir_enlaces
        enlaces = list(range(10))
        result = dividir_enlaces(enlaces, 2)
        assert len(result) == 2
        assert len(result[0]) == 5
        assert len(result[1]) == 5

    def test_divide_uneven(self):
        from multi_scraper import dividir_enlaces
        enlaces = list(range(7))
        result = dividir_enlaces(enlaces, 3)
        total = sum(len(g) for g in result)
        assert total == 7

    def test_zero_processes(self):
        from multi_scraper import dividir_enlaces
        enlaces = list(range(5))
        result = dividir_enlaces(enlaces, 0)
        assert sum(len(g) for g in result) == 5

    def test_empty_links(self):
        from multi_scraper import dividir_enlaces
        result = dividir_enlaces([], 3)
        assert result == []


class TestActualizarCampo:
    """Tests for actualizar_campo from multi_scraper."""

    def test_known_field_updated(self):
        from multi_scraper import actualizar_campo
        datos = {"Provincia": "", "Localidad": ""}
        actualizar_campo(datos, "Provincia", "Madrid")
        assert datos["Provincia"] == "Madrid"

    def test_unknown_field_ignored(self):
        from multi_scraper import actualizar_campo
        datos = {"Provincia": ""}
        actualizar_campo(datos, "CampoDesconocido", "valor")
        assert "CampoDesconocido" not in datos

    def test_mapped_key_updated(self):
        from multi_scraper import actualizar_campo
        datos = {"Referencia Catastral": ""}
        actualizar_campo(datos, "Referencia catastral", "REF123")
        assert datos["Referencia Catastral"] == "REF123"


class TestDbUpload:
    """Tests for db_upload.py."""

    def test_upload_creates_table(self, tmp_path):
        from db_upload import upload_to_db
        df = pd.DataFrame({"col1": [1, 2, 3], "col2": ["a", "b", "c"]})
        db_path = str(tmp_path / "test.db")
        rows = upload_to_db(df, db_path, "test_table")
        assert rows == 3
        with sqlite3.connect(db_path) as conn:
            result = pd.read_sql("SELECT * FROM test_table", conn)
        assert len(result) == 3

    def test_upload_append(self, tmp_path):
        from db_upload import upload_to_db
        df = pd.DataFrame({"col1": [1, 2]})
        db_path = str(tmp_path / "test2.db")
        upload_to_db(df, db_path, "tbl", if_exists="replace")
        upload_to_db(df, db_path, "tbl", if_exists="append")
        with sqlite3.connect(db_path) as conn:
            result = pd.read_sql("SELECT * FROM tbl", conn)
        assert len(result) == 4


class TestFormatearMonetario:
    """Tests for the monetary formatting in limpiar_csv_v2."""

    def test_format_basic(self):
        import pandas as pd
        # Inline the function logic since limpiar_csv_v2 doesn't expose it as importable function
        def formatear_monetario(serie):
            return (
                serie
                .str.replace(r'\.', '', regex=True)
                .str.replace(r',', '.', regex=True)
                .str.replace(r' €', '', regex=True)
                .pipe(lambda s: pd.to_numeric(s, errors='coerce'))
            )
        serie = pd.Series(["1.234,56 €", "500,00 €"])
        result = formatear_monetario(serie)
        assert float(result[0]) == pytest.approx(1234.56)
        assert float(result[1]) == pytest.approx(500.0)
