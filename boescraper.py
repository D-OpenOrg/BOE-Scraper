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

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

URL_BUSQUEDA_AVANZADA = "https://subastas.boe.es/subastas_ava.php"

def parse_args():
    parser = argparse.ArgumentParser(description="Extractor básico de subastas del BOE con límite.")
    parser.add_argument("--start-date", default="2024-12-01",
                        help="Fecha de inicio del rango (YYYY-MM-DD). Por defecto: 2024-12-01")
    parser.add_argument("--end-date", default="2024-12-31",
                        help="Fecha de fin del rango (YYYY-MM-DD). Por defecto: 2024-12-31")
    parser.add_argument("--max-auctions", type=int, default=10,
                        help="Número máximo de subastas a extraer. Por defecto: 10")
    parser.add_argument("--output", default="subastas_diciembre_2024.csv",
                        help="Nombre del fichero CSV de salida. Por defecto: subastas_diciembre_2024.csv")
    parser.add_argument("--no-headless", action="store_true",
                        help="Deshabilitar modo headless (muestra la ventana del navegador).")
    return parser.parse_args()

def init_driver(headless=True):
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
    max_subastas = args.max_auctions
    output_file = args.output
    headless = not args.no_headless

    driver = init_driver(headless=headless)
    try:
        resultados = []
        paso = timedelta(days=7)
        actual = fecha_inicio

        while actual <= fecha_fin_max:
            fin_rango = min(actual + paso - timedelta(days=1), fecha_fin_max)
            logger.info(f"Buscando subastas entre {actual} y {fin_rango}...")

            driver.get(URL_BUSQUEDA_AVANZADA)
            time.sleep(2)

            try:
                campo_desde = driver.find_element(By.ID, "desdeFP")
                campo_desde.send_keys(actual.strftime("%d/%m/%Y"))
                campo_hasta = driver.find_element(By.ID, "hastaFP")
                campo_hasta.send_keys(fin_rango.strftime("%d/%m/%Y"))
            except Exception as e:
                logger.warning(f"Error en fechas: {e}")
                actual = fin_rango + timedelta(days=1)
                continue

            try:
                Select(driver.find_element(By.ID, "mostrar")).select_by_value("500")
            except Exception as e:
                logger.warning(f"Error al seleccionar resultados: {e}")

            try:
                driver.find_element(By.CSS_SELECTOR, "input[value='Buscar']").click()
                time.sleep(2)
            except Exception as e:
                logger.error(f"Error al buscar: {e}")
                actual = fin_rango + timedelta(days=1)
                continue

            datos_semana = extraer_subastas_de_resultados(driver, max_subastas - len(resultados))
            resultados.extend(datos_semana)

            if len(resultados) >= max_subastas:
                logger.info(f"Subastas máximas alcanzadas: {len(resultados)}")
                break

            actual = fin_rango + timedelta(days=1)

        guardar_csv(resultados, output_file)

    except Exception as e:
        logger.error(f"Error global: {e}")
    finally:
        driver.quit()

def extraer_subastas_de_resultados(driver, max_pendientes):
    resultados = []
    while True:
        enlaces = obtener_enlaces_subastas(driver)
        logger.info(f"Subastas encontradas: {len(enlaces)}")

        for i, link in enumerate(enlaces, start=1):
            if len(resultados) >= max_pendientes: break

            try:
                driver.get(link)
                time.sleep(1)
                data_sub = extraer_datos_subasta(driver)
                
                if data_sub:
                    if isinstance(data_sub, list):
                        for d in data_sub[:max_pendientes - len(resultados)]:
                            resultados.append(d)
                    else:
                        resultados.append(data_sub)

                logger.info(f"Datos subasta {i}: {data_sub}")
                driver.back()
                time.sleep(1)
                
            except Exception as ex:
                logger.error(f"Error en subasta {i}: {ex}")
                try: driver.back()
                except: pass

        if len(resultados) >= max_pendientes or not ir_a_siguiente_pagina(driver):
            break

    return resultados

def obtener_enlaces_subastas(driver):
    return [e.get_attribute("href") for e in driver.find_elements(
        By.CSS_SELECTOR, "li.resultado-busqueda a.resultado-busqueda-link-defecto") if e.get_attribute("href")]

def ir_a_siguiente_pagina(driver):
    try:
        driver.find_element(By.XPATH, "//li[@class='paginaSig']/a").click()
        time.sleep(0.5)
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
            time.sleep(1)
            return extraer_lotes(driver, datos_base)
        except NoSuchElementException:
            try:
                driver.find_element(By.LINK_TEXT, "Bienes").click()
                time.sleep(0.5)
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
            time.sleep(0.5)
            lote_data = extraer_datos_lote(driver, datos_base.copy(), idx)
            lotes.append(lote_data)
        except Exception as e:
            logger.error(f"Error lote {idx}: {e}")

    return lotes

def extraer_datos_lote(driver, datos_base, num_lote):
    datos_base["Lote"] = num_lote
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
        "Valor Tasación": "Valor Tasación",
        "Importe del Depósito": "Depósito",
        "Puja Mínima": "Puja Mínima"
    }

    # Extraer datos de la subasta del lote
    try:
        # Ajustamos el XPath para localizar correctamente la tabla deseada
        seccion_bien = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, f"//h3[contains(text(), 'Datos relacionados con la subasta del lote {num_lote}')]/following-sibling::table[1]"))
        )

        # Extraer datos de la tabla principal
        tabla_principal = seccion_bien.find_element(By.TAG_NAME, "table")
        for fila in tabla_principal.find_elements(By.TAG_NAME, "tr"):
            try:
                clave = fila.find_element(By.TAG_NAME, "th").text.strip()
                valor = fila.find_element(By.TAG_NAME, "td").text.strip()
                datos_base[mapeo_campos.get(clave, clave)] = valor
            except:
                continue
    except Exception as e:
        logger.warning(f"No se encontraron datos de subasta para el lote {num_lote}: {str(e)}")

    # Extraer Valor Subasta si está disponible
    try:
        valor_subasta = driver.find_element(By.XPATH, f"//h3[contains(text(), 'Lote {num_lote}')]/following-sibling::table//td[contains(text(), 'Valor Subasta')]/following-sibling::td").text.strip()
        datos_base["Valor Subasta"] = valor_subasta
    except:
        pass

    # Extraer Valor Tasación si está disponible
    try:
        valor_tasacion = driver.find_element(By.XPATH, f"//h3[contains(text(), 'Lote {num_lote}')]/following-sibling::table//td[contains(text(), 'Valor Tasación')]/following-sibling::td").text.strip()
        datos_base["Valor Tasación"] = valor_tasacion
    except:
        pass

    # Extraer importe del depósito si está disponible
    try:
        importe_deposito = driver.find_element(By.XPATH, f"//h3[contains(text(), 'Lote {num_lote}')]/following-sibling::table//td[contains(text(), 'Importe del Depósito')]/following-sibling::td").text.strip()
        datos_base["Depósito"] = importe_deposito
    except:
        pass

    # Extraer datos del bien subastado
    try:
        seccion_bien = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//h3[contains(text(), 'Datos del bien subastado')]/following-sibling::div[1]"))
        )
        
        # Extraer datos de la tabla principal
        tabla_principal = seccion_bien.find_element(By.TAG_NAME, "table")
        for fila in tabla_principal.find_elements(By.TAG_NAME, "tr"):
            try:
                clave = fila.find_element(By.TAG_NAME, "th").text.strip()
                valor = fila.find_element(By.TAG_NAME, "td").text.strip()
                datos_base[mapeo_campos.get(clave, clave)] = valor
            except:
                continue
        
        # Extraer descripción detallada si está disponible
        try:
            descripcion = seccion_bien.find_element(By.XPATH, ".//h4[contains(text(), 'Descripción')]/following-sibling::table//td").text.strip()
            datos_base["Descripción"] = descripcion
        except:
            pass

    except Exception as e:
        logger.warning(f"No se encontraron datos del bien para el lote {num_lote}: {str(e)}")

    # Extraer puja específica del lote
    extraer_puja_final_lote(driver, datos_base, num_lote)

    return datos_base

def extraer_puja_final(driver, datos):
    try:
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Pujas"))).click()
        
        try:
            contenedor = WebDriverWait(driver, 5).until(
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
        WebDriverWait(driver, 3).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Pujas"))).click()
        
        tabla_pujas = WebDriverWait(driver, 3).until(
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