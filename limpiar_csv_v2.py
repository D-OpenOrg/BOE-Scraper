import argparse
import pandas as pd
import re

def parse_args():
    parser = argparse.ArgumentParser(description="Limpia y exporta a Excel el CSV generado por los extractores.")
    parser.add_argument("--input", default="./subastas_boe_20250121_144641.csv",
                        help="Ruta al fichero CSV de entrada.")
    parser.add_argument("--output", default="./subastas_procesado.xlsx",
                        help="Ruta del fichero Excel de salida. Por defecto: ./subastas_procesado.xlsx")
    return parser.parse_args()

args = parse_args()

# Ruta al CSV original
file_path = args.input
output_file = args.output

# Leemos el CSV (ajusta encoding, separador, etc. según corresponda)
data = pd.read_csv(file_path, encoding='utf-8', sep=';')

# -------------------------------------
# 1. Revisar la estructura
# -------------------------------------
print("Columnas iniciales:")
print(data.columns)
print("\nEjemplo de filas:")
print(data.head())

# -------------------------------------
# 2. Dividir columna "Fecha de inicio" en Fecha y Hora, 
#    asumiendo formato "DD-MM-YYYY HH:MM:SS"
# -------------------------------------
if 'Fecha de inicio' in data.columns:
    # Usamos una expresión regular para extraer la parte de fecha y la de hora
    data[['Fecha de inicio (Fecha)', 'Fecha de inicio (Hora)']] = data['Fecha de inicio'].str.extract(
        r'(\d{2}-\d{2}-\d{4})\s+(\d{2}:\d{2}:\d{2})'
    )

# -------------------------------------
# 3. Dividir columna "Fecha de conclusión" en Fecha y Hora,
#    mismo formato "DD-MM-YYYY HH:MM:SS"
# -------------------------------------
if 'Fecha de conclusión' in data.columns:
    data[['Fecha de conclusión (Fecha)', 'Fecha de conclusión (Hora)']] = data['Fecha de conclusión'].str.extract(
        r'(\d{2}-\d{2}-\d{4})\s+(\d{2}:\d{2}:\d{2})'
    )

# -------------------------------------
# 4. Formatear valores monetarios
#    (remover símbolos, . y cambiar , por .)
#    y convertir a float
# -------------------------------------
def formatear_monetario(serie):
    """Quita ' €', puntos y cambia coma decimal a punto."""
    return (
        serie
        .str.replace(r'\.', '', regex=True)   # Quita puntos de miles
        .str.replace(r',', '.', regex=True)   # Reemplaza coma por punto
        .str.replace(r' €', '', regex=True)   # Quita ' €'
        .astype(float, errors='ignore')       # Convierte a float si posible
    )

for col_monetaria in ['Cantidad reclamada', 'Valor subasta', 'Tasación', 'Puja mínima', 'Importe del depósito']:
    if col_monetaria in data.columns:
        data[col_monetaria] = formatear_monetario(data[col_monetaria].astype(str))

# -------------------------------------
# 5. Eliminar columnas que estén 100% vacías
# -------------------------------------
data = data.dropna(how='all', axis=1)

# -------------------------------------
# 6. Renombrar columnas para mayor claridad
#    (ajusta según las tuyas reales)
# -------------------------------------
renombres = {
    'Identificador': 'ID Subasta',
    'Cuenta expediente': 'Cuenta Expediente',
    'Anuncio BOE': 'Anuncio en BOE',
    'Visitable': 'Es visitable',
    'Cargas': 'Descripción de cargas',
    'Información adicional': 'Detalles adicionales',
    'Inscripción registral': 'Registro',
    'Forma adjudicación': 'Adjudicación',
    'Título jurídico': 'Título jurídico',
    'Superficie': 'Superficie (m2)',
    'Cuota': 'Cuota participación',
    'Parcela': 'Parcela',
    'Nombre paraje': 'Paraje'
}
data.rename(columns=renombres, inplace=True)

# -------------------------------------
# 7. Guardar en Excel
# -------------------------------------
data.to_excel(output_file, index=False)

print(f"\nArchivo procesado y guardado en: {output_file}")