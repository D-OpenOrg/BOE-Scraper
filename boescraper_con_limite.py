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

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# URL de la búsqueda avanzada de subastas
URL_BUSQUEDA_AVANZADA = "https://subastas.boe.es/subastas_ava.php"

MAX_SUBASTAS = 7  # <-- Aquí definimos el máximo de subastas que queremos procesar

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

        # Recorremos diciembre de 2024 en intervalos semanales
        fecha_inicio = date(2024, 12, 1)
        fecha_fin_max = date(2024, 12, 31)
        paso = timedelta(days=7)

        actual = fecha_inicio
        while actual <= fecha_fin_max:
            fin_rango = min(actual + paso - timedelta(days=1), fecha_fin_max)
            logger.info(f"Buscando subastas con fecha fin de subasta entre {actual} y {fin_rango}...")

            # 1) Ir a la página de búsqueda avanzada
            driver.get(URL_BUSQUEDA_AVANZADA)
            time.sleep(2)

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
                time.sleep(2)
            except Exception as e:
                logger.error(f"No se pudo hacer clic en 'Buscar': {e}")
                actual = fin_rango + timedelta(days=1)
                continue

            # 5) Extraer todas las subastas de esta página (y paginación si hubiera),
            #    pero sin sobrepasar MAX_SUBASTAS
            datos_semana = extraer_subastas_de_resultados(driver, MAX_SUBASTAS - len(resultados))
            resultados.extend(datos_semana)

            # Si ya hemos llegado a MAX_SUBASTAS, paramos del todo
            if len(resultados) >= MAX_SUBASTAS:
                logger.info(f"Se han obtenido ya {len(resultados)} subastas. Deteniendo el bucle.")
                break

            # Siguiente bloque de fechas
            actual = fin_rango + timedelta(days=1)

        # 6) Al final, guardamos en CSV
        guardar_csv(resultados, "subastas_diciembre_2024_test.csv")

    except Exception as e:
        logger.error(f"Error global: {e}")
    finally:
        driver.quit()

def extraer_subastas_de_resultados(driver, max_pendientes):
    """
    Recorre la página de 'Resultados' y su paginación,
    pero solo procesa 'max_pendientes' subastas como máximo.
    """
    resultados = []
    while True:
        # Obtener enlaces de las subastas en la página actual
        enlaces = obtener_enlaces_subastas(driver)
        logger.info(f"Encontradas {len(enlaces)} subastas en esta página.")

        for i, link in enumerate(enlaces, start=1):
            if len(resultados) >= max_pendientes:
                # Ya tenemos las subastas necesarias en esta página
                logger.info("Ya se ha alcanzado el máximo de subastas que queríamos procesar en esta página.")
                break

            logger.info(f"Procesando subasta {i} / {len(enlaces)} en la página actual")
            try:
                driver.get(link)
                time.sleep(1)
                data_sub = extraer_datos_subasta(driver)
                if data_sub:
                    if isinstance(data_sub, list):
                        # si es una subasta con varios lotes => añade varios dicts
                        for d in data_sub:
                            if len(resultados) < max_pendientes:
                                resultados.append(d)
                            else:
                                break
                    else:
                        resultados.append(data_sub)

                # Volver atrás para seguir con la lista
                driver.back()
                time.sleep(1)
            except Exception as ex:
                logger.error(f"Error procesando subasta {i}: {ex}")
                try:
                    driver.back()
                except:
                    pass
                time.sleep(1)

        if len(resultados) >= max_pendientes:
            break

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
        time.sleep(2)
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
      - Opcional: pestaña 'Pujas' para ver puja final.
    Devuelve dict (1 subasta) o lista de dicts (varios lotes).
    """
    time.sleep(1)
    datos_subasta = {}

    # 1) Esperar a #idBloqueDatos1
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "idBloqueDatos1"))
        )
    except TimeoutException:
        logger.error("No se pudo cargar #idBloqueDatos1.")
        return None

    # 2) Tabla de "Información general"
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
        logger.warning("No se encontró la tabla en #idBloqueDatos1.")

    # 3) Comprobar si existe pestaña "Lotes"
    try:
        tab_lotes = driver.find_element(By.LINK_TEXT, "Lotes")
        tab_lotes.click()
        time.sleep(2)
        return extraer_lotes(driver, datos_subasta)
    except NoSuchElementException:
        # No hay lotes => subasta normal
        pass

    # 4) Pestaña 'Bienes'
    try:
        tab_bienes = WebDriverWait(driver, 3).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Bienes"))
        )
        tab_bienes.click()
        time.sleep(2)

        # Esperar #idBloqueDatos3
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.ID, "idBloqueDatos3"))
        )

        try:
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
            logger.warning("No se encontró tabla de bienes en #idBloqueDatos3.")
    except Exception as e:
        logger.warning(f"No se pudo abrir pestaña 'Bienes': {e}")

    # 5) (Opcional) Pestaña 'Pujas' => puja final global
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

    # Para cada enlace, pasamos "index" como el número de lote
    for index, url_lote in enumerate(lotes_hrefs, start=1):
        try:
            driver.get(url_lote)
            time.sleep(2)

            # Aquí le pasamos 'index' a extraer_datos_lote
            datos_lote = extraer_datos_lote(driver, info_general, index)
            datos_lote["Lote"] = index  # Así en el CSV tendremos un campo "Lote"

            resultados_lotes.append(datos_lote)

        except Exception as ex:
            logger.warning(f"No se pudo procesar el Lote {index} con URL={url_lote}: {ex}")

    return resultados_lotes


def extraer_datos_lote(driver, info_general, numero_lote):
    """
    Extrae:
      - Tabla "Datos relacionados con la subasta del lote"
      - Tabla "Datos del bien subastado"
      - (Opcional) pestaña 'Pujas' para ver la puja de este lote
    Retorna un dict que combina info_general + info del lote.
    """
    datos = dict(info_general)

    # 1) "Datos relacionados con la subasta del lote"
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

    # 2) "Datos del bien subastado"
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

    # 3) Pujas del lote (opcional)
    extraer_puja_final_lote(driver, datos, numero_lote)

    return datos

def extraer_puja_final(driver, datos_subasta):
    """
    Para subasta sin lotes, la pestaña 'Pujas' puede mostrar una puja final global.
    """
    try:
        tab_pujas = driver.find_element(By.LINK_TEXT, "Pujas")
        tab_pujas.click()
        time.sleep(2)

        try:
            tabla_pujas = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos8 table")
            filas = tabla_pujas.find_elements(By.TAG_NAME, "tr")
            for f in filas:
                celdas = f.find_elements(By.TAG_NAME, "td")
                if len(celdas) == 2:
                    lote_txt = celdas[0].text.strip()
                    puja_txt = celdas[1].text.strip()
                    datos_subasta[f"Puja_{lote_txt}"] = puja_txt
        except NoSuchElementException:
            logger.info("No se encontró la tabla de pujas #idBloqueDatos8 (subasta sin lotes).")

    except NoSuchElementException:
        logger.info("No hay pestaña 'Pujas' (en esta subasta).")
    except Exception as e:
        logger.warning(f"Error al extraer puja final global: {e}")

def extraer_puja_final_lote(driver, datos_lote, numero_lote):
    """
    Para subasta con varios lotes, la pestaña 'Pujas' muestra la tabla "Lote | Importe de la puja".
    Queremos guardar SOLAMENTE la puja correspondiente al lote actual (numero_lote).
    """
    try:
        tab_pujas = driver.find_element(By.LINK_TEXT, "Pujas")
        tab_pujas.click()
        time.sleep(2)

        try:
            tabla_pujas = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos8 table")
            filas = tabla_pujas.find_elements(By.TAG_NAME, "tr")
            for f in filas:
                celdas = f.find_elements(By.TAG_NAME, "td")
                if len(celdas) == 2:
                    lote_txt = celdas[0].text.strip()  # ej: "1", "2", ...
                    puja_txt = celdas[1].text.strip()

                    # Comparamos con 'numero_lote' actual:
                    if lote_txt.isdigit() and int(lote_txt) == numero_lote:
                        # Guardamos la puja en UNA SOLA clave "Puja"
                        datos_lote["Puja"] = puja_txt
                        # Si quieres dejar de buscar, rompemos el bucle
                        break

        except NoSuchElementException:
            logger.info("No se encontró la tabla de pujas en #idBloqueDatos8 (lotes).")

    except NoSuchElementException:
        logger.info("No hay pestaña 'Pujas' en subasta-lotes.")
    except Exception as e:
        logger.warning(f"Error al extraer puja final de un lote: {e}")


def guardar_csv(data, nombre_csv):
    """Pasa la lista de diccionarios a CSV con UTF-8 BOM."""
    if not data:
        logger.warning("No hay datos para guardar en CSV (lista vacía).")
        return
    df = pd.DataFrame(data)

    carpeta_script = os.path.dirname(os.path.abspath(__file__))
    ruta_salida = os.path.join(carpeta_script, nombre_csv)

    df.to_csv(
        ruta_salida,
        index=False,
        encoding='utf-8-sig',
        sep=';',
        quotechar='"',
        quoting=csv.QUOTE_ALL  # o QUOTE_MINIMAL
    )

    logger.info(f"Datos guardados en '{nombre_csv}'")


if __name__ == "__main__":
    main()