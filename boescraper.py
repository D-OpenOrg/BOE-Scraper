import time
import logging
import pandas as pd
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

URL_INICIO = "https://subastas.boe.es/reg/index.php"

def init_driver():
    """Inicializa el navegador con las opciones adecuadas."""
    options = webdriver.ChromeOptions()
    options.add_argument('--start-maximized')
    driver = webdriver.Chrome(options=options)
    return driver

def navegar_provincias(driver):
    """
    - Entra en la página principal de subastas del BOE.
    - Obtiene la lista de provincias con subastas (> 0).
    - Para cada provincia, recorre todas las páginas de resultados y extrae los enlaces de subastas.
    - Devuelve una lista de diccionarios con todos los datos.
    """
    resultados = []
    driver.get(URL_INICIO)

    try:
        # Espera a que aparezca el select de provincias
        select_elem = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "ID_provincia"))
        )
        select_prov = Select(select_elem)

        # Recolectamos las provincias que tengan subastas (>0)
        provincias_validas = []
        for option in select_prov.options:
            val = option.get_attribute("value")
            if val and val.isdigit():
                # Texto tipo: "A Coruña (4)"
                txt = option.text
                if '(' in txt and ')' in txt:
                    num = txt.split('(')[-1].split(')')[0].strip()
                else:
                    num = "0"
                if num.isdigit() and int(num) > 0:
                    nombre_prov = txt.split('(')[0].strip()
                    provincias_validas.append((val, nombre_prov))

        # Iteramos cada provincia
        for valor_prov, nombre_provincia in provincias_validas:
            logger.info(f"Procesando provincia: {nombre_provincia}")
            driver.get(URL_INICIO)
            time.sleep(1)

            # Seleccionamos la provincia
            sel = Select(WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, "ID_provincia"))
            ))
            sel.select_by_value(valor_prov)

            # Clic en "Buscar"
            btn_buscar = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='submit'][value='Buscar']"))
            )
            btn_buscar.click()
            time.sleep(2)

            # Recorremos *todas* las páginas de resultados
            while True:
                # Obtenemos subastas de la página actual
                subasta_links = obtener_enlaces_subastas(driver)

                logger.info(f"Encontradas {len(subasta_links)} subastas en esta página de {nombre_provincia}.")

                # Para cada enlace, extraemos info
                for i, link in enumerate(subasta_links, start=1):
                    logger.info(f"Procesando subasta {i} de {len(subasta_links)} (página actual) en {nombre_provincia}")
                    try:
                        driver.get(link)
                        time.sleep(1)
                        data_sub = extraer_datos_subasta(driver, nombre_provincia)
                        if data_sub:
                            resultados.append(data_sub)
                        # Volvemos a la página de la lista para seguir con el siguiente enlace
                        driver.back()
                        time.sleep(1)
                    except Exception as e:
                        logger.error(f"Error procesando subasta {i}: {e}")
                        # Intentamos volver por si quedamos en la ficha
                        driver.back()
                        time.sleep(1)
                        continue

                # Intentamos ir a la siguiente página
                if not ir_a_siguiente_pagina(driver):
                    # Si no hay siguiente, salimos del bucle
                    break

    except Exception as e:
        logger.error(f"Error en la navegación de provincias: {e}")

    return resultados

def obtener_enlaces_subastas(driver):
    """
    Devuelve la lista de enlaces (href) de subastas en la página de resultados actual.
    Usamos solo uno de los dos enlaces que suelen aparecer por subasta para evitar duplicados.
    """
    enlaces = []
    # Aquí elegimos, por ejemplo, el de clase 'resultado-busqueda-link-defecto'
    # Si quieres el otro, cambia a 'resultado-busqueda-link-otro'
    elems = driver.find_elements(By.CSS_SELECTOR, "li.resultado-busqueda a.resultado-busqueda-link-defecto")
    for e in elems:
        href = e.get_attribute("href")
        if href:
            enlaces.append(href)
    return enlaces

def ir_a_siguiente_pagina(driver):
    """
    Intenta hacer clic en el enlace o botón para pasar a la página siguiente.
    Devuelve True si lo encontró y cambió de página, False si no existe siguiente.
    """
    try:
        # Dependiendo de cómo esté la paginación en el BOE:
        #   - un link con texto 'Siguiente >>' o 'Siguiente'
        #   - un link con un selector CSS .paginar li a.siguiente ...
        # Aquí probamos con un localizador genérico:
        boton_siguiente = driver.find_element(By.XPATH, "//li[@class='paginaSig']/a")
        boton_siguiente.click()
        time.sleep(2)
        return True
    except NoSuchElementException:
        # No hay más páginas
        logger.info("No se encontró botón de 'Siguiente'. Fin de esta provincia.")
        return False
    except Exception as e:
        logger.warning(f"No se pudo pulsar en siguiente página: {e}")
        return False

def extraer_datos_subasta(driver, provincia):
    """
    Dentro de la ficha de una subasta:
    - Extraemos todos los <th> y <td> de la 'Información general'
    - Pasamos a 'Bienes' y también recopilamos datos.
    """
    datos = {"Provincia": provincia}

    # Esperar algo que identifique la ficha
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "idBloqueDatos1"))
        )
    except TimeoutException:
        logger.error("No cargó la página de detalle (idBloqueDatos1).")
        return None

    # 1) Información general
    # Recorremos la tabla <table> dentro de #idBloqueDatos1
    try:
        tabla_info = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos1 table")
        filas = tabla_info.find_elements(By.TAG_NAME, "tr")
        for fila in filas:
            try:
                th = fila.find_element(By.TAG_NAME, "th").text.strip()
                td = fila.find_element(By.TAG_NAME, "td").text.strip()
                datos[th] = td
            except:
                pass  # Si alguna fila no tiene <th> o <td>, la saltamos
    except NoSuchElementException:
        logger.warning("No se encontró la tabla de información general.")

    # 2) Cambiar a la pestaña 'Bienes'
    try:
        tab_bienes = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Bienes"))
        )
        tab_bienes.click()
        time.sleep(2)

        # Esperamos a que aparezca #idBloqueDatos3 (o la tabla de bienes)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "idBloqueDatos3"))
        )

        # A veces hay varios bienes (Bien 1, Bien 2...).
        # Para simplificar, buscamos la tabla principal
        # (Si cada bien está en una tabla, habría que iterar).
        try:
            tabla_bienes = driver.find_element(By.CSS_SELECTOR, "#idBloqueDatos3 table")
            filas_bienes = tabla_bienes.find_elements(By.TAG_NAME, "tr")
            for fila in filas_bienes:
                try:
                    th = fila.find_element(By.TAG_NAME, "th").text.strip()
                    td = fila.find_element(By.TAG_NAME, "td").text.strip()
                    datos[th] = td
                except:
                    pass
        except NoSuchElementException:
            logger.warning("No se encontró la tabla de bienes en la pestaña 'Bienes'.")
    except Exception as e:
        logger.warning(f"No se pudo entrar o extraer datos en 'Bienes': {e}")

    return datos

def guardar_csv(data):
    if not data:
        logger.warning("No hay datos para guardar. El CSV no se generará.")
        return
    df = pd.DataFrame(data)
    filename = f"subastas_boe_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    logger.info(f"Datos guardados en {filename}")

def main():
    driver = init_driver()
    try:
        resultados = navegar_provincias(driver)
        guardar_csv(resultados)
    except Exception as e:
        logger.error(f"Error global: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
