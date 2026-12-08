"""
Configuración general del Simulador de Mercado Inmobiliario Avanzado.
Centraliza los parámetros macroeconómicos, demográficos, de mercado y de interfaz.
"""

# =========================================================================
# CONFIGURACIÓN DE INTERFAZ DE USUARIO (GUI)
# =========================================================================
TITULO_APP = "Simulador Mercado Inmobiliario Avanzado"
GEOMETRIA_VENTANA = "1480x960"
GEOMETRIA_MINIMA_VENTANA = "1200x800"

COLOR_FONDO = "#f4f6f9"
COLOR_PANEL_SUPERIOR = "#ecf0f1"
COLOR_PANEL_CENTRAL = "#ffffff"
COLOR_CONSOLA_BG = "#2d3436"
COLOR_CONSOLA_FG = "#dfe6e9"

VENTANA_IPC_TITULO = "Evolución del IPC"
VENTANA_IPC_GEOMETRIA = "780x380+820+25"
CANVAS_IPC_ANCHO = 740
CANVAS_IPC_ALTO = 340

VENTANA_RENTABILIDAD_TITULO = "Análisis de Rentabilidad Neta"
VENTANA_RENTABILIDAD_GEOMETRIA = "780x360+820+445"
CANVAS_RENTABILIDAD_ANCHO = 740
CANVAS_RENTABILIDAD_ALTO = 320

VENTANA_PIRAMIDE_TITULO = "Pirámide Demográfica"
VENTANA_PIRAMIDE_GEOMETRIA = "780x620+320+160"
CANVAS_PIRAMIDE_ANCHO = 740
CANVAS_PIRAMIDE_ALTO = 580

VENTANA_TEMPORIZADOR_TITULO = "Temporizador de Decisión"
VENTANA_TEMPORIZADOR_GEOMETRIA = "660x480+60+420"
TEMPORIZADOR_SEGUNDOS_INICIALES = 180

COLORES_GRAFICA = [
    "#e74c3c",
    "#2980b9",
    "#27ae60",
    "#8e44ad",
    "#f39c12",
    "#d35400",
    "#16a085",
    "#c0392b",
    "#2c3e50",
    "#1abc9c",
    "#7f8c8d",
    "#e84393",
]

# =========================================================================
# CONFIGURACIÓN DE SIMULACIÓN MACROECONÓMICA Y TEMPORAL
# =========================================================================
PRESUPUESTO_INICIAL = 5000000.0
PODER_ADQUISITIVO_INICIAL = 1.0
PODER_ADQUISITIVO_MIN = 0.6
PODER_ADQUISITIVO_MAX = 1.5

IPC_INICIAL = 100.0
IPC_MINIMO = 30.0
IPC_VARIACION_MIN = -0.05
IPC_VARIACION_MAX = 0.20

ANIO_INICIAL = 2025
PASO_ANIOS = 5
MAX_TURNOS = 20
TURNO_IMPUESTO_LUJO = 9

# Costes de construcción estandarizados por tipo de calidad
COSTES_BASE = {
    "Baja": 60000,
    "Media": 120000,
    "Alta": 250000,
}

# Sobrecoste diferencial permanente si se activa el impuesto de lujo
RECARGOS_IMPUESTO_LUJO = {
    "Baja": 1.05,
    "Media": 1.07,
    "Alta": 1.10,
}

# Parámetros financieros y de stock
TASA_MANTENIMIENTO_STOCK = 0.05
RECARGO_CONSTRUCCION_POR_BLOQUE = 0.015
TAMANO_BLOQUE_CONSTRUCCION = 5
TASA_INTERES_MIN = 0.02
TASA_INTERES_MAX = 0.05
TURNOS_NEGATIVO_QUIEBRA = 2

# Límite prudencial de financiación externa por turno (evita apalancamiento infinito)
LIMITE_PRESTAMO_BASE = PRESUPUESTO_INICIAL
FACTOR_LIMITE_CREDITO = 2.0

# Parámetros demográficos
# Tasa de reemplazo en equilibrio (4 tramos fértiles * 0.50 = 2.0 nacimientos por mujer con PA=1.0 y cobertura=1.0).
# Evita tanto la explosión demográfica (0.90) como el colapso poblacional en ciclos largos.
TASA_NATALIDAD_BASE = 0.50

# Cohortes demográficas iniciales estructuradas por tramos de 5 años
COHORTES_INICIALES = [
    2500, 2600, 2800, 3000, 3200, 3500,
    3400, 3200, 3000, 2800, 2500, 2200,
    1800, 1400, 1000, 600, 300, 100,
]

# Pool de eventos macroeconómicos aleatorios: (nombre, delta_poder_adq, delta_ipc)
# Incluye 19 eventos distintos para cubrir junto al Impuesto de Lujo los 20 turnos.
POOL_EVENTOS_BASE = [
    ("Crisis Financiera Global", -0.20, 15.0),
    ("Boom Demográfico Regional", 0.15, 5.0),
    ("Incentivos Fiscales de Vivienda", 0.10, -5.0),
    ("Huelga General de la Construcción", -0.05, 20.0),
    ("Regulación de Alquileres", -0.15, -10.0),
    ("Apertura de Gran Centro Tecnológico", 0.25, 10.0),
    ("Subvenciones a Jóvenes Emprendedores", 0.05, 5.0),
    ("Inversión de Fondos Extranjeros", 0.15, 12.0),
    ("Periodo de Estabilidad de Precios", 0.00, -8.0),
    ("Auge del Turismo e Inversión Vacacional", 0.10, 8.0),
    ("Encarecimiento de Materias Primas", -0.05, 18.0),
    ("Bajada de Tipos Hipotecarios", 0.15, 4.0),
    ("Recorte del Gasto Público en Infraestructuras", -0.10, -6.0),
    ("Expansión del Transporte Metropolitano", 0.12, 6.0),
    ("Crisis Energética Internacional", -0.15, 16.0),
    ("Plan Estatal de Rehabilitación Urbana", 0.08, 3.0),
    ("Fuga de Talento y Desaceleración Laboral", -0.12, -5.0),
    ("Reforma Fiscal Pro-Inversión", 0.10, -4.0),
    ("Saturación Logística en Suministros", -0.05, 12.0),
]

EVENTO_IMPUESTO_LUJO = (
    "🔴 PRIMICIA: Proyecto de Impuesto de Lujo "
    "(Subirá permanentemente los costes a partir del próximo turno)",
    0.0,
    0.0,
    True,
)
EVENTO_ESTABILIDAD = ("Estabilidad de Mercado", 0.0, 0.0, False)