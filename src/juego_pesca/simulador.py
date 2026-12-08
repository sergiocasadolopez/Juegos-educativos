"""
Modelo de datos y lógica de simulación del ecosistema marino y mercado pesquero.
"""

import math

try:
    from . import config
except ImportError:
    import config


# =====================================================================
# MÓDULO 1: MODELO DE DATOS Y LÓGICA DEL SISTEMA (BACKEND)
# =====================================================================
class Alumno:
    """
    Representa a una empresa pesquera gestionada por un alumno o equipo.
    """

    def __init__(self, nombre, presupuesto_inicial):
        self.nombre = nombre
        self.dinero = presupuesto_inicial
        self.barcos_alquilados = 0
        self.captura_mes = 0
        self.beneficio_mes = 0


class SimuladorPesca:
    """
    Contiene las reglas del ecosistema marino y el modelo económico del mercado.
    """

    def __init__(self, nombres_empresas):
        # --- Parámetros del Ecosistema ---
        self.poblacion_peces = config.POBLACION_PECES_INICIAL
        self.capacidad_carga = config.CAPACIDAD_CARGA
        self.capturabilidad = config.CAPTURABILIDAD

        # --- Historiales para Gráficos ---
        self.historial_poblacion = [self.poblacion_peces]
        self.historial_meses_nombres = ["Inicio"]

        # --- Parámetros Económicos ---
        self.presupuesto_inicial = config.PRESUPUESTO_INICIAL
        self.precio_base_barco = config.PRECIO_BASE_BARCO
        self.precio_base_pescado = config.PRECIO_BASE_PESCADO

        # --- Variables de Estado de Turnos ---
        self.barcos_totales_mes_anterior = config.BARCOS_TOTALES_REF
        self.captura_total_mes_anterior = config.CAPTURA_TOTAL_REF

        # --- Inicialización de Clientes/Empresas ---
        self.empresas = [Alumno(n, self.presupuesto_inicial) for n in nombres_empresas]

        # --- Configuración Temporal (Meses y Biología) ---
        self.meses = list(config.MESES)
        self.tasa_reproduccion = list(config.TASAS_REPRODUCCION)
        self.demanda_pescado = list(config.DEMANDAS_PESCADO)

        self.mes_idx = 0

    def calcular_precio_barco(self):
        """
        Calcula el precio de alquiler de barcos para el mes actual basándose en la oferta/demanda.
        """
        factor_demanda = self.barcos_totales_mes_anterior / float(config.BARCOS_TOTALES_REF)
        precio = self.precio_base_barco * (0.90 + 0.10 * factor_demanda)
        return max(config.PRECIO_MINIMO_BARCO, round(precio, 2))

    def calcular_precio_pescado(self) -> float:
        """
        Determina el precio de venta del pescado según la estacionalidad y la escasez del recurso.
        """
        ratio_oferta = float(config.CAPTURA_TOTAL_REF) / max(1.0, self.captura_total_mes_anterior)
        factor_oferta_suavizado = math.pow(ratio_oferta, 0.2)
        precio = self.precio_base_pescado * self.demanda_pescado[self.mes_idx] * factor_oferta_suavizado
        return max(config.PRECIO_MINIMO_PESCADO, round(precio, 2))

    def actualizar_ecosistema(self, captura_total):
        """
        Aplica el modelo de crecimiento logístico biológico restando las capturas totales del mes.
        """
        r = self.tasa_reproduccion[self.mes_idx]
        p = self.poblacion_peces
        k = self.capacidad_carga

        # Ecuación de crecimiento logístico: r * P * (1 - P/K)
        crecimiento = r * p * (1 - (p / k))
        self.poblacion_peces = p + crecimiento - captura_total

        # Límites biológicos de seguridad
        if self.poblacion_peces < config.POBLACION_MINIMA:
            self.poblacion_peces = config.POBLACION_MINIMA
        if self.poblacion_peces > self.capacidad_carga:
            self.poblacion_peces = self.capacidad_carga

        # Guardar en histórico
        self.historial_poblacion.append(self.poblacion_peces)
        self.historial_meses_nombres.append(self.meses[self.mes_idx][:3])

    def resolver_mes(self, decisiones_barcos):
        """
        Procesa las decisiones financieras y ecológicas de todas las empresas en el mes actual.
        """
        precio_barco = self.calcular_precio_barco()
        precio_pescado = self.calcular_precio_pescado()
        nombre_mes = self.meses[self.mes_idx]

        # Inicio de la bitácora de resultados
        log = f"\n{'='*15} RESULTADOS: {nombre_mes.upper()} {'='*15}\n"
        log += f"Población revelada ANTES de pescar: {int(self.poblacion_peces)} peces.\n"

        barcos_totales = sum(decisiones_barcos.values())
        captura_total = 0

        # Fase 1: Cálculo de capturas estimadas por empresa
        for emp in self.empresas:
            emp.barcos_alquilados = decisiones_barcos[emp.nombre]
            emp.captura_mes = int(emp.barcos_alquilados * self.capturabilidad * self.poblacion_peces)
            captura_total += emp.captura_mes

        # Fase 2: Ajuste de sobrepesca extrema (si capturan más de lo que existe)
        if captura_total > self.poblacion_peces:
            factor_ajuste = self.poblacion_peces / captura_total
            captura_total = 0
            for emp in self.empresas:
                emp.captura_mes = int(emp.captura_mes * factor_ajuste)
                captura_total += emp.captura_mes

        # Fase 3: Cálculo financiero individual y generación de logs
        log += f"Total Barcos: {barcos_totales} | Captura Total: {captura_total} peces\n\n"

        for emp in self.empresas:
            ingresos = emp.captura_mes * precio_pescado
            gastos = emp.barcos_alquilados * precio_barco
            beneficio = ingresos - gastos
            emp.beneficio_mes = beneficio
            emp.dinero += beneficio

            log += f"{emp.nombre}: Pescó {emp.captura_mes} uds.\n"
            log += f"   Gastos: {gastos:,.2f}€ | Ingresos: {ingresos:,.2f}€ | Beneficio: {beneficio:,.2f}€\n"

        # Fase 4: Actualización del estado del simulador
        self.actualizar_ecosistema(captura_total)
        self.barcos_totales_mes_anterior = barcos_totales
        self.captura_total_mes_anterior = captura_total

        self.mes_idx += 1
        return log

    def obtener_ranking(self):
        """Devuelve las empresas ordenadas de mayor a menor capital."""
        return sorted(self.empresas, key=lambda x: x.dinero, reverse=True)
