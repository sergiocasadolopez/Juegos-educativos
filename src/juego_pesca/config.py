"""
Configuración general del Simulador de Pesca Escolar.
Centraliza los parámetros del ecosistema, economía, calendario e interfaz gráfica.
"""

# =========================================================================
# CONFIGURACIÓN DE INTERFAZ DE USUARIO (GUI)
# =========================================================================
TITULO_APP = "Simulador de Pesca Escolar"
GEOMETRIA_VENTANA = "1050x780"

COLOR_FONDO = "#f4f6f9"
COLOR_PANEL_SUPERIOR = "#ecf0f1"
COLOR_PANEL_CENTRAL = "#ffffff"
COLOR_CONSOLA_BG = "#2c3e50"
COLOR_CONSOLA_FG = "#ecf0f1"

SEABORN_STYLE = "whitegrid"
GRAFICA_FIGSIZE = (6, 3)
GRAFICA_DPI = 100

# =========================================================================
# CONFIGURACIÓN DEL ECOSISTEMA (VALORES BASE PARA EQUIPOS_BASE)
# =========================================================================
EQUIPOS_BASE = 4

POBLACION_PECES_INICIAL = 100000.0
CAPACIDAD_CARGA = 250000.0
CAPTURABILIDAD = 0.005
POBLACION_MINIMA = 100.0

UMBRAL_PELIGRO_PECES = 20000.0
UMBRAL_SOSTENIBLE_PECES = 80000.0

# =========================================================================
# CONFIGURACIÓN ECONÓMICA Y DE MERCADO
# =========================================================================
PRESUPUESTO_INICIAL = 20000.0
COSTE_FIJO_MENSUAL = 400.0
LIMITE_CREDITO = 5000.0
TASA_INTERES_CREDITO = 0.05

PRECIO_BASE_BARCO = 2500.0
PRECIO_MINIMO_BARCO = 1750.0
PRECIO_MAXIMO_BARCO = 4500.0

PRECIO_BASE_PESCADO = 7.5
PRECIO_MINIMO_PESCADO = 3.5
PRECIO_MAXIMO_PESCADO = 18.0

# Referencias de equilibrio por equipo (3 barcos/equipo ~ 1.500 peces/equipo)
BARCOS_REF_POR_EQUIPO = 3
CAPTURA_REF_POR_EQUIPO = 1500.0

# Suelo de oferta relativa para evitar precios extremos si nadie pesca
RATIO_OFERTA_MIN_CAPTURA = 0.25

# =========================================================================
# CONFIGURACIÓN TEMPORAL Y ESTACIONAL
# =========================================================================
MESES = [
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
]

# Factores biológicos estacionales (tasas de reproducción)
TASAS_REPRODUCCION = [0.10, 0.08, 0.05, 0.05, 0.05, 0.08, 0.20, 0.30, 0.25, 0.15, 0.10, 0.10]

# Factores de demanda del mercado estacionales
DEMANDAS_PESCADO = [1.0, 0.9, 0.9, 1.5, 0.8, 0.8, 1.0, 1.1, 1.0, 1.2, 1.3, 1.2]