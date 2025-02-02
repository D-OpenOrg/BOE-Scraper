import pandas as pd

# Load the uploaded CSV file to check its structure
file_path = './subastas_boe_20250121_144641.csv'
data = pd.read_csv(file_path, encoding='utf-8')

# Display the first few rows to understand the structure
data.head()

# 1. Dividir la columna "Fecha de inicio" en dos: Fecha y Hora
data[['Fecha de inicio (Fecha)', 'Fecha de inicio (Hora)']] = data['Fecha de inicio'].str.extract(r'(\d{2}-\d{2}-\d{4}) (\d{2}:\d{2}:\d{2})')

# 2. Dividir la columna "Fecha de conclusión" en dos: Fecha y Hora
data[['Fecha de conclusión (Fecha)', 'Fecha de conclusión (Hora)']] = data['Fecha de conclusión'].str.extract(r'(\d{2}-\d{2}-\d{4}) (\d{2}:\d{2}:\d{2})')

# 3. Formatear valores monetarios (remover símbolos y convertir a float)
data['Cantidad reclamada'] = data['Cantidad reclamada'].str.replace('.', '', regex=False).str.replace(',', '.', regex=False).str.replace(' €', '', regex=False).astype(float, errors='ignore')
data['Valor subasta'] = data['Valor subasta'].str.replace('.', '', regex=False).str.replace(',', '.', regex=False).str.replace(' €', '', regex=False).astype(float, errors='ignore')

# 4. Eliminar columnas vacías
data = data.dropna(how='all', axis=1)

# 5. Renombrar columnas para mayor claridad
data.rename(columns={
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
    'Nombre paraje': 'Paraje',
}, inplace=True)

# Guardar el archivo procesado
output_file = './subastas_procesado.xlsx'
data.to_excel(output_file, index=False)

print(f"Archivo guardado en: {output_file}")
