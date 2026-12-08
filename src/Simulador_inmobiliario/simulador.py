"""
Núcleo de simulación del mercado inmobiliario, modelo de empresa constructora
y gestión de persistencia (guardado/carga de partidas).
"""

import json
import math
import random
from datetime import datetime

try:
    from . import config
except ImportError:
    import config

VERSION_ESQUEMA_GUARDADO = 2


def _repartir_enteros_hamilton(total_a_repartir, pesos, topes=None, desplazamiento_empate=0):
    """
    Reparte un entero no negativo proporcionalmente según `pesos` usando
    restos mayores (Hamilton), respetando `topes` opcionales y sin exceder `total_a_repartir`.
    """
    n = len(pesos)
    if n == 0 or total_a_repartir <= 0:
        return [0] * n

    if topes is None:
        topes = [int(math.ceil(max(0.0, p))) for p in pesos]
    else:
        topes = [max(0, int(t)) for t in topes]

    asignacion = [0] * n
    pendiente = min(int(total_a_repartir), sum(topes))
    if pendiente <= 0:
        return asignacion

    while pendiente > 0:
        activos = [
            i for i in range(n)
            if asignacion[i] < topes[i] and pesos[i] > 0
        ]
        if not activos:
            break

        suma_pesos = sum(pesos[i] for i in activos)
        if suma_pesos <= 0:
            break

        restos = []
        repartido_en_ronda = 0

        for i in activos:
            exacta = pendiente * (pesos[i] / suma_pesos)
            capacidad = topes[i] - asignacion[i]
            entero = min(capacidad, int(math.floor(exacta)))
            asignacion[i] += entero
            repartido_en_ronda += entero
            if asignacion[i] < topes[i]:
                clave_empate = (i - desplazamiento_empate) % n
                restos.append((exacta - math.floor(exacta), -clave_empate, i))

        pendiente -= repartido_en_ronda
        if pendiente <= 0 or not restos:
            break

        restos.sort(key=lambda item: (item[0], item[1]), reverse=True)
        asignado_extra = False
        for _, _, idx in restos:
            if pendiente <= 0:
                break
            if asignacion[idx] < topes[idx]:
                asignacion[idx] += 1
                pendiente -= 1
                asignado_extra = True

        if not asignado_extra:
            break

    return asignacion


# =========================================================================
# BLOQUE 1: GESTIÓN DE PERSISTENCIA (SISTEMA DE GUARDADO / CARGA DE PARTIDAS)
# =========================================================================
class GestorPartidas:
    """
    Gestiona la serialización y deserialización del estado del simulador.
    Permite exportar e importar las variables clave de control y las empresas a formato JSON.
    """

    CLAVES_REQUERIDAS = (
        "turno_actual",
        "poder_adquisitivo",
        "ipc_actual",
        "historial_ipc",
        "historial_anios",
        "demanda_insatisfecha_acumulada",
        "impuesto_ricos",
        "pool_eventos",
        "eventos_usados",
        "empresas",
    )

    @staticmethod
    def guardar_partida(simulador, ruta_archivo=None):
        if not ruta_archivo:
            fecha_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
            ruta_archivo = f"partida_guardada_{fecha_hora}.json"

        estado = {
            "version_esquema": VERSION_ESQUEMA_GUARDADO,
            "fecha_guardado": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "presupuesto_inicial": simulador.presupuesto_inicial,
            "año_actual": simulador.ano_actual,
            "turno_actual": simulador.turno_actual,
            "poder_adquisitivo": simulador.poder_adquisitivo,
            "ipc_actual": simulador.ipc_actual,
            "historial_ipc": simulador.historial_ipc,
            "historial_anios": simulador.historial_anios,
            "historial_log": simulador.historial_log,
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

        if not isinstance(estado, dict):
            raise ValueError("El archivo de partida no tiene un formato JSON válido.")

        faltantes = [k for k in GestorPartidas.CLAVES_REQUERIDAS if k not in estado]
        if faltantes:
            raise ValueError(
                f"El archivo de partida está incompleto. Faltan campos: {', '.join(faltantes)}"
            )

        if not estado["empresas"]:
            raise ValueError("El archivo de partida no contiene empresas.")

        if not simulador:
            nombres = [emp_data["nombre"] for emp_data in estado["empresas"]]
            simulador = SimuladorInmobiliario(nombres)

        simulador.presupuesto_inicial = estado.get(
            "presupuesto_inicial", simulador.presupuesto_inicial
        )
        simulador.ano_actual = estado.get(
            "año_actual", estado.get("ano_actual", config.ANIO_INICIAL)
        )
        simulador.turno_actual = int(estado["turno_actual"])
        simulador.poder_adquisitivo = float(estado["poder_adquisitivo"])
        simulador.ipc_actual = float(estado["ipc_actual"])
        simulador.historial_ipc = list(estado["historial_ipc"])
        simulador.historial_anios = list(estado["historial_anios"])
        simulador.historial_log = list(estado.get("historial_log", []))
        simulador.cohortes = list(estado.get("cohortes", simulador.cohortes))
        simulador.costes_base = dict(estado.get("costes_base", simulador.costes_base))
        simulador.costes_actuales = dict(estado.get("costes_actuales", simulador.costes_actuales))
        simulador.demanda_insatisfecha_acumulada = int(estado["demanda_insatisfecha_acumulada"])
        simulador.impuesto_ricos = bool(estado["impuesto_ricos"])
        simulador.pool_eventos = [tuple(ev) for ev in estado["pool_eventos"]]
        simulador.eventos_usados = [tuple(ev) for ev in estado["eventos_usados"]]

        simulador.empresas = []
        for emp_data in estado["empresas"]:
            emp = Constructora(emp_data["nombre"], 0, emp_data["color"])
            emp.from_dict(emp_data)
            simulador.empresas.append(emp)

        if estado.get("evento_anunciado"):
            simulador.evento_anunciado = tuple(estado["evento_anunciado"])
        else:
            simulador.preparar_siguiente_evento()

        simulador.estimar_demanda_y_costes()
        return simulador, estado.get("fecha_guardado", "Desconocida")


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
        self.color = color

        self.const_b = self.const_m = self.const_a = 0
        self.stock_b = self.stock_m = self.stock_a = 0

        self.historial_rentabilidad = [0.0]
        self.historial_dinero = [presupuesto_inicial]
        self.historial_inversion = []
        self.historial_beneficio = []

        self.total_construidas = 0
        self.total_vendidas = 0

        self.prestamo_pendiente = 0.0
        self.interes_acumulado = 0.0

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
        self.dinero = float(data["dinero"])
        self.color = data["color"]
        self.const_b = int(data["const_b"])
        self.const_m = int(data["const_m"])
        self.const_a = int(data["const_a"])
        self.stock_b = int(data["stock_b"])
        self.stock_m = int(data["stock_m"])
        self.stock_a = int(data["stock_a"])
        self.historial_rentabilidad = list(data["historial_rentabilidad"])
        self.historial_dinero = list(data["historial_dinero"])
        self.historial_inversion = list(data["historial_inversion"])
        self.historial_beneficio = list(data["historial_beneficio"])
        self.total_construidas = int(data["total_construidas"])
        self.total_vendidas = int(data["total_vendidas"])
        self.prestamo_pendiente = float(
            data.get("prestamo_pendiente", data.get("préstamo_pendiente", 0.0))
        )
        self.interes_acumulado = float(
            data.get("interes_acumulado", data.get("interés_acumulado", 0.0))
        )
        self.turnos_negativo = int(data.get("turnos_negativo", 0))
        self.quebrada = bool(data.get("quebrada", False))


# =========================================================================
# BLOQUE 3: NÚCLEO DE SIMULACIÓN - MATRIZ DE MERCADO Y DEMOGRAFÍA
# =========================================================================
class SimuladorInmobiliario:
    """
    Motor dinámico macroeconómico de la simulación.
    Calcula la demografía por cohortes de edad, evalúa la demanda neta, actualiza precios
    de mercado, calcula el IPC dinámico y resuelve las transacciones comerciales.
    """

    def __init__(self, nombres_empresas):
        self.presupuesto_inicial = config.PRESUPUESTO_INICIAL
        self.poder_adquisitivo = config.PODER_ADQUISITIVO_INICIAL
        self.ipc_actual = config.IPC_INICIAL
        self.historial_ipc = [self.ipc_actual]
        self.historial_anios = [config.ANIO_INICIAL]
        self.historial_log = []

        self.costes_base = config.COSTES_BASE.copy()
        self.costes_actuales = self.costes_base.copy()

        self.cohortes = list(config.COHORTES_INICIALES)

        colores = config.COLORES_GRAFICA
        self.empresas = [
            Constructora(n, self.presupuesto_inicial, colores[i % len(colores)])
            for i, n in enumerate(nombres_empresas)
        ]

        self.ano_actual = config.ANIO_INICIAL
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
        return self.ano_actual

    @ano_actual.setter
    def ano_actual(self, valor):
        self.ano_actual = valor

    @staticmethod
    def etiquetas_cohortes():
        """Devuelve las etiquetas de los 18 tramos quinquenales de edad."""
        return [f"{i * 5}-{i * 5 + 4}" if i < 17 else "85+" for i in range(18)]

    def preparar_siguiente_evento(self):
        """Determina de forma anticipada el evento del próximo turno (para el banner informativo)."""
        if self.turno_actual == config.TURNO_IMPUESTO_LUJO:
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
        self.historial_anios.append(self.ano_actual)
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
        demanda_estimada = (
                                   jovenes_emancipables + self.demanda_insatisfecha_acumulada
                           ) - casas_liberadas

        factor_inflacion = self.ipc_actual / 100.0
        for cal in self.costes_actuales:
            margen_impuesto = (
                config.RECARGOS_IMPUESTO_LUJO.get(cal, 1.0)
                if self.impuesto_ricos
                else 1.0
            )
            self.costes_actuales[cal] = (
                    self.costes_base[cal] * factor_inflacion * margen_impuesto
            )

        return max(0, int(demanda_estimada)), int(casas_liberadas)

    def calcular_coste_construccion(self, cant_b, cant_m, cant_a, costes_ref=None):
        """Calcula el coste de construcción con recargo por cada bloque de cinco viviendas."""
        cantidades = (cant_b, cant_m, cant_a)
        if any(
                isinstance(cantidad, bool) or not isinstance(cantidad, int) or cantidad < 0
                for cantidad in cantidades
        ):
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

    def calcular_limite_prestamo(self, empresa):
        """Devuelve el préstamo máximo adicional permitido a una empresa (indexado al IPC)."""
        disponible = max(0.0, empresa.dinero)
        base_indexada = config.LIMITE_PRESTAMO_BASE * max(1.0, self.ipc_actual / 100.0)
        return max(
            base_indexada,
            disponible * config.FACTOR_LIMITE_CREDITO,
        )

    def validar_decision_construccion(self, empresa, b, m, a):
        """Valida que la construcción propuesta respete el límite prudencial de crédito."""
        coste = self.calcular_coste_construccion(b, m, a)
        disponible = max(0.0, empresa.dinero)
        faltante = max(0.0, coste - disponible)
        limite_prestamo = self.calcular_limite_prestamo(empresa)
        if faltante > limite_prestamo:
            raise ValueError(
                f"{empresa.nombre} supera el límite de crédito bancario "
                f"(necesita {faltante:,.0f}€ de préstamo y el máximo permitido es "
                f"{limite_prestamo:,.0f}€)."
            )
        return coste, faltante

    def aplicar_decision_construccion(self, empresa, b, m, a):
        """
        Registra las viviendas a construir por una empresa en el turno actual y gestiona
        su financiación (solicitando préstamo automático dentro del límite de crédito).
        """
        coste, faltante = self.validar_decision_construccion(empresa, b, m, a)
        empresa.const_b, empresa.const_m, empresa.const_a = b, m, a

        disponible = max(0.0, empresa.dinero)
        if faltante > 0:
            empresa.dinero -= disponible
            empresa.prestamo_pendiente += faltante
            tasa_interes = 3 * (self.ipc_actual / 100.0) / 100.0
            tasa_interes = max(
                config.TASA_INTERES_MIN, min(config.TASA_INTERES_MAX, tasa_interes)
            )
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

        # Cálculo acotado de ventas por segmento para nunca superar demanda_neta ni oferta
        ratio_ventas_base = min(1.0, demanda_neta / max(1.0, oferta_total))
        mod_baja = min(1.3, 1.0 / max(0.4, self.poder_adquisitivo))
        mod_media = min(1.0, self.poder_adquisitivo * 1.1)
        mod_alta = max(0.05, min(1.0, math.pow(self.poder_adquisitivo, 2.5)))

        deseadas_b = oferta_baja * min(1.0, ratio_ventas_base * mod_baja)
        deseadas_m = oferta_media * min(1.0, ratio_ventas_base * mod_media)
        deseadas_a = oferta_alta * min(1.0, ratio_ventas_base * mod_alta)

        total_deseadas = deseadas_b + deseadas_m + deseadas_a
        if total_deseadas > 0:
            ventas_objetivo_total = min(
                demanda_neta, oferta_total, int(round(total_deseadas))
            )
            ventas_seg_b, ventas_seg_m, ventas_seg_a = _repartir_enteros_hamilton(
                ventas_objetivo_total,
                [deseadas_b, deseadas_m, deseadas_a],
                topes=[oferta_baja, oferta_media, oferta_alta],
                desplazamiento_empate=self.turno_actual,
            )
        else:
            ventas_seg_b = ventas_seg_m = ventas_seg_a = 0

        ofertas_emp_b = [emp.const_b + emp.stock_b for emp in empresas_activas]
        ofertas_emp_m = [emp.const_m + emp.stock_m for emp in empresas_activas]
        ofertas_emp_a = [emp.const_a + emp.stock_a for emp in empresas_activas]

        reparto_b = _repartir_enteros_hamilton(
            ventas_seg_b, ofertas_emp_b, topes=ofertas_emp_b, desplazamiento_empate=self.turno_actual
        )
        reparto_m = _repartir_enteros_hamilton(
            ventas_seg_m, ofertas_emp_m, topes=ofertas_emp_m, desplazamiento_empate=self.turno_actual
        )
        reparto_a = _repartir_enteros_hamilton(
            ventas_seg_a, ofertas_emp_a, topes=ofertas_emp_a, desplazamiento_empate=self.turno_actual
        )

        ventas_totales_mercado = sum(reparto_b) + sum(reparto_m) + sum(reparto_a)

        log = f"--- RESULTADOS AÑO {self.ano_actual} ---\n{log_evento}"
        log += (
            f"Precios de venta: Baja {precio_venta_b:,.0f}€ | "
            f"Media {precio_venta_m:,.0f}€ | Alta {precio_venta_a:,.0f}€\n"
        )
        log += (
            f"Mercado: Demanda {demanda_neta:,} | Oferta {oferta_total:,} | "
            f"Ventas totales {ventas_totales_mercado:,}\n"
        )

        for idx, emp in enumerate(empresas_activas):
            valor_stock_previo = (
                    emp.stock_b * costes_turno["Baja"]
                    + emp.stock_m * costes_turno["Media"]
                    + emp.stock_a * costes_turno["Alta"]
            )

            oferta_emp_b = ofertas_emp_b[idx]
            oferta_emp_m = ofertas_emp_m[idx]
            oferta_emp_a = ofertas_emp_a[idx]

            vendidas_b = reparto_b[idx]
            vendidas_m = reparto_m[idx]
            vendidas_a = reparto_a[idx]
            total_vendidas = vendidas_b + vendidas_m + vendidas_a

            emp.stock_b = oferta_emp_b - vendidas_b
            emp.stock_m = oferta_emp_m - vendidas_m
            emp.stock_a = oferta_emp_a - vendidas_a

            # Mantenimiento coherente con los costes vigentes del mismo turno
            coste_mantenimiento_stock = (
                                                emp.stock_b * costes_turno["Baja"]
                                                + emp.stock_m * costes_turno["Media"]
                                                + emp.stock_a * costes_turno["Alta"]
                                        ) * config.TASA_MANTENIMIENTO_STOCK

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

            # Rentabilidad real: sobre nueva inversión o sobre valor del stock expuesto si no construyó
            base_inversion = gastos if gastos > 0 else valor_stock_previo
            rentabilidad = (beneficio / base_inversion) * 100 if base_inversion > 0 else 0.0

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
                        f"Capital negativo continuado durante {config.TURNOS_NEGATIVO_QUIEBRA} turnos.\n"
                    )
                else:
                    log += (
                        f"⚠️ {emp.nombre} tiene capital negativo ({emp.dinero:,.0f}€). "
                        "¡Peligro de quiebra si continúa el próximo turno!\n"
                    )
            else:
                emp.turnos_negativo = 0

            log_deuda = (
                f" | Préstamo devuelto: {devolucion_principal:,.0f}€ "
                f"(Int: {interes_pagado:,.0f}€)"
                if devolucion_principal > 0
                else ""
            )
            log_mantenimiento = (
                f" | IBI y Mant. Stock: {coste_mantenimiento_stock:,.0f}€"
                if coste_mantenimiento_stock > 0
                else ""
            )
            if not emp.quebrada:
                log += (
                    f"{emp.nombre}: Vendidas {total_vendidas} ({vendidas_b}B/{vendidas_m}M/{vendidas_a}A) | "
                    f"Inversión: {gastos:,.0f}€ | Beneficio: {beneficio:,.0f}€"
                    f"{log_deuda}{log_mantenimiento} | Rentabilidad: {rentabilidad:.1f}%\n"
                )

        self.avanzar_demografia(
            oferta_total, demanda_neta, ventas_totales=ventas_totales_mercado
        )
        self.ano_actual += config.PASO_ANIOS
        self.turno_actual += 1
        self.avanzar_ipc()
        self.preparar_siguiente_evento()
        self.historial_log.append(log)
        return log

    def avanzar_demografia(
            self, oferta_vivienda: int, demanda_vivienda: int, ventas_totales=None
    ) -> None:
        """
        Envejece las cohortes de edad cada 5 años, procesando natalidades y defunciones basadas
        en el bienestar económico (poder adquisitivo y cobertura real de vivienda).
        """
        self.cohortes[14] -= int(self.cohortes[14] * 0.1)
        self.cohortes[15] -= int(self.cohortes[15] * 0.3)
        self.cohortes[16] -= int(self.cohortes[16] * 0.6)
        self.cohortes[17] -= int(self.cohortes[17] * 1.0)
        for i in range(17, 0, -1):
            self.cohortes[i] = self.cohortes[i - 1]

        casas_cubiertas = (
            oferta_vivienda if ventas_totales is None else ventas_totales
        )
        ratio_cobertura = max(
            0.5, min(1.5, casas_cubiertas / max(1.0, demanda_vivienda))
        )
        self.demanda_insatisfecha_acumulada = max(0, demanda_vivienda - casas_cubiertas)

        mujeres_fertiles = sum(self.cohortes[4:8]) / 2
        self.cohortes[0] = int(
            mujeres_fertiles
            * config.TASA_NATALIDAD_BASE
            * self.poder_adquisitivo
            * ratio_cobertura
        )
        self.poder_adquisitivo = max(
            config.PODER_ADQUISITIVO_MIN,
            min(
                config.PODER_ADQUISITIVO_MAX,
                self.poder_adquisitivo
                + random.uniform(-0.15, 0.15)
                + (ratio_cobertura - 1) * 0.1,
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
            lineas.append(f"{i + 1}. {emp.nombre}{estado_str} -> Capital Final: {emp.dinero:,.2f} €")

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
                f"\nEMPRESA: {emp.nombre}{' (QUEBRADA)' if emp.quebrada else ''}",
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