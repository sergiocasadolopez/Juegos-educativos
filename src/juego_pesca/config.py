"""
Configuración general del Simulador de Pesca Escolar.
Centraliza los parámetros del ecosistema, economía, perfiles, calendario e interfaz gráfica.
"""

# =========================================================================
# CONFIGURACIÓN DE INTERFAZ DE USUARIO (GUI)
# =========================================================================
TITULO_APP = "Simulador de Pesca Escolar"
GEOMETRIA_VENTANA = "1080x800"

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

# Efecto Allee (depensación biológica por debajo del umbral de peligro)
FACTOR_UMBRAL_ALLEE = 0.40  # 40% del umbral de peligro -> 8.000 peces base
TASA_DECLIVE_ALLEE_MAX = -0.25

# =========================================================================
# CONFIGURACIÓN ECONÓMICA Y DE MERCADO
# =========================================================================
PRESUPUESTO_INICIAL = 20000.0
COSTE_FIJO_OPERATIVO = 400.0
COSTE_FIJO_AMARRE = 150.0
LIMITE_CREDITO = 5000.0
TASA_INTERES_CREDITO = 0.05

PRECIO_BASE_BARCO = 2500.0
PRECIO_MINIMO_BARCO = 1750.0
PRECIO_MAXIMO_BARCO = 4500.0
RECARGO_BARCO_EXTRA = 0.15  # +15% coste logístico por cada barco que supere BARCOS_REF_POR_EQUIPO

PRECIO_BASE_PESCADO = 7.5
PRECIO_MINIMO_PESCADO = 3.5
PRECIO_MAXIMO_PESCADO = 18.0
ELASTICIDAD_PRECIO_OFERTA = 0.40

# Referencias de equilibrio por equipo (3 barcos/equipo ~ 1.500 peces/equipo)
BARCOS_REF_POR_EQUIPO = 3
CAPTURA_REF_POR_EQUIPO = 1500.0

# Suelo de oferta relativa para evitar precios extremos si nadie pesca
RATIO_OFERTA_MIN_CAPTURA = 0.25

# Barco artesanal subvencionado para evitar bloqueos irreversibles por quiebra
COMISION_BARCO_RESCATE = 0.50

# =========================================================================
# PERFILES DE ESCENARIO / DIFICULTAD
# =========================================================================
PERFIL_POR_DEFECTO = "Equilibrado (Estándar)"

PERFILES_DIFICULTAD = {
    "Fácil (Mar Abundante)": {
        "mult_poblacion": 1.25,
        "mult_reproduccion": 1.20,
        "mult_precio_pescado": 1.10,
        "mult_recargo_flota": 0.75,
    },
    "Equilibrado (Estándar)": {
        "mult_poblacion": 1.00,
        "mult_reproduccion": 1.00,
        "mult_precio_pescado": 1.00,
        "mult_recargo_flota": 1.00,
    },
    "Difícil (Mar Frágil)": {
        "mult_poblacion": 0.80,
        "mult_reproduccion": 0.85,
        "mult_precio_pescado": 0.95,
        "mult_recargo_flota": 1.30,
    },
}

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