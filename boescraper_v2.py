import time
import logging
import pandas as pd
import os
import csv
from datetime import date, timedelta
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

def init_driver():
    """Inicializa el navegador con las opciones adecuadas."""
    options = webdriver.ChromeOptions()
    options.add_argument('--start-maximized')
    driver = webdriver.Chrome(options=options)
    return driver

def main():
    print("Iniciando script...")
    driver = init_driver()
    print("Driver iniciado.")
    try:
        resultados = []

        # Recorremos meses de 2024 en intervalos semanales
        # Modificar según necesidades (AITA)
        ###################################
        ###################################
        ###################################
        ###################################
        fecha_inicio = date(2024, 7, 1)
        fecha_fin_max = date(2024, 7, 2)
        paso = timedelta(days=7)
        ###################################
        ###################################
        ###################################
        ###################################

        actual = fecha_inicio
        while actual <= fecha_fin_max:
            fin_rango = min(actual + paso - timedelta(days=1), fecha_fin_max)
            logger.info(f"Buscando subastas con fecha fin de subasta entre {actual} y {fin_rango}...")

            # 1) Ir a la página de búsqueda avanzada
            driver.get(URL_BUSQUEDA_AVANZADA)
            time.sleep(0.5)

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
                time.sleep(0.5)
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
        guardar_csv(resultados, "subastas_2024.csv")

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
                time.sleep(0.5)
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
                time.sleep(0.5)
            except Exception as ex:
                logger.error(f"Error procesando subasta {i}: {ex}")
                try:
                    driver.back()
                except:
                    pass
                time.sleep(0.5)

        # Pasar a la siguiente página (si existe)
        if not ir_a_siguiente_pagina(driver):
            break

    return resultados

def obtener_enlaces_subastas(driver):
    """
    Localiza enlaces de subastas en la página de resultados.
    Basado en tu HTML: <li class="resultado-busqueda"> <a class="resultado-busqueda-link-defecto">
    """
    res = []
    elems = driver.find_elements(By.CSS_SELECTOR, "li.resultado-busqueda a.resultado-busqueda-link-defecto")
    for e in elems:
        href = e.get_attribute("href")
        if href:
            res.append(href)
    return res

def ir_a_siguiente_pagina(driver):
    """
    Clic en "Pág. siguiente" si existe (li[@class='paginaSig']/a).
    Devuelve True si se pulsó, False si no existe.
    """
    try:
        boton_siguiente = driver.find_element(By.XPATH, "//li[@class='paginaSig']/a")
        boton_siguiente.click()
        time.sleep(0.5)
        return True
    except NoSuchElementException:
        logger.info("No hay más páginas (no se encontró 'Pág. siguiente').")
        return False
    except Exception as e:
        logger.warning(f"Problema al pulsar en 'Pág. siguiente': {e}")
        return False

def extraer_datos_subasta(driver):
    """
    Desde la página de detalle:
      - Lee la 'Información general' (#idBloqueDatos1).
      - Si hay pestaña 'Lotes', recorre cada lote.
      - Si no hay 'Lotes', pasa a 'Bienes'.
      - Pestaña 'Pujas' (opcional).
    Devuelve dict (1 subasta) o lista (varios lotes).
    """
    time.sleep(0.5)
    datos_subasta = {}

    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "idBloqueDatos1"))
        )
    except TimeoutException:
        logger.error("No se pudo cargar #idBloqueDatos1.")
        return None

    # 1) Información general
    try:
        tabla_info = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos1 table")
        filas = tabla_info.find_elements(By.TAG_NAME, "tr")
        for fila in filas:
            try:
                th = fila.find_element(By.TAG_NAME, "th").text.strip()
                td = fila.find_element(By.TAG_NAME, "td").text.strip()
                datos_subasta[th] = td
            except:
                pass
    except NoSuchElementException:
        logger.warning("No se encontró la tabla de info general en #idBloqueDatos1.")

    # 2) Pestaña "Lotes" o "Bienes"
    try:
        tab_lotes = driver.find_element(By.LINK_TEXT, "Lotes")
        tab_lotes.click()
        time.sleep(0.5)
        return extraer_lotes(driver, datos_subasta)
    except NoSuchElementException:
        # Si no hay lotes, probamos 'Bienes'
        pass

    try:
        tab_bienes = WebDriverWait(driver, 3).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Bienes"))
        )
        tab_bienes.click()
        time.sleep(0.5)

        try:
            WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.ID, "idBloqueDatos3"))
            )
            tabla_bienes = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos3 table")
            filas_bienes = tabla_bienes.find_elements(By.TAG_NAME, "tr")
            for fila in filas_bienes:
                try:
                    th = fila.find_element(By.TAG_NAME, "th").text.strip()
                    td = fila.find_element(By.TAG_NAME, "td").text.strip()
                    datos_subasta[th] = td
                except:
                    pass
        except NoSuchElementException:
            logger.warning("No se encontró la tabla de bienes en #idBloqueDatos3.")
    except Exception as e:
        logger.warning(f"No se pudo abrir pestaña 'Bienes': {e}")

    # 3) Pujas finales (solo si subasta sin lotes)
    extraer_puja_final(driver, datos_subasta)

    return datos_subasta

def extraer_lotes(driver, info_general):
    resultados_lotes = []

    lotes_elems = driver.find_elements(By.CSS_SELECTOR, "ul.navlistver li a")
    lotes_hrefs = []
    for elem in lotes_elems:
        href = elem.get_attribute("href")
        if href:
            lotes_hrefs.append(href)

    for index, url_lote in enumerate(lotes_hrefs, start=1):
        try:
            driver.get(url_lote)
            time.sleep(0.5)

            datos_lote = extraer_datos_lote(driver, info_general, index)
            datos_lote["Lote"] = index
            resultados_lotes.append(datos_lote)
        except Exception as ex:
            logger.warning(f"No se pudo procesar el Lote {index} con URL={url_lote}: {ex}")

    return resultados_lotes

def extraer_datos_lote(driver, info_general, numero_lote):
    datos = dict(info_general)

    # Datos relacionados con la subasta del lote
    try:
        tabla_rel = driver.find_element(
            By.XPATH, 
            "//h3[contains(text(),'Datos relacionados con la subasta del lote')]/following-sibling::table"
        )
        filas = tabla_rel.find_elements(By.TAG_NAME, "tr")
        for f in filas:
            try:
                th = f.find_element(By.TAG_NAME, "th").text.strip()
                td = f.find_element(By.TAG_NAME, "td").text.strip()
                datos[th] = td
            except:
                pass
    except NoSuchElementException:
        logger.info("No se encontró la tabla 'Datos relacionados con la subasta del lote'.")

    # Datos del bien subastado
    try:
        tabla_bien = driver.find_element(
            By.XPATH,
            "//h3[contains(text(),'Datos del bien subastado')]/following-sibling::table"
        )
        filas_bien = tabla_bien.find_elements(By.TAG_NAME, "tr")
        for f in filas_bien:
            try:
                th = f.find_element(By.TAG_NAME, "th").text.strip()
                td = f.find_element(By.TAG_NAME, "td").text.strip()
                datos[th] = td
            except:
                pass
    except NoSuchElementException:
        logger.info("No se encontró la tabla 'Datos del bien subastado'.")

    # Pujas de este lote
    extraer_puja_final_lote(driver, datos, numero_lote)

    return datos

def extraer_puja_final(driver, datos_subasta):
    """Extrae la puja final basada en la estructura HTML proporcionada."""
    try:
        # Intentar acceder a la pestaña de Pujas
        tab_pujas = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Pujas"))
        )
        tab_pujas.click()
        
        # Localizar el importe usando el nuevo selector
        try:
            # Primero buscar el contenedor por ID (notar posible typo en el HTML)
            contenedor_puja = WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((By.XPATH, "//div[contains(@id, 'BloqueDatos8') or contains(@id, 'Bloguebatos8')]"))
            )
            
            # Extraer directamente el valor de la etiqueta <strong>
            importe = contenedor_puja.find_element(By.CSS_SELECTOR, "strong.destaca").text.strip()
            datos_subasta["Puja_Final"] = importe.split("=")[0].strip()  # Eliminar "$0" si existe
            
        except Exception as e:
            logger.warning(f"Fallo en selector principal: {str(e)}")
            # Método alternativo por texto
            try:
                importe = driver.find_element(
                    By.XPATH, 
                    "//h4[contains(., 'Puja máxima')]/following::strong[@class='destaca']"
                ).text.strip()
                datos_subasta["Puja_Final"] = importe
            except:
                datos_subasta["Puja_Final"] = "No disponible"

    except NoSuchElementException:
        datos_subasta["Puja_Final"] = "Sin pestaña Pujas"
    except Exception as e:
        logger.error(f"Error crítico: {str(e)}")
        datos_subasta["Puja_Final"] = "Error"

def extraer_puja_final_lote(driver, datos_lote, numero_lote):
    """Filtra la puja correspondiente a 'numero_lote'."""
    try:
        tab_pujas = driver.find_element(By.LINK_TEXT, "Pujas")
        tab_pujas.click()
        time.sleep(0.5)

        try:
            tabla_pujas = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos8 table")
            filas = tabla_pujas.find_elements(By.TAG_NAME, "tr")
            for f in filas:
                celdas = f.find_elements(By.TAG_NAME, "td")
                if len(celdas) == 2:
                    lote_txt = celdas[0].text.strip()
                    puja_txt = celdas[1].text.strip()

                    # Si coincide con numero_lote, guardamos en 'Puja'
                    if lote_txt.isdigit() and int(lote_txt) == numero_lote:
                        datos_lote["Puja"] = puja_txt
                        break

        except NoSuchElementException:
            logger.info("No se encontró la tabla de pujas en #idBloqueDatos8 (lotes).")

    except NoSuchElementException:
        logger.info("No hay pestaña 'Pujas' en subasta-lotes.")
    except Exception as e:
        logger.warning(f"Error al extraer puja final de un lote: {e}")

def guardar_csv(data, nombre_csv):
    if not data:
        logger.warning("No hay datos para guardar en CSV (lista vacía).")
        return
    df = pd.DataFrame(data)

    carpeta_script = os.path.dirname(os.path.abspath(__file__))
    ruta_salida = os.path.join(carpeta_script, nombre_csv)

    if os.path.exists(ruta_salida):
        df.to_csv(
            ruta_salida,
            mode='a',
            index=False,
            encoding='utf-8-sig',
            sep=';',
            quotechar='"',
            quoting=csv.QUOTE_ALL
        )
        logger.info(f"Datos guardados en el archivo existente '{nombre_csv}'")
    else:
        df.to_csv(
            ruta_salida,
            index=False,
            encoding='utf-8-sig',
            sep=';',
            quotechar='"',
            quoting=csv.QUOTE_ALL
        )
        logger.info(f"Datos guardados en '{nombre_csv}'")

    logger.info(f"Datos guardados en '{nombre_csv}'")

if __name__ == "__main__":
    main()