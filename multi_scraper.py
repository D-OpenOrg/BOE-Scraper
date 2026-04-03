import argparse
import os
import csv
import time
import logging
import argparse
import pandas as pd
from math import ceil
from datetime import date, datetime, timedelta

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from multiprocessing import Pool, Manager, current_process, cpu_count

# ---------------------------
# CONFIGURACIÓN DE LOGGING
# ---------------------------
logger = logging.getLogger(__name__)

def setup_logging(log_file):
    """Configura y retorna un logger global."""
    global logger
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(processName)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, mode='a', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    logger = logging.getLogger(__name__)
    return logger

# ---------------------------
# INICIALIZADOR PARA PROCESOS HIJOS
# ---------------------------
def init_child_logger(log_file):
    """Inicializa el logger en los procesos hijos."""
    setup_logging(log_file)

# ---------------------------
# CONFIGURACIÓN DE SELENIUM
# ---------------------------
URL_BUSQUEDA_AVANZADA = "https://subastas.boe.es/subastas_ava.php"

_headless_mode = True  # module-level flag, set by main()
_output_csv = "subastas_2022.csv"  # module-level output filename, set by main()

def init_driver(headless=None):
    """Inicializa el navegador con las opciones adecuadas (headless)."""
    if headless is None:
        headless = _headless_mode
    options = webdriver.ChromeOptions()
    options.add_argument('--start-maximized')
    if headless:
        options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
    driver = webdriver.Chrome(options=options)
    return driver

# ---------------------------
# FUNCIONES DE SCRAPING
# ---------------------------
def obtener_enlaces_semana(fecha_inicio, fecha_fin):
    """
    Abre el navegador, establece el rango de fechas y devuelve
    todos los enlaces de subastas encontrados en ese rango.
    """
    driver = init_driver()
    enlaces_semana = []

    try:
        driver.get(URL_BUSQUEDA_AVANZADA)
        time.sleep(0.1)
        
        # Establecer fechas
        try:
            campo_desde = driver.find_element(By.ID, "desdeFP")
            campo_desde.clear()
            campo_desde.send_keys(fecha_inicio.strftime("%d/%m/%Y"))
            
            campo_hasta = driver.find_element(By.ID, "hastaFP")
            campo_hasta.clear()
            campo_hasta.send_keys(fecha_fin.strftime("%d/%m/%Y"))
        except Exception as e:
            logger.warning(f"No se pudo establecer el rango de fechas: {e}")
            return []

        # Seleccionar "500 resultados/página"
        try:
            select_mostrar = Select(driver.find_element(By.ID, "mostrar"))
            select_mostrar.select_by_value("500")
        except Exception as e:
            logger.warning(f"No se pudo seleccionar '500 resultados/página': {e}")

        # Pulsar "Buscar"
        try:
            btn_buscar = driver.find_element(By.CSS_SELECTOR, "input[type='submit'][name='accion'][value='Buscar']")
            btn_buscar.click()
            time.sleep(0.1)
        except Exception as e:
            logger.error(f"No se pudo hacer clic en 'Buscar': {e}")
            return []

        # Extraer todos los enlaces de la página de resultados
        enlaces_semana = obtener_enlaces_subastas(driver)

    except Exception as e:
        logger.error(f"Error obteniendo enlaces de la semana: {e}")
    finally:
        driver.quit()

    return enlaces_semana

def obtener_enlaces_subastas(driver):
    """Devuelve todos los enlaces de subastas de la página actual."""
    return [
        e.get_attribute("href")
        for e in driver.find_elements(By.CSS_SELECTOR, "li.resultado-busqueda a.resultado-busqueda-link-defecto")
        if e.get_attribute("href")
    ]

def actualizar_campo(datos, clave, valor):
    """Actualiza el campo correcto en el diccionario de datos según la clave."""
    mapeo = {
        "Identificador": "Identificador",
        "Tipo de subasta": "Tipo de subasta",
        "Cuenta expediente": "Cuenta expediente",
        "Fecha de inicio": "Fecha de inicio",
        "Fecha de conclusión": "Fecha de conclusión",
        "Cantidad reclamada": "Cantidad reclamada",
        "Lotes": "Lotes",
        "Anuncio BOE": "Anuncio BOE",
        "Valor subasta": "Valor Subasta",
        "Tasación": "Valor Tasación",
        "Puja mínima": "Puja Mínima",
        "Tramos entre pujas": "Tramos entre pujas",
        "Importe del depósito": "Depósito",
        "Descripción": "Descripción",
        "Dirección": "Dirección",
        "Código Postal": "Código Postal",
        "Localidad": "Localidad",
        "Provincia": "Provincia",
        "Situación posesoria": "Situación Posesoria",
        "Visitable": "Visitable",
        "Inscripción registral": "Inscripción registral",
        "Puja Final": "Puja Final",
        "Número de subasta": "Número de subasta",
        "Lote": "Lote",
        "IDUFIR": "IDUFIR",
        "Referencia Catastral": "Referencia Catastral",
        "Referencia catastral": "Referencia Catastral",
        "Información adicional": "Información adicional",
        "Vivienda habitual": "Vivienda Habitual",
        "Cargas": "Cargas",
        "Forma adjudicación": "Forma adjudicación"
    }
    
    campo_normalizado = mapeo.get(clave)
    if campo_normalizado and campo_normalizado in datos:
        datos[campo_normalizado] = valor

def extraer_datos_subasta(driver):
    """Extrae la información de una subasta (o sus lotes)."""
    datos_base = {
        "Identificador": "",
        "Tipo de subasta": "",
        "Cuenta expediente": "",
        "Fecha de inicio": "",
        "Fecha de conclusión": "",
        "Cantidad reclamada": "",
        "Lotes": "",
        "Anuncio BOE": "",
        "Valor Subasta": "",
        "Valor Tasación": "",
        "Valor Subasta Lote": "",
        "Valor Tasación Lote": "",
        "Puja Mínima": "",
        "Tramos entre pujas": "",
        "Depósito": "",
        "Descripción": "",
        "Dirección": "",
        "Código Postal": "",
        "Localidad": "",
        "Provincia": "",
        "Situación Posesoria": "",
        "Visitable": "",
        "Inscripción registral": "",
        "Puja Final": "",
        "Número de subasta": "",
        "Lote": "N/A",
        "IDUFIR": "",
        "Referencia Catastral": "",
        "Información adicional": "",
        "Vivienda Habitual": "",
        "Cargas": "",
        "Forma adjudicación": ""
    }

    try:
        # Extract data from main information block
        tabla_info = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos1 table")
        for fila in tabla_info.find_elements(By.TAG_NAME, "tr"):
            try:
                th = fila.find_element(By.TAG_NAME, "th").text.strip()
                td = fila.find_element(By.TAG_NAME, "td").text.strip()
                actualizar_campo(datos_base, th, td)
            except Exception:
                continue

        # Try to get additional information
        try:
            info_adicional = driver.find_element(By.CSS_SELECTOR, ".informacion-adicional").text.strip()
            datos_base["Información adicional"] = info_adicional
        except:
            pass

        # Try to get auction dates
        try:
            fechas = driver.find_elements(By.CSS_SELECTOR, ".fecha-subasta")
            if len(fechas) >= 2:
                datos_base["Fecha de inicio"] = fechas[0].text.strip()
                datos_base["Fecha de conclusión"] = fechas[1].text.strip()
        except:
            pass

        # Check for lots or properties
        try:
            driver.find_element(By.LINK_TEXT, "Lotes").click()
            time.sleep(0.3)
            return extraer_lotes(driver, datos_base)
        except NoSuchElementException:
            try:
                driver.find_element(By.LINK_TEXT, "Bienes").click()
                time.sleep(0.1)
                extraer_datos_bien(driver, datos_base)
            except:
                pass

            extraer_puja_final(driver, datos_base)
            return [datos_base]

    except Exception as e:
        logger.error(f"Error extracción subasta: {e}")
        return None
    
def extraer_datos_bien(driver, datos):

    
    """Extrae la información específica del bien subastado."""
    try:
        tabla_bien = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos3 table")
        for fila in tabla_bien.find_elements(By.TAG_NAME, "tr"):
            try:
                th = fila.find_element(By.TAG_NAME, "th").text.strip()
                td = fila.find_element(By.TAG_NAME, "td").text.strip()
                actualizar_campo(datos, th, td)
            except:
                continue
                
        # Obtener información registral
        try:
            inscripcion = driver.find_element(By.CSS_SELECTOR, ".inscripcion-registral").text.strip()
            datos["Inscripción registral"] = inscripcion
        except:
            pass
    except Exception as e:
        logger.warning(f"Error en datos del bien: {e}")

def extraer_lotes(driver, datos_base):
    """Extrae la información de cada lote dentro de la subasta."""
    lotes = []
    enlaces = [
        e.get_attribute("href")
        for e in driver.find_elements(By.CSS_SELECTOR, "ul.navlistver li a")
        if e.get_attribute("href")
    ]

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
    """Extrae la información de un lote específico dentro de una subasta."""
    datos_lote = datos_base.copy()
    datos_lote["Lote"] = str(num_lote)

    # Extraer datos relacionados con la subasta del lote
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
                
                # Mapeo específico para los valores de lote
                if clave == "Valor Subasta":
                    datos_lote["Valor Subasta Lote"] = valor
                elif clave == "Valor de tasación":
                    datos_lote["Valor Tasación Lote"] = valor
                else:
                    actualizar_campo(datos_lote, clave, valor)
            except Exception as e:
                logger.warning(f"Error extrayendo fila en tabla subasta del lote {num_lote}: {e}")
                continue
    except Exception as e:
        logger.warning(f"No se encontraron datos de subasta para el lote {num_lote}: {e}")

    # Extraer datos del bien subastado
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
                actualizar_campo(datos_lote, clave, valor)
            except Exception as e:
                logger.warning(f"Error extrayendo fila en tabla bien del lote {num_lote}: {e}")
                continue
    except Exception as e:
        logger.warning(f"No se encontraron datos del bien para el lote {num_lote}: {e}")

    # Extraer puja final para el lote
    extraer_puja_final_lote(driver, datos_lote, num_lote)
    return datos_lote


def extraer_puja_final(driver, datos):
    """Extrae la puja final de una subasta simple (sin lotes)."""
    try:
        WebDriverWait(driver, 1).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Pujas"))
        ).click()
        try:
            contenedor = WebDriverWait(driver, 1).until(
                EC.presence_of_element_located((By.XPATH, "//div[contains(@id, 'BloqueDatos8')]"))
            )
            importe = contenedor.find_element(By.CSS_SELECTOR, "strong.destaca").text.split("=")[0].strip()
            datos["Puja Final"] = importe
        except:
            try:
                importe = driver.find_element(
                    By.XPATH, "//h4[contains(., 'Puja máxima')]/following::strong"
                ).text.strip()
                datos["Puja Final"] = importe
            except:
                datos["Puja Final"] = "No disponible"
    except Exception as e:
        logger.error(f"Error pestaña Pujas: {e}")
        datos["Puja Final"] = "Error"

def extraer_puja_final_lote(driver, datos, num_lote):
    """Extrae la puja final de un lote específico dentro de una subasta."""
    try:
        WebDriverWait(driver, 1).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Pujas"))
        ).click()
        tabla_pujas = WebDriverWait(driver, 1).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#idBloqueDatos8 table"))
        )
        for fila in tabla_pujas.find_elements(By.TAG_NAME, "tr"):
            celdas = fila.find_elements(By.TAG_NAME, "td")
            if len(celdas) >= 2 and celdas[0].text.strip() == str(num_lote):
                datos["Puja Final"] = celdas[1].text.strip()
                break
    except Exception as e:
        logger.warning(f"No se pudo extraer puja para el lote {num_lote}: {e}")
        datos["Puja Final"] = "No disponible"

# ---------------------------
# FUNCIONES DE CSV
# ---------------------------
def guardar_csv(data, nombre_csv):
    """Guarda una lista de diccionarios en CSV, asegurando todas las columnas requeridas."""
    if not data:
        logger.warning("Sin datos para CSV")
        return

    # Definir el orden de las columnas
    columnas = [
        "Identificador", "Tipo de subasta", "Cuenta expediente",
        "Fecha de inicio", "Fecha de conclusión", "Cantidad reclamada",
        "Lotes", "Anuncio BOE", "Valor Subasta", "Valor Tasación",
        "Valor Subasta Lote", "Valor Tasación Lote",
        "Puja Mínima", "Tramos entre pujas", "Depósito", "Descripción",
        "Dirección", "Código Postal", "Localidad", "Provincia",
        "Situación Posesoria", "Visitable", "Inscripción registral",
        "Puja Final", "Número de subasta", "Lote", "IDUFIR",
        "Referencia Catastral", "Información adicional", "Vivienda Habitual",
        "Cargas", "Forma adjudicación"
    ]
    
    # Normalizar datos faltantes
    for item in data:
        for columna in columnas:
            if columna not in item:
                item[columna] = "N/A"

    df = pd.DataFrame(data)
    df = df[columnas]  # Reordenar columnas

    ruta = os.path.join(os.path.dirname(__file__), nombre_csv)
    
    if os.path.exists(ruta):
        df.to_csv(ruta, mode='a', index=False, sep=';', encoding='utf-8-sig', header=False)
    else:
        df.to_csv(ruta, index=False, sep=';', encoding='utf-8-sig')

    logger.info(f"CSV guardado: {ruta}")

# ---------------------------
# PROCESAMIENTO PARALELO
# ---------------------------
def dividir_enlaces(enlaces, num_procesos):
    """Divide la lista de enlaces en grupos equilibrados."""
    if not enlaces:
        return []
    if num_procesos <= 0:
        num_procesos = 1
    tam_grupo = ceil(len(enlaces) / num_procesos)
    return [enlaces[i:i + tam_grupo] for i in range(0, len(enlaces), tam_grupo)]

def process_auction_batch(args):
    """
    Procesa un lote de subastas.
    Muestra en consola el progreso por cada subasta en este proceso.
    """
    enlaces, csv_lock, output_file = args
    driver = init_driver()
    resultados = []
    total_enlaces = len(enlaces)

    try:
        for i, url in enumerate(enlaces, start=1):
            logger.info(f"{current_process().name}: "
                        f"Procesando subasta {i}/{total_enlaces}")

            try:
                driver.get(url)
                time.sleep(0.1)
                data_sub = extraer_datos_subasta(driver)
                if data_sub:
                    if isinstance(data_sub, list):
                        resultados.extend(data_sub)
                    else:
                        resultados.append(data_sub)
            except Exception as e:
                logger.error(f"Error procesando subasta {i}/{total_enlaces}: {e}")
                continue

        if resultados:
            with csv_lock:
                guardar_csv(resultados, _output_csv)
                
        return resultados

    except Exception as e:
        logger.error(f"Error en proceso de lote: {e}")
        return []
    finally:
        driver.quit()

# ---------------------------
# FUNCIÓN PRINCIPAL
# ---------------------------
def parse_args():
    parser = argparse.ArgumentParser(description="Extractor paralelo de alto rendimiento de subastas del BOE.")
    parser.add_argument("--start-date", default="2022-01-01",
                        help="Fecha de inicio del rango (YYYY-MM-DD). Por defecto: 2022-01-01")
    parser.add_argument("--end-date", default="2022-03-31",
                        help="Fecha de fin del rango (YYYY-MM-DD). Por defecto: 2022-03-31")
    parser.add_argument("--output", default="subastas_2022.csv",
                        help="Nombre del fichero CSV de salida. Por defecto: subastas_2022.csv")
    parser.add_argument("--no-headless", action="store_true",
                        help="Deshabilitar modo headless (muestra la ventana del navegador).")
    return parser.parse_args()

def main():
    parser = argparse.ArgumentParser(description="Extrae subastas del BOE en paralelo.")
    parser.add_argument("--fecha-inicio", default="2022-01-01", help="Fecha de inicio (YYYY-MM-DD)")
    parser.add_argument("--fecha-fin", default="2022-03-31", help="Fecha de fin (YYYY-MM-DD)")
    parser.add_argument("--output", default="subastas_2022.csv", help="Fichero CSV de salida")
    parser.add_argument("--headless", action="store_true",
                        help="Ejecutar Chrome en modo headless (por defecto: activado)")
    parser.add_argument("--no-headless", dest="headless", action="store_false",
                        help="Desactivar modo headless")
    args = parser.parse_args()

    global _headless_mode, _output_csv
    _headless_mode = args.headless
    _output_csv = args.output

    # Configuración inicial
    directorio_actual = os.path.dirname(os.path.abspath(__file__))
    log_file = os.path.join(directorio_actual, "script_logs.log")
    setup_logging(log_file)

    fecha_inicio = date.fromisoformat(args.fecha_inicio)
    fecha_fin = date.fromisoformat(args.fecha_fin)
    
    actual = fecha_inicio
    while actual <= fecha_fin:
        fin_semana = min(actual + timedelta(days=7) - timedelta(days=1), fecha_fin)
        logger.info(f"Procesando semana: {actual} - {fin_semana}")
        
        # Obtener todos los enlaces de la semana
        enlaces = obtener_enlaces_semana(actual, fin_semana)
        
        if enlaces:
            num_procesos = max(min(cpu_count()-1, len(enlaces)), 1)
            grupos_enlaces = dividir_enlaces(enlaces, num_procesos)
            
            with Manager() as manager:
                csv_lock = manager.Lock()
                batch_args = [(grupo, csv_lock, output_file) for grupo in grupos_enlaces]
                
                logger.info(f"Iniciando procesamiento paralelo con {num_procesos} procesos "
                            f"para {len(enlaces)} subastas")
                
                with Pool(
                    processes=num_procesos,
                    initializer=init_child_logger,
                    initargs=(log_file,)
                ) as pool:
                    pool.map(process_auction_batch, batch_args)
            
            logger.info(f"Completado procesamiento de semana {actual} - {fin_semana}")
        else:
            logger.info(f"No se encontraron enlaces para la semana {actual} - {fin_semana}")
        
        actual = fin_semana + timedelta(days=1)
    
    logger.info("Scraping completado")

if __name__ == "__main__":
    main()