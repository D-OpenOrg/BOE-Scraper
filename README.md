<div align="center">

# 🏛️ BOE-Scraper

### Extractor de Subastas del Boletín Oficial del Estado · Spanish BOE Auction Scraper

[![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Selenium](https://img.shields.io/badge/Selenium-WebDriver-43B02A?style=for-the-badge&logo=selenium&logoColor=white)](https://www.selenium.dev/)
[![Pandas](https://img.shields.io/badge/Pandas-DataFrame-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![License](https://img.shields.io/badge/License-All%20Rights%20Reserved-red?style=for-the-badge)](LICENSE)

---

*Recopila, procesa y analiza subastas de bienes inmuebles publicadas en el BOE.*  
*Collects, processes, and analyses real-estate auctions published in the Spanish BOE.*

</div>

---

## 📋 Tabla de Contenidos · Table of Contents

| 🇪🇸 Español | 🇬🇧 English |
|---|---|
| [Descripción](#-descripción--description) | [Description](#-descripción--description) |
| [Características](#-características--features) | [Features](#-características--features) |
| [Instalación rápida](#-instalación-rápida--quickstart) | [Quickstart](#-instalación-rápida--quickstart) |
| [Uso](#-uso--usage) | [Usage](#-uso--usage) |
| [Configuración](#-configuración--configuration) | [Configuration](#-configuración--configuration) |
| [Salida / Output](#-salida--output) | [Output](#-salida--output) |
| [Estructura del proyecto](#-estructura-del-proyecto--project-structure) | [Project structure](#-estructura-del-proyecto--project-structure) |
| [Contribuciones](#-contribuciones--contributing) | [Contributing](#-contribuciones--contributing) |
| [Licencia](#-licencia--license) | [License](#-licencia--license) |

---

## 🌍 Descripción · Description

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Descripción

**BOE-Scraper** es una herramienta de scraping en Python que extrae automáticamente datos de subastas de bienes inmuebles publicadas en el [Portal de Subastas del BOE](https://subastas.boe.es). Permite recopilar información detallada (inmueble, valoración, puja mínima, puja final, etc.) para rangos de fechas arbitrarios y exportarla a CSV/Excel para su posterior análisis.

El proyecto incluye:

- Un extractor básico de muestra
- Un extractor optimizado con mejor manejo de errores
- Un extractor **paralelo** de alto rendimiento
- Una utilidad de limpieza y normalización de datos
- Un cuaderno Jupyter de análisis exploratorio

</td>
<td width="50%" valign="top">

### 🇬🇧 Description

**BOE-Scraper** is a Python scraping toolkit that automatically extracts real-estate auction data published on the [BOE Auction Portal](https://subastas.boe.es). It collects detailed information (property details, valuation, minimum bid, final bid, etc.) for arbitrary date ranges and exports it to CSV/Excel for downstream analysis.

The project includes:

- A basic sample extractor
- An optimized extractor with improved error handling
- A **parallel** high-performance extractor
- A data-cleaning and normalisation utility
- A Jupyter notebook for exploratory data analysis

</td>
</tr>
</table>

---

## ✨ Características · Features

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Características

- 🔍 **Búsqueda avanzada** por rango de fechas en subastas.boe.es
- 📄 **Paginación automática** a través de múltiples páginas de resultados
- 🏠 **Extracción completa de lotes**: datos del inmueble, valoración, cargas, posesión, etc.
- ⚡ **Procesamiento en paralelo** con `multiprocessing` (usa todos los núcleos disponibles)
- 💾 **Exportación CSV** con separador `;` y codificación UTF-8 con BOM
- 🧹 **Limpieza de datos**: elimina caracteres especiales, convierte valores monetarios y separa fechas
- 📊 **Exportación a Excel** con columnas normalizadas
- 📝 **Logging detallado** a consola y fichero

</td>
<td width="50%" valign="top">

### 🇬🇧 Features

- 🔍 **Advanced search** by date range on subastas.boe.es
- 📄 **Automatic pagination** across multiple result pages
- 🏠 **Full lot extraction**: property data, valuation, encumbrances, possession status, etc.
- ⚡ **Parallel processing** via `multiprocessing` (uses all available CPU cores)
- 💾 **CSV export** with `;` separator and UTF-8 BOM encoding
- 🧹 **Data cleaning**: strips special characters, converts monetary values, splits date fields
- 📊 **Excel export** with normalized column names
- 📝 **Detailed logging** to both console and file

</td>
</tr>
</table>

---

## 🚀 Instalación rápida · Quickstart

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Instalación rápida

**Requisitos previos**
- Python 3.x
- Google Chrome instalado
- [ChromeDriver](https://chromedriver.chromium.org/downloads) con la misma versión que tu Chrome

**1. Clona el repositorio**
```bash
git clone https://github.com/DiegoLopezAroca/BOE-Scraper.git
cd BOE-Scraper
```

**2. Instala las dependencias**
```bash
pip install -r requirements.txt
```

**3. Ejecuta el extractor**
```bash
python boescraper_v2.py
```

</td>
<td width="50%" valign="top">

### 🇬🇧 Quickstart

**Prerequisites**
- Python 3.x
- Google Chrome installed
- [ChromeDriver](https://chromedriver.chromium.org/downloads) matching your Chrome version

**1. Clone the repository**
```bash
git clone https://github.com/DiegoLopezAroca/BOE-Scraper.git
cd BOE-Scraper
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Run the scraper**
```bash
python boescraper_v2.py
```

</td>
</tr>
</table>

> **Nota · Note:** Asegúrate de que `chromedriver` esté en tu `PATH` o en el directorio del proyecto antes de ejecutar cualquier script. · Make sure `chromedriver` is on your `PATH` or in the project directory before running any script.

---

## 🛠️ Uso · Usage

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Uso

#### Extractor básico con límite
```bash
python boescraper.py
# Extrae máx. 10 subastas (diciembre 2024)
# Genera: subastas_diciembre_2024.csv

# Opciones CLI:
python boescraper.py --start-date 2024-11-01 --end-date 2024-11-30 \
                     --max-auctions 20 --output mis_subastas.csv
```

#### Extractor v2 (recomendado)
```bash
python boescraper_v2.py
# Extrae todas las subastas encontradas
# Genera: subastas_2023.csv

# Opciones CLI:
python boescraper_v2.py --start-date 2024-01-01 --end-date 2024-03-31 \
                        --output subastas_q1_2024.csv
```

#### Extractor en paralelo (alto volumen)
```bash
python multi_scraper.py
# Usa todos los núcleos de CPU disponibles
# Procesa por semanas dentro del rango de fechas
# Genera: subastas_2022.csv

# Opciones CLI:
python multi_scraper.py --start-date 2022-01-01 --end-date 2022-12-31 \
                        --output subastas_2022_completo.csv
```

#### Limpiar y exportar a Excel
```bash
python limpiar_csv_v2.py --input subastas_2023.csv --output subastas_procesado.xlsx
```

#### Cargar en base de datos SQLite
```bash
python upload_to_db.py --input subastas_2023.csv --db subastas.db
```

#### Dashboard de visualización
```bash
streamlit run dashboard.py -- --csv subastas_2023.csv
# O con base de datos:
streamlit run dashboard.py -- --db subastas.db
```

#### Análisis exploratorio
```bash
jupyter notebook Assignment_1.ipynb
# Requiere: subastas_2019-2024.csv
```

</td>
<td width="50%" valign="top">

### 🇬🇧 Usage

#### Basic scraper with limit
```bash
python boescraper.py
# Extracts max 10 auctions (December 2024)
# Output: subastas_diciembre_2024.csv

# CLI options:
python boescraper.py --start-date 2024-11-01 --end-date 2024-11-30 \
                     --max-auctions 20 --output my_auctions.csv
```

#### Scraper v2 (recommended)
```bash
python boescraper_v2.py
# Extracts all auctions found
# Output: subastas_2023.csv

# CLI options:
python boescraper_v2.py --start-date 2024-01-01 --end-date 2024-03-31 \
                        --output auctions_q1_2024.csv
```

#### Parallel scraper (high volume)
```bash
python multi_scraper.py
# Uses all available CPU cores
# Processes week-by-week within the date range
# Output: subastas_2022.csv

# CLI options:
python multi_scraper.py --start-date 2022-01-01 --end-date 2022-12-31 \
                        --output auctions_2022_full.csv
```

#### Clean and export to Excel
```bash
python limpiar_csv_v2.py --input subastas_2023.csv --output subastas_procesado.xlsx
```

#### Upload to SQLite database
```bash
python upload_to_db.py --input subastas_2023.csv --db subastas.db
```

#### Visualization dashboard
```bash
streamlit run dashboard.py -- --csv subastas_2023.csv
# Or with a database:
streamlit run dashboard.py -- --db subastas.db
```

#### Exploratory analysis
```bash
jupyter notebook Assignment_1.ipynb
# Requires: subastas_2019-2024.csv
```

</td>
</tr>
</table>

---

## ⚙️ Configuración · Configuration

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Configuración

Los parámetros se configuran mediante **argumentos de línea de comandos** (argparse). Todos los scripts admiten `--help` para ver las opciones disponibles.

| Parámetro CLI | Script | Descripción |
|---|---|---|
| `--start-date` | Todos | Fecha de inicio del rango (YYYY-MM-DD) |
| `--end-date` | Todos | Fecha de fin del rango (YYYY-MM-DD) |
| `--output` | Todos | Nombre del fichero de salida |
| `--max-auctions` | boescraper.py | Límite máximo de subastas |
| `--no-headless` | Todos | Mostrar la ventana del navegador |
| `--input` | limpiar_csv_v2.py, upload_to_db.py | Fichero CSV de entrada |
| `--db` | upload_to_db.py, dashboard.py | Ruta a la base de datos SQLite |

**Ejemplo:**
```bash
python boescraper_v2.py --start-date 2024-01-01 --end-date 2024-03-31 \
                        --output subastas_q1_2024.csv
```

</td>
<td width="50%" valign="top">

### 🇬🇧 Configuration

Parameters are configured via **command-line arguments** (argparse). All scripts accept `--help` to list available options.

| CLI parameter | Script | Description |
|---|---|---|
| `--start-date` | All | Start date of the range (YYYY-MM-DD) |
| `--end-date` | All | End date of the range (YYYY-MM-DD) |
| `--output` | All | Output file name |
| `--max-auctions` | boescraper.py | Maximum number of auctions |
| `--no-headless` | All | Show the browser window |
| `--input` | limpiar_csv_v2.py, upload_to_db.py | Input CSV file path |
| `--db` | upload_to_db.py, dashboard.py | SQLite database path |

**Example:**
```bash
python boescraper_v2.py --start-date 2024-01-01 --end-date 2024-03-31 \
                        --output auctions_q1_2024.csv
```

</td>
</tr>
</table>

---

## 📂 Salida · Output

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Salida

#### Ficheros CSV generados
| Fichero | Script | Contenido |
|---|---|---|
| `subastas_diciembre_2024.csv` | boescraper.py | Muestra — máx. 10 subastas |
| `subastas_2023.csv` | boescraper_v2.py | Subastas T1 2023 |
| `subastas_2022.csv` | multi_scraper.py | Subastas T1 2022 (paralelo) |
| `subastas_procesado.xlsx` | limpiar_csv_v2.py | Datos limpios en Excel |
| `script_logs.log` | Todos | Registro de ejecución |

#### Columnas principales del CSV

| Campo | Descripción |
|---|---|
| `Número de subasta` | Identificador único |
| `Tipo de subasta` | Tipo / modalidad |
| `Fecha de inicio` / `Fecha de conclusión` | Período de subasta |
| `Valor Subasta` / `Valor Tasación` | Valores monetarios |
| `Puja Mínima` / `Puja Final` | Pujas |
| `Dirección`, `Localidad`, `Provincia` | Ubicación del inmueble |
| `Referencia Catastral` / `IDUFIR` | Identificadores registrales |
| `Cargas` / `Descripción` | Detalle del inmueble |

</td>
<td width="50%" valign="top">

### 🇬🇧 Output

#### Generated CSV files
| File | Script | Contents |
|---|---|---|
| `subastas_diciembre_2024.csv` | boescraper.py | Sample — max 10 auctions |
| `subastas_2023.csv` | boescraper_v2.py | Q1 2023 auctions |
| `subastas_2022.csv` | multi_scraper.py | Q1 2022 auctions (parallel) |
| `subastas_procesado.xlsx` | limpiar_csv_v2.py | Cleaned data in Excel |
| `script_logs.log` | All scripts | Execution log |

#### Main CSV columns

| Field | Description |
|---|---|
| `Número de subasta` | Unique identifier |
| `Tipo de subasta` | Auction type / modality |
| `Fecha de inicio` / `Fecha de conclusión` | Auction period |
| `Valor Subasta` / `Valor Tasación` | Monetary values |
| `Puja Mínima` / `Puja Final` | Bid values |
| `Dirección`, `Localidad`, `Provincia` | Property location |
| `Referencia Catastral` / `IDUFIR` | Registry identifiers |
| `Cargas` / `Descripción` | Property details |

</td>
</tr>
</table>

> **Formato CSV · CSV Format:** Separador `;` · codificación `UTF-8-sig` (UTF-8 con BOM). · Separator `;` · encoding `UTF-8-sig` (UTF-8 with BOM).

---

## 🗂️ Estructura del proyecto · Project Structure

```
BOE-Scraper/
│
├── boescraper.py              # Extractor básico con límite · Basic scraper with limit
├── boescraper_con_limite.py   # Variante del extractor básico · Basic scraper variant
├── boescraper_v2.py           # Extractor mejorado (recomendado) · Improved scraper (recommended)
├── multi_scraper.py           # Extractor paralelo de alto rendimiento · High-performance parallel scraper
├── limpiar_csv_v2.py          # Utilidad de limpieza de datos · Data-cleaning utility
<<<<<<< copilot/create-routing-sheet
├── upload_to_db.py            # Carga CSV en base de datos SQLite · Uploads CSV to SQLite database
├── dashboard.py               # Dashboard de visualización Streamlit · Streamlit visualization dashboard
=======
├── db_upload.py               # Carga de datos a SQLite · SQLite data uploader
├── dashboard.py               # Dashboard de visualización (Streamlit) · Streamlit visualisation dashboard
├── requirements.txt           # Dependencias fijadas · Pinned dependencies
>>>>>>> main
├── Assignment_1.ipynb         # Análisis exploratorio con Jupyter · Exploratory analysis notebook
├── requirements.txt           # Dependencias fijadas · Pinned dependencies
├── tests/
│   └── test_utils.py          # Suite de pruebas (pytest) · Test suite (pytest)
├── .github/
│   └── workflows/
│       └── scraper.yml        # Workflow de GitHub Actions · GitHub Actions workflow
├── script_logs.log            # Log de ejecución (generado automáticamente) · Execution log (auto-generated)
├── tests/                     # Suite de pruebas automáticas · Automated test suite
│   ├── __init__.py
│   └── test_utils.py
├── .github/
│   └── workflows/
│       └── scraper.yml        # Workflow de GitHub Actions · GitHub Actions workflow
├── .gitignore                 # Excluye *.csv y *.log · Excludes *.csv and *.log
└── README.md                  # Este fichero · This file
```

---

## 🤝 Contribuciones · Contributing

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Contribuciones

¡Las contribuciones son bienvenidas! Si encuentras un error o quieres proponer una mejora:

1. **Haz un fork** del repositorio
2. Crea una rama con tu cambio: `git checkout -b feature/mi-mejora`
3. Realiza tus cambios y haz commit: `git commit -m "feat: descripción del cambio"`
4. Sube la rama: `git push origin feature/mi-mejora`
5. Abre un **Pull Request** con una descripción clara

Por favor, respeta el estilo de código existente y documenta los cambios importantes.

</td>
<td width="50%" valign="top">

### 🇬🇧 Contributing

Contributions are welcome! If you find a bug or want to propose an improvement:

1. **Fork** the repository
2. Create a branch for your change: `git checkout -b feature/my-improvement`
3. Make your changes and commit: `git commit -m "feat: description of change"`
4. Push the branch: `git push origin feature/my-improvement`
5. Open a **Pull Request** with a clear description

Please respect the existing code style and document any significant changes.

</td>
</tr>
</table>

---

## 📜 Licencia · License

<table>
<tr>
<td width="50%" valign="top">

### 🇪🇸 Licencia

Este proyecto no incluye un fichero de licencia explícito. Todos los derechos pertenecen al autor, **Diego López Aroca**. Para cualquier uso, distribución o modificación, contacta con el autor.

</td>
<td width="50%" valign="top">

### 🇬🇧 License

This project does not include an explicit license file. All rights are reserved by the author, **Diego López Aroca**. For any use, distribution, or modification, please contact the author.

</td>
</tr>
</table>

---

<div align="center">

Hecho con ❤️ por [Diego López Aroca](https://github.com/DiegoLopezAroca) · Made with ❤️ by [Diego López Aroca](https://github.com/DiegoLopezAroca)

*BOE-Scraper — Automatizando el acceso a datos públicos del mercado inmobiliario español.*  
*BOE-Scraper — Automating access to Spanish real-estate public auction data.*

</div>
