import argparse
import time
import logging
import pandas as pd
import os
import csv
from datetime import date, datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Determinar la ruta del archivo actual
directorio_actual = os.path.dirname(os.path.abspath(__file__))
log_file = os.path.join(directorio_actual, "script_logs.log")

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, mode='a', encoding='utf-8'),  # Logs en archivo
        logging.StreamHandler()  # Logs también en consola
    ]
)
logger = logging.getLogger(__name__)

# URL de la búsqueda avanzada de subastas
URL_BUSQUEDA_AVANZADA = "https://subastas.boe.es/subastas_ava.php"

def parse_args():
    parser = argparse.ArgumentParser(description="Extractor mejorado de subastas del BOE.")
    parser.add_argument("--start-date", default="2023-01-01",
                        help="Fecha de inicio del rango (YYYY-MM-DD). Por defecto: 2023-01-01")
    parser.add_argument("--end-date", default="2023-03-31",
                        help="Fecha de fin del rango (YYYY-MM-DD). Por defecto: 2023-03-31")
    parser.add_argument("--output", default="subastas_2023.csv",
                        help="Nombre del fichero CSV de salida. Por defecto: subastas_2023.csv")
    parser.add_argument("--no-headless", action="store_true",
                        help="Deshabilitar modo headless (muestra la ventana del navegador).")
    return parser.parse_args()

def init_driver(headless=True):
    """Inicializa el navegador con las opciones adecuadas."""
    options = webdriver.ChromeOptions()
    options.add_argument('--start-maximized')
    if headless:
        options.add_argument('--headless')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
    driver = webdriver.Chrome(options=options)
    return driver

def main():
    args = parse_args()
    fecha_inicio = datetime.strptime(args.start_date, "%Y-%m-%d").date()
    fecha_fin_max = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    output_file = args.output
    headless = not args.no_headless

    print("Iniciando script...")
    driver = init_driver(headless=headless)
    print("Driver iniciado.")
    try:
        resultados = []

        paso = timedelta(days=7)

        actual = fecha_inicio
        while actual <= fecha_fin_max:
            fin_rango = min(actual + paso - timedelta(days=1), fecha_fin_max)
            logger.info(f"Buscando subastas con fecha fin de subasta entre {actual} y {fin_rango}...")

            # 1) Ir a la página de búsqueda avanzada
            driver.get(URL_BUSQUEDA_AVANZADA)
            time.sleep(0.1)

            # 2) Rellenar las fechas en #desdeFP y #hastaFP
            try:
                campo_desde = driver.find_element(By.ID, "desdeFP")
                campo_desde.clear()
                campo_desde.send_keys(actual.strftime("%d/%m/%Y"))

                campo_hasta = driver.find_element(By.ID, "hastaFP")
                campo_hasta.clear()
                campo_hasta.send_keys(fin_rango.strftime("%d/%m/%Y"))
            except Exception as e:
                logger.warning(f"No se pudo establecer el rango de fechas: {e}")
                actual = fin_rango + timedelta(days=1)
                continue

            # 3) Seleccionar "500 resultados/página"
            try:
                select_mostrar = Select(driver.find_element(By.ID, "mostrar"))  # name="page_hits"
                select_mostrar.select_by_value("500")
            except Exception as e:
                logger.warning(f"No se pudo seleccionar '500 resultados/página': {e}")

            # 4) Pulsar "Buscar"
            try:
                btn_buscar = driver.find_element(By.CSS_SELECTOR, "input[type='submit'][name='accion'][value='Buscar']")
                btn_buscar.click()
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"No se pudo hacer clic en 'Buscar': {e}")
                actual = fin_rango + timedelta(days=1)
                continue

            # 5) Extraer todas las subastas de esta página (y paginación si hubiera),
            #    sin límite. Simplemente anexa todo a 'resultados'.
            datos_semana = extraer_subastas_de_resultados(driver)
            resultados.extend(datos_semana)

            # Siguiente bloque de fechas
            actual = fin_rango + timedelta(days=1)

        # 6) Al final, guardamos en CSV
        guardar_csv(resultados, output_file)

    except Exception as e:
        logger.error(f"Error global: {e}")
    finally:
        driver.quit()

def extraer_subastas_de_resultados(driver):
    """
    Recorre la página de 'Resultados' y su paginación,
    extrayendo TODAS las subastas sin límite.
    """
    resultados = []
    while True:
        # Obtener enlaces de las subastas en la página actual
        enlaces = obtener_enlaces_subastas(driver)
        logger.info(f"Encontradas {len(enlaces)} subastas en esta página.")

        for i, link in enumerate(enlaces, start=1):
            logger.info(f"Procesando subasta {i} / {len(enlaces)} en la página actual")
            try:
                driver.get(link)
                time.sleep(0.1)
                data_sub = extraer_datos_subasta(driver)
                if data_sub:
                    # Si es una subasta con varios lotes => data_sub es una lista
                    # Si es una subasta normal => data_sub es un dict
                    if isinstance(data_sub, list):
                        resultados.extend(data_sub)
                    else:
                        resultados.append(data_sub)

                # Volver atrás para seguir con la lista
                driver.back()
                time.sleep(0.1)
            except Exception as ex:
                logger.error(f"Error procesando subasta {i}: {ex}")
                try:
                    driver.back()
                except:
                    pass
                time.sleep(0.1)

        # Pasar a la siguiente página (si existe)
        if not ir_a_siguiente_pagina(driver):
            break

    return resultados

def obtener_enlaces_subastas(driver):
    return [e.get_attribute("href") for e in driver.find_elements(
        By.CSS_SELECTOR, "li.resultado-busqueda a.resultado-busqueda-link-defecto") if e.get_attribute("href")]

def ir_a_siguiente_pagina(driver):
    try:
        driver.find_element(By.XPATH, "//li[@class='paginaSig']/a").click()
        time.sleep(0.1)
        return True
    except NoSuchElementException:
        logger.info("Fin de páginas")
        return False
    except Exception as e:
        logger.warning(f"Error paginación: {e}")
        return False

def extraer_datos_subasta(driver):
    try:
        datos_base = {}
        tabla_info = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos1 table")
        for fila in tabla_info.find_elements(By.TAG_NAME, "tr"):
            try:
                th = fila.find_element(By.TAG_NAME, "th").text.strip()
                td = fila.find_element(By.TAG_NAME, "td").text.strip()
                datos_base[th] = td
            except: continue

        try:
            driver.find_element(By.LINK_TEXT, "Lotes").click()
            time.sleep(0.3)
            return extraer_lotes(driver, datos_base)
        except NoSuchElementException:
            try:
                driver.find_element(By.LINK_TEXT, "Bienes").click()
                time.sleep(0.1)
                tabla_bienes = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos3 table")
                for fila in tabla_bienes.find_elements(By.TAG_NAME, "tr"):
                    try:
                        th = fila.find_element(By.TAG_NAME, "th").text.strip()
                        td = fila.find_element(By.TAG_NAME, "td").text.strip()
                        datos_base[th] = td
                    except: continue
            except: pass

            extraer_puja_final(driver, datos_base)
            return datos_base

    except Exception as e:
        logger.error(f"Error extracción subasta: {e}")
        return None

def extraer_lotes(driver, datos_base):
    lotes = []
    enlaces = [e.get_attribute("href") for e in driver.find_elements(
        By.CSS_SELECTOR, "ul.navlistver li a") if e.get_attribute("href")]

    for idx, url in enumerate(enlaces, 1):
        try:
            driver.get(url)
            time.sleep(0.1)
            lote_data = extraer_datos_lote(driver, datos_base.copy(), idx)
            lotes.append(lote_data)
        except Exception as e:
            logger.error(f"Error lote {idx}: {e}")

    return lotes

def extraer_datos_lote(driver, datos_base, num_lote):
    # Asignamos el número de lote
    datos_base["Lote"] = num_lote

    # Definimos un diccionario para mapear las claves obtenidas a las que queremos usar
    mapeo_campos = {
        "IDUFIR": "IDUFIR",
        "Referencia catastral": "Referencia Catastral",
        "Dirección": "Dirección",
        "Código Postal": "Código Postal",
        "Localidad": "Localidad",
        "Provincia": "Provincia",
        "Vivienda habitual": "Vivienda Habitual",
        "Situación posesoria": "Situación Posesoria",
        "Visitable": "Visitable",
        "Cargas": "Cargas",
        "Valor Subasta": "Valor Subasta",
        "Valor de subasta": "Valor Subasta",
        "Valor Tasación": "Valor Tasación",
        "Valor de tasación": "Valor Tasación",
        "Importe del Depósito": "Depósito",
        "Puja Mínima": "Puja Mínima",
        "Descripción": "Descripción"
    }

    # --- Extraer datos de la sección "Datos relacionados con la subasta del lote" ---
    try:
        tabla_subasta = WebDriverWait(driver, 1).until(
            EC.presence_of_element_located(
                (By.XPATH, f"//h3[contains(text(), 'Datos relacionados con la subasta del lote {num_lote}')]/following-sibling::table[1]")
            )
        )
        for fila in tabla_subasta.find_elements(By.TAG_NAME, "tr"):
            try:
                clave = fila.find_element(By.TAG_NAME, "th").text.strip()
                valor = fila.find_element(By.TAG_NAME, "td").text.strip()
                # Se guarda el valor usando el mapeo (o la clave original si no está mapeada)
                datos_base[mapeo_campos.get(clave, clave)] = valor
            except Exception as e:
                logger.warning(f"Error extrayendo fila en tabla subasta: {e}")
    except Exception as e:
        logger.warning(f"No se encontraron datos de subasta para el lote {num_lote}: {e}")

    # --- Extraer datos de la sección "Datos del bien subastado" ---
    try:
        seccion_bien = WebDriverWait(driver, 1).until(
            EC.presence_of_element_located(
                (By.XPATH, "//h3[contains(text(), 'Datos del bien subastado')]/following-sibling::div[1]")
            )
        )
        tabla_bien = seccion_bien.find_element(By.TAG_NAME, "table")
        for fila in tabla_bien.find_elements(By.TAG_NAME, "tr"):
            try:
                clave = fila.find_element(By.TAG_NAME, "th").text.strip()
                valor = fila.find_element(By.TAG_NAME, "td").text.strip()
                datos_base[mapeo_campos.get(clave, clave)] = valor
            except Exception as e:
                logger.warning(f"Error extrayendo fila en tabla bien: {e}")
    except Exception as e:
        logger.warning(f"No se encontraron datos del bien para el lote {num_lote}: {e}")

    # Extraer la puja final (u otros datos adicionales) para el lote
    extraer_puja_final_lote(driver, datos_base, num_lote)
    return datos_base


def extraer_puja_final(driver, datos):
    try:
        WebDriverWait(driver, 1).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Pujas"))).click()
        
        try:
            contenedor = WebDriverWait(driver, 1).until(
                EC.presence_of_element_located((By.XPATH, "//div[contains(@id, 'BloqueDatos8')]")))
            importe = contenedor.find_element(By.CSS_SELECTOR, "strong.destaca").text.split("=")[0].strip()
            datos["Puja Final"] = importe
        except:
            try:
                importe = driver.find_element(
                    By.XPATH, "//h4[contains(., 'Puja máxima')]/following::strong").text.strip()
                datos["Puja Final"] = importe
            except:
                datos["Puja Final"] = "No disponible"

    except Exception as e:
        logger.error(f"Error pestaña Pujas: {e}")
        datos["Puja Final"] = "Error"

def extraer_puja_final_lote(driver, datos, num_lote):
    try:
        WebDriverWait(driver, 1).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Pujas"))).click()
        
        tabla_pujas = WebDriverWait(driver, 1).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#idBloqueDatos8 table"))
        )
        
        for fila in tabla_pujas.find_elements(By.TAG_NAME, "tr"):
            celdas = fila.find_elements(By.TAG_NAME, "td")
            if len(celdas) >= 2 and celdas[0].text.strip() == str(num_lote):
                datos["Puja Final"] = celdas[1].text.strip()
                break

    except Exception as e:
        logger.warning(f"No se pudo extraer puja para el lote {num_lote}: {str(e)}")
        datos["Puja Final"] = "No disponible"

def guardar_csv(data, nombre_csv):
    if not data:
        logger.warning("Sin datos para CSV")
        return

    campos_requeridos = [
        "Número de subasta", "Lote", "Descripción", 
        "IDUFIR", "Referencia Catastral", "Puja Final"
    ]
    
    # Normalizar datos faltantes
    for item in data:
        for campo in campos_requeridos:
            if campo not in item:
                item[campo] = "N/A"

    df = pd.DataFrame(data)
    ruta = os.path.join(os.path.dirname(__file__), nombre_csv)
    
    if os.path.exists(ruta):
        df.to_csv(ruta, mode='a', index=False, sep=';', encoding='utf-8-sig', header=False)
    else:
        df.to_csv(ruta, index=False, sep=';', encoding='utf-8-sig')

    logger.info(f"CSV guardado: {ruta}")

if __name__ == "__main__":
    main()