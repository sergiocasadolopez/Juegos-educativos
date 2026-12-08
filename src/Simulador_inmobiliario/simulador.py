"""
Núcleo de simulación del mercado inmobiliario, modelo de empresa constructora
y gestión de persistencia (guardado/carga de partidas).
"""

from datetime import datetime
import json
import math
import random

try:
    from . import config
except ImportError:
    import config


# =========================================================================
# BLOQUE 1: GESTIÓN DE PERSISTENCIA (SISTEMA DE GUARDADO / CARGA DE PARTIDAS)
# =========================================================================
class GestorPartidas:
    """
    Esta clase estática gestiona la serialización y deserialización del estado del simulador.
    Permite exportar e importar las variables clave de control y las empresas a un formato JSON.
    """

    @staticmethod
    def guardar_partida(simulador, ruta_archivo=None):
        # Genera un nombre de archivo por defecto con marca de tiempo si no se especifica
        if not ruta_archivo:
            fecha_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
            ruta_archivo = f"partida_guardada_{fecha_hora}.json"

        # Estructura de datos que consolida el estado actual de la simulación
        estado = {
            "fecha_guardado": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "presupuesto_inicial": simulador.presupuesto_inicial,
            "año_actual": simulador.año_actual,
            "turno_actual": simulador.turno_actual,
            "poder_adquisitivo": simulador.poder_adquisitivo,
            "ipc_actual": simulador.ipc_actual,
            "historial_ipc": simulador.historial_ipc,
            "historial_anios": simulador.historial_anios,
            "cohortes": simulador.cohortes,
            "costes_base": simulador.costes_base,
            "costes_actuales": simulador.costes_actuales,
            "demanda_insatisfecha_acumulada": simulador.demanda_insatisfecha_acumulada,
            "impuesto_ricos": simulador.impuesto_ricos,
            "pool_eventos": [list(ev) for ev in simulador.pool_eventos],
            "eventos_usados": [list(ev) for ev in simulador.eventos_usados],
            "evento_anunciado": (
                list(simulador.evento_anunciado) if simulador.evento_anunciado else None
            ),
            "empresas": [emp.to_dict() for emp in simulador.empresas],
        }

        with open(ruta_archivo, "w", encoding="utf-8") as f:
            json.dump(estado, f, indent=4, ensure_ascii=False)
        return ruta_archivo

    @staticmethod
    def cargar_partida(ruta_archivo, simulador=None):
        with open(ruta_archivo, "r", encoding="utf-8") as f:
            estado = json.load(f)

        # Si no se provee un simulador inicializado, se crea uno nuevo con los nombres del archivo
        if not simulador:
            nombres = [emp_data["nombre"] for emp_data in estado["empresas"]]
            simulador = SimuladorInmobiliario(nombres)

        # Restauración de variables macroeconómicas globales
        simulador.presupuesto_inicial = estado.get(
            "presupuesto_inicial", simulador.presupuesto_inicial
        )
        simulador.año_actual = estado.get("año_actual", estado.get("ano_actual", config.ANIO_INICIAL))
        simulador.turno_actual = estado["turno_actual"]
        simulador.poder_adquisitivo = estado["poder_adquisitivo"]
        simulador.ipc_actual = estado["ipc_actual"]
        simulador.historial_ipc = estado["historial_ipc"]
        simulador.historial_anios = estado["historial_anios"]
        simulador.cohortes = estado.get("cohortes", simulador.cohortes)
        simulador.costes_base = estado.get("costes_base", simulador.costes_base)
        simulador.costes_actuales = estado.get("costes_actuales", simulador.costes_actuales)
        simulador.demanda_insatisfecha_acumulada = estado["demanda_insatisfecha_acumulada"]
        simulador.impuesto_ricos = estado["impuesto_ricos"]
        simulador.pool_eventos = [tuple(ev) for ev in estado["pool_eventos"]]
        simulador.eventos_usados = [tuple(ev) for ev in estado["eventos_usados"]]

        # Reconstrucción de la lista de empresas y sus balances particulares
        simulador.empresas = []
        for emp_data in estado["empresas"]:
            emp = Constructora(emp_data["nombre"], 0, emp_data["color"])
            emp.from_dict(emp_data)
            simulador.empresas.append(emp)

        if estado.get("evento_anunciado"):
            simulador.evento_anunciado = tuple(estado["evento_anunciado"])
        else:
            simulador.preparar_siguiente_evento()
        return simulador, estado["fecha_guardado"]


# =========================================================================
# BLOQUE 2: MODELO DE DATOS - EMPRESA CONSTRUCTORA (ENTIDAD INDIVIDUAL)
# =========================================================================
class Constructora:
    """
    Representa a cada una de las promotoras del juego.
    Mantiene el control de finanzas, propiedades en construcción, stock remanente
    (que genera costes de IBI y mantenimiento), préstamos bancarios activos,
    quiebra e históricos para el análisis gráfico.
    """

    def __init__(self, nombre, presupuesto_inicial, color):
        self.nombre = nombre
        self.dinero = presupuesto_inicial
        self.color = color  # Color de trazo asignado para las gráficas

        # Viviendas en fase de construcción durante el turno actual
        self.const_b = self.const_m = self.const_a = 0

        # Inventario (Stock) remanente de turnos anteriores que genera costes de IBI y mantenimiento
        self.stock_b = self.stock_m = self.stock_a = 0

        # Almacenes para la generación de reportes e históricos gráficos
        self.historial_rentabilidad = [0.0]
        self.historial_dinero = [presupuesto_inicial]
        self.historial_inversion = []
        self.historial_beneficio = []

        # Estadísticas globales consolidadas
        self.total_construidas = 0
        self.total_vendidas = 0

        # Financiación bancaria externa por descubierto de caja
        self.prestamo_pendiente = 0.0
        self.interes_acumulado = 0.0

        # Control estricto de insolvencia
        self.turnos_negativo = 0
        self.quebrada = False

    def to_dict(self):
        """Serializa el estado financiero y operativo de la empresa."""
        return {
            "nombre": self.nombre,
            "dinero": self.dinero,
            "color": self.color,
            "const_b": self.const_b,
            "const_m": self.const_m,
            "const_a": self.const_a,
            "stock_b": self.stock_b,
            "stock_m": self.stock_m,
            "stock_a": self.stock_a,
            "historial_rentabilidad": self.historial_rentabilidad,
            "historial_dinero": self.historial_dinero,
            "historial_inversion": self.historial_inversion,
            "historial_beneficio": self.historial_beneficio,
            "total_construidas": self.total_construidas,
            "total_vendidas": self.total_vendidas,
            "prestamo_pendiente": self.prestamo_pendiente,
            "interes_acumulado": self.interes_acumulado,
            "turnos_negativo": self.turnos_negativo,
            "quebrada": self.quebrada,
        }

    def from_dict(self, data):
        """Reconstruye el estado de la empresa a partir del diccionario de carga."""
        self.nombre = data["nombre"]
        self.dinero = data["dinero"]
        self.color = data["color"]
        self.const_b = data["const_b"]
        self.const_m = data["const_m"]
        self.const_a = data["const_a"]
        self.stock_b = data["stock_b"]
        self.stock_m = data["stock_m"]
        self.stock_a = data["stock_a"]
        self.historial_rentabilidad = data["historial_rentabilidad"]
        self.historial_dinero = data["historial_dinero"]
        self.historial_inversion = data["historial_inversion"]
        self.historial_beneficio = data["historial_beneficio"]
        self.total_construidas = data["total_construidas"]
        self.total_vendidas = data["total_vendidas"]
        self.prestamo_pendiente = data.get("prestamo_pendiente", data.get("préstamo_pendiente", 0.0))
        self.interes_acumulado = data.get("interes_acumulado", data.get("interés_acumulado", 0.0))
        self.turnos_negativo = data.get("turnos_negativo", 0)
        self.quebrada = data.get("quebrada", False)


# =========================================================================
# BLOQUE 3: NÚCLEO DE SIMULACIÓN - MATRIZ DE MERCADO Y DEMOGRAFÍA
# =========================================================================
class SimuladorInmobiliario:
    """
    Contiene el motor dinámico macroeconómico de la simulación.
    Calcula la demografía de cohortes de edad, evalúa la demanda neta, actualiza precios
    de mercado, calcula el IPC dinámico y resuelve la distribución de transacciones comerciales.
    """

    def __init__(self, nombres_empresas):
        self.presupuesto_inicial = config.PRESUPUESTO_INICIAL
        self.poder_adquisitivo = config.PODER_ADQUISITIVO_INICIAL
        self.ipc_actual = config.IPC_INICIAL
        self.historial_ipc = [self.ipc_actual]
        self.historial_anios = [config.ANIO_INICIAL]

        self.costes_base = config.COSTES_BASE.copy()
        self.costes_actuales = self.costes_base.copy()

        self.cohortes = list(config.COHORTES_INICIALES)

        colores = config.COLORES_GRAFICA
        self.empresas = [
            Constructora(n, self.presupuesto_inicial, colores[i % len(colores)])
            for i, n in enumerate(nombres_empresas)
        ]

        self.año_actual = config.ANIO_INICIAL
        self.turno_actual = 0
        self.demanda_insatisfecha_acumulada = 0
        self.impuesto_ricos = False

        self.pool_eventos = list(config.POOL_EVENTOS_BASE)
        random.shuffle(self.pool_eventos)
        self.eventos_usados = []

        self.evento_anunciado = None
        self.preparar_siguiente_evento()
        self.estimar_demanda_y_costes()

    @property
    def ano_actual(self):
        """Alias sin tilde para mantener compatibilidad con partidas y clientes antiguos."""
        return self.año_actual

    @ano_actual.setter
    def ano_actual(self, valor):
        self.año_actual = valor

    @staticmethod
    def etiquetas_cohortes():
        """Devuelve las etiquetas de los 18 tramos quinquenales de edad."""
        return [f"{i * 5}-{i * 5 + 4}" if i < 17 else "85+" for i in range(18)]

    def preparar_siguiente_evento(self):
        """Determina de forma anticipada el evento del próximo turno (para el banner informativo)."""
        if self.turno_actual == config.TURNO_IMPUESTO_LUJO:
            # Evento forzado fijo en la mitad de la partida para añadir tensión regulatoria
            self.evento_anunciado = config.EVENTO_IMPUESTO_LUJO
        elif self.pool_eventos:
            nombre_ev, d_pa, d_ipc = self.pool_eventos[0]
            self.evento_anunciado = (nombre_ev, d_pa, d_ipc, False)
        else:
            self.evento_anunciado = config.EVENTO_ESTABILIDAD

    def avanzar_ipc(self):
        """Actualiza el IPC mediante una fluctuación aleatoria para reflejar inflación/deflación."""
        variacion_porcentual = random.uniform(config.IPC_VARIACION_MIN, config.IPC_VARIACION_MAX)
        self.ipc_actual = max(
            config.IPC_MINIMO, self.ipc_actual * (1 + variacion_porcentual)
        )
        self.historial_anios.append(self.año_actual)
        self.historial_ipc.append(self.ipc_actual)

    def estimar_demanda_y_costes(self):
        """
        Aplica el modelo demográfico: calcula cuántos jóvenes se independizan frente a las casas
        liberadas por defunción, y ajusta los costes unitarios de construcción según inflación.
        """
        jovenes_emancipables = (self.cohortes[5] * 0.8) / 2
        muertes_estimadas = (
            self.cohortes[14] * 0.1
            + self.cohortes[15] * 0.3
            + self.cohortes[16] * 0.6
            + self.cohortes[17] * 1.0
        )
        casas_liberadas = muertes_estimadas / 2
        demanda_estimada = (jovenes_emancipables + self.demanda_insatisfecha_acumulada) - casas_liberadas

        # Ajuste de costes de producción basado en el índice de inflación
        factor_inflacion = self.ipc_actual / 100.0
        for cal in self.costes_actuales:
            margen_impuesto = 1.0
            # Si el impuesto de ricos está activo, se añade un sobrecoste diferencial por calidad
            if self.impuesto_ricos:
                margen_impuesto = config.RECARGOS_IMPUESTO_LUJO.get(cal, 1.0)
            self.costes_actuales[cal] = self.costes_base[cal] * factor_inflacion * margen_impuesto

        return max(0, int(demanda_estimada)), int(casas_liberadas)

    def calcular_coste_construccion(self, cant_b, cant_m, cant_a, costes_ref=None):
        """Calcula el coste de construcción con recargo por cada bloque de cinco viviendas."""
        cantidades = (cant_b, cant_m, cant_a)
        if any(not isinstance(cantidad, int) or cantidad < 0 for cantidad in cantidades):
            raise ValueError("Las cantidades de viviendas deben ser enteros no negativos.")
        costes_ref = self.costes_actuales if costes_ref is None else costes_ref
        total_unidades = sum(cantidades)
        factor_coste_variable = 1.0 + (
            total_unidades // config.TAMANO_BLOQUE_CONSTRUCCION
        ) * config.RECARGO_CONSTRUCCION_POR_BLOQUE
        coste_base = (
            cant_b * costes_ref["Baja"]
            + cant_m * costes_ref["Media"]
            + cant_a * costes_ref["Alta"]
        )
        return coste_base * factor_coste_variable

    def aplicar_decision_construccion(self, empresa, b, m, a):
        """
        Registra las viviendas a construir por una empresa en el turno actual y gestiona
        su financiación (solicitando préstamo automático si el coste supera su liquidez).
        """
        coste = self.calcular_coste_construccion(b, m, a)
        empresa.const_b, empresa.const_m, empresa.const_a = b, m, a

        # Solo se financia el coste que excede la caja positiva disponible.
        disponible = max(0.0, empresa.dinero)
        if coste > disponible:
            faltante = coste - disponible
            empresa.dinero -= disponible
            empresa.prestamo_pendiente += faltante
            tasa_interes = 3 * (self.ipc_actual / 100.0) / 100.0
            tasa_interes = max(config.TASA_INTERES_MIN, min(config.TASA_INTERES_MAX, tasa_interes))
            empresa.interes_acumulado += faltante * tasa_interes
        else:
            empresa.dinero -= coste
        return coste

    def resolver_mercado(self):
        """Resuelve el evento, los precios y las ventas del turno actual."""
        demanda_neta, _ = self.estimar_demanda_y_costes()
        costes_turno = self.costes_actuales.copy()

        empresas_activas = [emp for emp in self.empresas if not emp.quebrada]
        oferta_baja = sum(emp.const_b + emp.stock_b for emp in empresas_activas)
        oferta_media = sum(emp.const_m + emp.stock_m for emp in empresas_activas)
        oferta_alta = sum(emp.const_a + emp.stock_a for emp in empresas_activas)
        oferta_total = oferta_baja + oferta_media + oferta_alta

        nombre_ev, d_pa, d_ipc, es_impuesto = self.evento_anunciado
        if es_impuesto:
            self.impuesto_ricos = True
            log_evento = (
                "🔴 IMPACTO: Impuesto de lujo aprobado. A partir del próximo turno los costes "
                "subirán permanentemente: +5% Baja, +7% Media, +10% Alta\n"
            )
        else:
            if self.pool_eventos:
                self.pool_eventos.pop(0)
            self.poder_adquisitivo = max(
                config.PODER_ADQUISITIVO_MIN,
                min(config.PODER_ADQUISITIVO_MAX, self.poder_adquisitivo + d_pa),
            )
            self.ipc_actual = max(config.IPC_MINIMO, self.ipc_actual + d_ipc)
            log_evento = (
                f"📢 RESOLUCIÓN EVENTO: {nombre_ev} "
                f"(Poder Adq: {d_pa:+.2f} | IPC: {d_ipc:+.1f} pts)\n"
            )
            self.eventos_usados.append((nombre_ev, d_pa, d_ipc))

        ratio_mercado = demanda_neta / max(1.0, oferta_total)
        factor_escasez = math.pow(ratio_mercado, 0.4) if oferta_total > 0 else 1.0
        atractivo_baja = 1.3 - self.poder_adquisitivo * 0.3
        atractivo_media = 0.5 + self.poder_adquisitivo * 0.5
        atractivo_alta = math.pow(self.poder_adquisitivo, 2)

        precio_venta_b = max(
            costes_turno["Baja"] * 0.4,
            costes_turno["Baja"] * 1.3 * factor_escasez * atractivo_baja,
        )
        precio_venta_m = max(
            costes_turno["Media"] * 0.4,
            costes_turno["Media"] * 1.4 * factor_escasez * atractivo_media,
        )
        precio_venta_a = max(
            costes_turno["Alta"] * 0.4,
            costes_turno["Alta"] * 1.5 * factor_escasez * atractivo_alta,
        )

        ratio_ventas_base = min(1.0, demanda_neta / max(1.0, oferta_total))
        mod_baja = min(1.3, 1.0 / max(0.4, self.poder_adquisitivo))
        mod_media = min(1.0, self.poder_adquisitivo * 1.1)
        mod_alta = max(0.05, min(1.0, math.pow(self.poder_adquisitivo, 2.5)))
        ratio_baja = min(1.0, ratio_ventas_base * mod_baja)
        ratio_media = min(1.0, ratio_ventas_base * mod_media)
        ratio_alta = min(1.0, ratio_ventas_base * mod_alta)

        log = f"--- RESULTADOS AÑO {self.año_actual} ---\n{log_evento}"
        log += (
            f"Precios de venta: Baja {precio_venta_b:,.0f}€ | "
            f"Media {precio_venta_m:,.0f}€ | Alta {precio_venta_a:,.0f}€\n"
        )
        factor_inflacion = self.ipc_actual / 100.0

        for emp in self.empresas:
            if emp.quebrada:
                continue

            oferta_emp_b = emp.const_b + emp.stock_b
            oferta_emp_m = emp.const_m + emp.stock_m
            oferta_emp_a = emp.const_a + emp.stock_a
            vendidas_b = int(oferta_emp_b * ratio_baja)
            vendidas_m = int(oferta_emp_m * ratio_media)
            vendidas_a = int(oferta_emp_a * ratio_alta)
            total_vendidas = vendidas_b + vendidas_m + vendidas_a
            emp.stock_b = oferta_emp_b - vendidas_b
            emp.stock_m = oferta_emp_m - vendidas_m
            emp.stock_a = oferta_emp_a - vendidas_a

            coste_mantenimiento_stock = (
                emp.stock_b * self.costes_base["Baja"]
                + emp.stock_m * self.costes_base["Media"]
                + emp.stock_a * self.costes_base["Alta"]
            ) * config.TASA_MANTENIMIENTO_STOCK * factor_inflacion
            ingresos = (
                vendidas_b * precio_venta_b
                + vendidas_m * precio_venta_m
                + vendidas_a * precio_venta_a
            )
            total_construidas_turno = emp.const_b + emp.const_m + emp.const_a
            gastos = self.calcular_coste_construccion(
                emp.const_b, emp.const_m, emp.const_a, costes_turno
            )

            devolucion_principal = emp.prestamo_pendiente
            interes_pagado = emp.interes_acumulado
            if devolucion_principal > 0 or interes_pagado > 0:
                emp.dinero -= devolucion_principal + interes_pagado
                emp.prestamo_pendiente = 0.0
                emp.interes_acumulado = 0.0

            beneficio = ingresos - gastos - interes_pagado - coste_mantenimiento_stock
            emp.dinero += ingresos - coste_mantenimiento_stock
            emp.const_b = emp.const_m = emp.const_a = 0

            rentabilidad = (beneficio / gastos) * 100 if gastos > 0 else (
                100.0 if beneficio > 0 else 0.0
            )
            emp.historial_rentabilidad.append(rentabilidad)
            emp.historial_dinero.append(emp.dinero)
            emp.historial_inversion.append(gastos)
            emp.historial_beneficio.append(beneficio)
            emp.total_construidas += total_construidas_turno
            emp.total_vendidas += total_vendidas

            if emp.dinero < 0:
                emp.turnos_negativo += 1
                if emp.turnos_negativo >= config.TURNOS_NEGATIVO_QUIEBRA:
                    emp.quebrada = True
                    log += (
                        f"💥 ¡LA EMPRESA {emp.nombre} HA QUEBRADO! "
                        "Capital negativo continuado durante 2 turnos.\n"
                    )
                else:
                    log += (
                        f"⚠️ {emp.nombre} tiene capital negativo. "
                        "¡Peligro de quiebra si continúa el próximo turno!\n"
                    )
            else:
                emp.turnos_negativo = 0

            log_deuda = (
                f" | Préstamo devuelto: {devolucion_principal:,.0f}€ "
                f"(Int: {interes_pagado:,.0f}€)"
                if devolucion_principal > 0 else ""
            )
            log_mantenimiento = (
                f" | IBI y Mant. Stock: {coste_mantenimiento_stock:,.0f}€"
                if coste_mantenimiento_stock > 0 else ""
            )
            if not emp.quebrada:
                log += (
                    f"{emp.nombre}: Inversión: {gastos:,.0f}€ | "
                    f"Beneficio: {beneficio:,.0f}€{log_deuda}{log_mantenimiento} | "
                    f"Rentabilidad: {rentabilidad:.1f}%\n"
                )

        self.avanzar_demografia(oferta_total, demanda_neta)
        self.año_actual += config.PASO_ANIOS
        self.turno_actual += 1
        self.avanzar_ipc()
        self.preparar_siguiente_evento()
        return log

    def avanzar_demografia(self, oferta_vivienda: int, demanda_vivienda: int) -> None:
        """
        Envejece las cohortes de edad cada 5 años, procesando natalidades y defunciones basadas
        en el bienestar económico (poder adquisitivo y cobertura de vivienda).
        """
        self.cohortes[14] -= int(self.cohortes[14] * 0.1)
        self.cohortes[15] -= int(self.cohortes[15] * 0.3)
        self.cohortes[16] -= int(self.cohortes[16] * 0.6)
        self.cohortes[17] -= int(self.cohortes[17] * 1.0)
        for i in range(17, 0, -1):
            self.cohortes[i] = self.cohortes[i - 1]

        ratio_cobertura = max(0.5, min(1.5, oferta_vivienda / max(1.0, demanda_vivienda)))
        self.demanda_insatisfecha_acumulada = (
            demanda_vivienda - oferta_vivienda if demanda_vivienda > oferta_vivienda else 0
        )
        mujeres_fertiles = sum(self.cohortes[4:8]) / 2
        # La natalidad (primer índice del vector demográfico) es influenciada por la macroeconomía
        self.cohortes[0] = int(mujeres_fertiles * 0.9 * self.poder_adquisitivo * ratio_cobertura)
        self.poder_adquisitivo = max(
            config.PODER_ADQUISITIVO_MIN,
            min(
                config.PODER_ADQUISITIVO_MAX,
                self.poder_adquisitivo + random.uniform(-0.15, 0.15) + (ratio_cobertura - 1) * 0.1,
            ),
        )

    def obtener_ranking(self):
        """Devuelve las empresas ordenadas por solvencia y capital final."""
        return sorted(self.empresas, key=lambda x: (x.quebrada, -x.dinero))

    def generar_informe_texto(self):
        """Genera el contenido del informe académico pormenorizado en texto plano."""
        lineas = [
            "=" * 60,
            " INFORME ACADÉMICO: SIMULADOR MACROECONÓMICO INMOBILIARIO",
            "=" * 60,
            "",
            "--- RANKING FINAL DE EMPRESAS ---",
        ]

        ranking = self.obtener_ranking()
        for i, emp in enumerate(ranking):
            estado_str = " (QUEBRADA)" if emp.quebrada else ""
            lineas.append(f"{i+1}. {emp.nombre}{estado_str} -> Capital Final: {emp.dinero:,.2f} €")

        lineas.extend([
            "",
            "=" * 60,
            " DESGLOSE DETALLADO POR EMPRESA",
            "=" * 60,
        ])

        for emp in ranking:
            rent_media = sum(emp.historial_rentabilidad[1:]) / max(
                1, len(emp.historial_rentabilidad) - 1
            )
            stock = emp.stock_b + emp.stock_m + emp.stock_a

            lineas.extend([
                f"\n᎒ EMPRESA: {emp.nombre}{' (QUEBRADA)' if emp.quebrada else ''}",
                "-" * 40,
                f"Capital Inicial:      {self.presupuesto_inicial:,.2f} €",
                f"Capital Final:        {emp.dinero:,.2f} €",
                f"Rentabilidad Promedio: {rent_media:.2f} %",
                f"Viviendas Construidas: {emp.total_construidas}",
                f"Viviendas Vendidas:    {emp.total_vendidas}",
                f"Stock Atrapado (Pérdidas de IBI y Mantenimiento): {stock} viviendas",
                "",
                "  HISTÓRICO POR QUINQUENIO:",
            ])

            for t in range(len(emp.historial_inversion)):
                anio = config.ANIO_INICIAL + (t * config.PASO_ANIOS)
                inv = emp.historial_inversion[t]
                ben = emp.historial_beneficio[t]
                rent = emp.historial_rentabilidad[t + 1]
                lineas.append(
                    f"  Año {anio} | Inversión: {inv:,.0f}€ | Beneficio Neto: {ben:,.0f}€ | Rentabilidad: {rent:.1f}%"
                )

        return "\n".join(lineas) + "\n"
