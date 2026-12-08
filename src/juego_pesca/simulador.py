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
        self.ingresos_mes = 0.0
        self.gastos_mes = 0.0
        self.intereses_mes = 0.0
        self.beneficio_mes = 0.0


class SimuladorPesca:
    """
    Contiene las reglas del ecosistema marino y el modelo económico del mercado.
    """

    def __init__(self, nombres_empresas):
        if not nombres_empresas:
            raise ValueError("Debe haber al menos una empresa participante.")

        vistos = set()
        for nombre in nombres_empresas:
            clave = nombre.strip().lower()
            if clave in vistos:
                raise ValueError(f"Nombre de empresa duplicado: '{nombre}'.")
            vistos.add(clave)

        # --- Escalado automático según número de equipos ---
        self.num_empresas = len(nombres_empresas)
        self.escala = self.num_empresas / float(config.EQUIPOS_BASE)

        # --- Parámetros del Ecosistema (escalados) ---
        self.poblacion_peces = config.POBLACION_PECES_INICIAL * self.escala
        self.capacidad_carga = config.CAPACIDAD_CARGA * self.escala
        self.poblacion_minima = config.POBLACION_MINIMA * self.escala
        self.umbral_peligro = config.UMBRAL_PELIGRO_PECES * self.escala
        self.umbral_sostenible = config.UMBRAL_SOSTENIBLE_PECES * self.escala
        self.capturabilidad_efectiva = config.CAPTURABILIDAD / self.escala

        # --- Historiales para Gráficos ---
        self.historial_poblacion = [self.poblacion_peces]
        self.historial_meses_nombres = ["Inicio"]

        # --- Parámetros Económicos ---
        self.presupuesto_inicial = config.PRESUPUESTO_INICIAL
        self.precio_base_barco = config.PRECIO_BASE_BARCO
        self.precio_base_pescado = config.PRECIO_BASE_PESCADO
        self.barcos_totales_ref = config.BARCOS_REF_POR_EQUIPO * self.num_empresas
        self.captura_total_ref = config.CAPTURA_REF_POR_EQUIPO * self.num_empresas

        # --- Variables de Estado de Turnos ---
        self.barcos_totales_mes_anterior = self.barcos_totales_ref
        self.captura_total_mes_anterior = self.captura_total_ref

        # --- Inicialización de Clientes/Empresas ---
        self.empresas = [Alumno(n.strip(), self.presupuesto_inicial) for n in nombres_empresas]

        # --- Configuración Temporal (Meses y Biología) ---
        self.meses = list(config.MESES)
        self.tasa_reproduccion = list(config.TASAS_REPRODUCCION)
        self.demanda_pescado = list(config.DEMANDAS_PESCADO)

        self.mes_idx = 0

    def calcular_precio_barco(self) -> float:
        """
        Calcula el precio de alquiler de barcos según la presión de flota del mes anterior.
        """
        factor_demanda = self.barcos_totales_mes_anterior / float(self.barcos_totales_ref)
        precio = self.precio_base_barco * (0.75 + 0.25 * factor_demanda)
        precio_acotado = min(config.PRECIO_MAXIMO_BARCO, max(config.PRECIO_MINIMO_BARCO, precio))
        return round(precio_acotado, 2)

    def calcular_precio_pescado(self) -> float:
        """
        Determina el precio de venta del pescado según estacionalidad y escasez,
        acotado para evitar distorsiones cuando la captura cae a cero.
        """
        captura_efectiva = max(
            config.RATIO_OFERTA_MIN_CAPTURA * self.captura_total_ref,
            float(self.captura_total_mes_anterior),
        )
        ratio_oferta = float(self.captura_total_ref) / captura_efectiva
        factor_oferta_suavizado = math.pow(ratio_oferta, 0.25)

        precio = self.precio_base_pescado * self.demanda_pescado[self.mes_idx] * factor_oferta_suavizado
        precio_acotado = min(config.PRECIO_MAXIMO_PESCADO, max(config.PRECIO_MINIMO_PESCADO, precio))
        return round(precio_acotado, 2)

    def actualizar_ecosistema(self, captura_total):
        """
        Aplica el crecimiento logístico biológico sobre la población superviviente tras la pesca.
        """
        r = self.tasa_reproduccion[self.mes_idx]
        k = self.capacidad_carga
        p_superviviente = max(0.0, self.poblacion_peces - captura_total)

        # Solo los peces que sobreviven a la pesca se reproducen ese mes
        crecimiento = r * p_superviviente * (1.0 - (p_superviviente / k))
        nueva_poblacion = p_superviviente + crecimiento

        # Límites biológicos de seguridad
        self.poblacion_peces = min(k, max(self.poblacion_minima, nueva_poblacion))

        # Guardar en histórico
        self.historial_poblacion.append(self.poblacion_peces)
        self.historial_meses_nombres.append(self.meses[self.mes_idx][:3])

    def obtener_historial_visible(self):
        """
        Devuelve el histórico que puede ver el jugador sin revelar la población
        del mes en curso antes de tomar decisiones. Al finalizar el año muestra todo.
        """
        if self.mes_idx < len(self.meses):
            return self.historial_meses_nombres[:-1], self.historial_poblacion[:-1]
        return self.historial_meses_nombres, self.historial_poblacion

    def resolver_mes(self, decisiones_barcos):
        """
        Procesa las decisiones financieras y ecológicas de todas las empresas en el mes actual.
        """
        precio_barco = self.calcular_precio_barco()
        precio_pescado = self.calcular_precio_pescado()
        nombre_mes = self.meses[self.mes_idx]

        log = f"\n{'='*15} RESULTADOS: {nombre_mes.upper()} {'='*15}\n"
        log += f"Población revelada ANTES de pescar: {int(self.poblacion_peces):,} peces.\n"

        barcos_totales = sum(decisiones_barcos.values())
        captura_total = 0

        # Fase 1: Captura exponencial (Baranov) con congestión natural de flota
        if barcos_totales > 0:
            fraccion_capturada = 1.0 - math.exp(-self.capturabilidad_efectiva * barcos_totales)
            captura_teorica_total = self.poblacion_peces * fraccion_capturada

            for emp in self.empresas:
                emp.barcos_alquilados = decisiones_barcos[emp.nombre]
                proporcion = emp.barcos_alquilados / float(barcos_totales)
                emp.captura_mes = int(captura_teorica_total * proporcion)
                captura_total += emp.captura_mes
        else:
            for emp in self.empresas:
                emp.barcos_alquilados = 0
                emp.captura_mes = 0

        # Fase 2: Cálculo financiero individual (barcos, coste fijo e intereses de crédito)
        log += (
            f"Total Barcos: {barcos_totales} | Captura Total: {captura_total:,} peces | "
            f"Precio Pescado: {precio_pescado:,.2f} €/ud\n\n"
        )

        for emp in self.empresas:
            ingresos = emp.captura_mes * precio_pescado
            gasto_barcos = emp.barcos_alquilados * precio_barco
            gasto_fijo = config.COSTE_FIJO_MENSUAL

            # Intereses si la empresa requiere usar la línea de crédito para financiar el mes
            saldo_tras_alquiler = emp.dinero - gasto_barcos - gasto_fijo
            deuda_financiada = max(0.0, -saldo_tras_alquiler)
            intereses = round(deuda_financiada * config.TASA_INTERES_CREDITO, 2)

            gastos_totales = gasto_barcos + gasto_fijo + intereses
            beneficio = ingresos - gastos_totales

            emp.ingresos_mes = ingresos
            emp.gastos_mes = gastos_totales
            emp.intereses_mes = intereses
            emp.beneficio_mes = beneficio
            emp.dinero += beneficio

            detalle_intereses = f" (incl. {intereses:,.2f}€ int.)" if intereses > 0 else ""
            log += f"{emp.nombre}: {emp.barcos_alquilados} barcos -> {emp.captura_mes:,} peces.\n"
            log += (
                f"   Gastos: {gastos_totales:,.2f}€{detalle_intereses} | "
                f"Ingresos: {ingresos:,.2f}€ | Beneficio: {beneficio:+,.2f}€\n"
            )

        # Fase 3: Actualización del estado del simulador
        self.actualizar_ecosistema(captura_total)
        self.barcos_totales_mes_anterior = barcos_totales
        self.captura_total_mes_anterior = captura_total

        self.mes_idx += 1
        return log

    def obtener_ranking(self):
        """Devuelve las empresas ordenadas de mayor a menor capital."""
        return sorted(self.empresas, key=lambda x: x.dinero, reverse=True)