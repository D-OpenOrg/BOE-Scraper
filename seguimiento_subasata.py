import sys
import os
import threading
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import time
from datetime import datetime, timedelta

# Configurar Selenium
def configurar_driver():
    """Configura y devuelve un driver de Selenium."""
    try:
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        driver = webdriver.Chrome(options=options)
        print("Navegador configurado correctamente.")
        return driver
    except Exception as e:
        print(f"Error al configurar el navegador: {e}")
        return None

# Obtener precio de puja
def obtener_precio_puja(driver):
    try:
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'strong.destaca'))
        )
        puja_element = driver.find_element(By.CSS_SELECTOR, 'strong.destaca')
        return puja_element.text.strip()
    except Exception as e:
        print(f"Error al obtener el precio de la puja: {e}")
        return None

# Guardar datos en un archivo Excel
def guardar_datos_excel(codigo, precio, hora, archivo_excel):
    hoja_nombre = f"Subasta_{codigo[:31]}"  # Título con máximo 31 caracteres
    if not os.path.exists(archivo_excel):
        with pd.ExcelWriter(archivo_excel, engine='openpyxl') as writer:
            df = pd.DataFrame([[codigo, precio, hora]], columns=['Codigo', 'Precio', 'Hora'])
            df.to_excel(writer, index=False, sheet_name=hoja_nombre)
    else:
        with pd.ExcelWriter(archivo_excel, mode='a', engine='openpyxl', if_sheet_exists='overlay') as writer:
            try:
                df = pd.DataFrame([[codigo, precio, hora]], columns=['Codigo', 'Precio', 'Hora'])
                df.to_excel(writer, index=False, sheet_name=hoja_nombre, startrow=writer.sheets[hoja_nombre].max_row)
            except KeyError:
                df = pd.DataFrame([[codigo, precio, hora]], columns=['Codigo', 'Precio', 'Hora'])
                df.to_excel(writer, index=False, sheet_name=hoja_nombre)

# Monitorear subasta
def monitorear_subasta(driver, archivo_excel):
    try:
        subasta_codigo = driver.find_element(By.CSS_SELECTOR, 'div#contenido h2').text.strip()
        print(f"Monitoreando subasta: {subasta_codigo}")
        precio_anterior = obtener_precio_puja(driver)

        while True:
            time.sleep(30)  # Esperar antes de refrescar
            driver.refresh()
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'strong.destaca'))
            )
            precio_actual = obtener_precio_puja(driver)
            hora_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if precio_actual and precio_actual != precio_anterior:
                print(f"Cambio detectado en subasta {subasta_codigo}: {precio_actual}")
                guardar_datos_excel(subasta_codigo, precio_actual, hora_actual, archivo_excel)
                precio_anterior = precio_actual
    except Exception as e:
        print(f"Error al monitorear la subasta: {e}")

# Función principal
def iniciar_seguimiento_subastas():
    archivo_excel = "subastas_seguimiento.xlsx"
    driver = configurar_driver()

    if not driver:
        print("Error al inicializar el navegador.")
        return

    # Abrir BOE y esperar a que el usuario navegue
    driver.get("https://subastas.boe.es/reg/index.php")
    print("Por favor, inicia sesión en el BOE y navega a la subasta que deseas monitorear.")
    input("Presiona Enter cuando estés listo para monitorear la subasta...")

    while True:
        monitorear_subasta(driver, archivo_excel)
        agregar_mas = input("¿Quieres monitorear otra subasta? (si/no): ").strip().lower()
        if agregar_mas != "si":
            break
        else:
            print("Navega hasta la nueva subasta y presiona Enter para continuar...")
            input()

    print("Monitoreo finalizado.")
    driver.quit()

if __name__ == "__main__":
    iniciar_seguimiento_subastas()
