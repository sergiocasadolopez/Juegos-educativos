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
        self.uso_rescate_mes = False
        self.captura_mes = 0
        self.ingresos_mes = 0.0
        self.gastos_mes = 0.0
        self.sobrecoste_flota_mes = 0.0
        self.intereses_mes = 0.0
        self.beneficio_mes = 0.0


class SimuladorPesca:
    """
    Contiene las reglas del ecosistema marino y el modelo económico del mercado.
    """

    def __init__(self, nombres_empresas, perfil=config.PERFIL_POR_DEFECTO):
        if not nombres_empresas:
            raise ValueError("Debe haber al menos una empresa participante.")

        vistos = set()
        for nombre in nombres_empresas:
            clave = nombre.strip().lower()
            if clave in vistos:
                raise ValueError(f"Nombre de empresa duplicado: '{nombre}'.")
            vistos.add(clave)

        if perfil not in config.PERFILES_DIFICULTAD:
            raise ValueError(f"Perfil de dificultad no reconocido: '{perfil}'.")

        self.perfil_nombre = perfil
        self.perfil = config.PERFILES_DIFICULTAD[perfil]

        # --- Escalado automático según número de equipos ---
        self.num_empresas = len(nombres_empresas)
        self.escala = self.num_empresas / float(config.EQUIPOS_BASE)

        # --- Parámetros del Ecosistema (escalados + perfil) ---
        self.capacidad_carga = config.CAPACIDAD_CARGA * self.escala
        self.poblacion_peces = min(
            self.capacidad_carga,
            config.POBLACION_PECES_INICIAL * self.escala * self.perfil["mult_poblacion"],
        )
        self.poblacion_minima = config.POBLACION_MINIMA * self.escala
        self.umbral_peligro = config.UMBRAL_PELIGRO_PECES * self.escala
        self.umbral_colapso_allee = self.umbral_peligro * config.FACTOR_UMBRAL_ALLEE
        self.umbral_sostenible = config.UMBRAL_SOSTENIBLE_PECES * self.escala
        self.capturabilidad_efectiva = config.CAPTURABILIDAD / self.escala

        # --- Historiales para Gráficos ---
        self.historial_poblacion = [self.poblacion_peces]
        self.historial_meses_nombres = ["Inicio"]

        # --- Parámetros Económicos ---
        self.presupuesto_inicial = config.PRESUPUESTO_INICIAL
        self.precio_base_barco = config.PRECIO_BASE_BARCO
        self.precio_base_pescado = config.PRECIO_BASE_PESCADO * self.perfil["mult_precio_pescado"]
        self.recargo_barco_extra = config.RECARGO_BARCO_EXTRA * self.perfil["mult_recargo_flota"]
        self.barcos_totales_ref = config.BARCOS_REF_POR_EQUIPO * self.num_empresas
        self.captura_total_ref = config.CAPTURA_REF_POR_EQUIPO * self.num_empresas

        # --- Variables de Estado de Turnos ---
        self.barcos_totales_mes_anterior = self.barcos_totales_ref
        self.captura_total_mes_anterior = self.captura_total_ref

        # --- Inicialización de Clientes/Empresas ---
        self.empresas = [Alumno(n.strip(), self.presupuesto_inicial) for n in nombres_empresas]

        # --- Configuración Temporal (Meses y Biología) ---
        self.meses = list(config.MESES)
        self.tasa_reproduccion = [
            r * self.perfil["mult_reproduccion"] for r in config.TASAS_REPRODUCCION
        ]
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

    def calcular_precio_pescado_para_captura(self, captura_referencia: float) -> float:
        """
        Calcula el precio de equilibrio del pescado en el mes actual dada una captura total.
        """
        captura_efectiva = max(
            config.RATIO_OFERTA_MIN_CAPTURA * self.captura_total_ref,
            float(captura_referencia),
        )
        ratio_oferta = float(self.captura_total_ref) / captura_efectiva
        factor_oferta = math.pow(ratio_oferta, config.ELASTICIDAD_PRECIO_OFERTA)

        precio = self.precio_base_pescado * self.demanda_pescado[self.mes_idx] * factor_oferta
        precio_acotado = min(config.PRECIO_MAXIMO_PESCADO, max(config.PRECIO_MINIMO_PESCADO, precio))
        return round(precio_acotado, 2)

    def calcular_precio_pescado(self) -> float:
        """
        Precio orientativo previo al turno (basado en la oferta del mes anterior).
        El precio real se liquida con la captura total efectiva del mes en curso.
        """
        return self.calcular_precio_pescado_para_captura(self.captura_total_mes_anterior)

    def calcular_coste_flota(self, num_barcos: int, precio_barco: float, es_rescate: bool = False):
        """
        Desglosa el coste de alquiler, sobrecoste logístico progresivo y coste fijo mensual.
        Devuelve (alquiler_base, sobrecoste_extra, coste_fijo).
        """
        if num_barcos <= 0:
            return 0.0, 0.0, config.COSTE_FIJO_AMARRE

        if es_rescate and num_barcos == 1:
            return 0.0, 0.0, config.COSTE_FIJO_AMARRE

        alquiler_base = num_barcos * precio_barco
        barcos_extra = max(0, num_barcos - config.BARCOS_REF_POR_EQUIPO)
        sobrecoste_extra = round(barcos_extra * precio_barco * self.recargo_barco_extra, 2)
        return alquiler_base, sobrecoste_extra, config.COSTE_FIJO_OPERATIVO

    def obtener_max_barcos(self, empresa: Alumno, precio_barco: float):
        """
        Calcula el máximo de barcos financiables teniendo en cuenta el sobrecoste de flota
        y el límite de crédito. Si no puede financiar 1 barco, activa el modo rescate (1 barco).
        Devuelve (max_barcos, es_rescate).
        """
        poder_adquisitivo = empresa.dinero + config.LIMITE_CREDITO
        max_b = 0

        while True:
            siguiente = max_b + 1
            alquiler, sobrecoste, _ = self.calcular_coste_flota(siguiente, precio_barco, es_rescate=False)
            if alquiler + sobrecoste <= poder_adquisitivo:
                max_b = siguiente
            else:
                break

        if max_b == 0:
            return 1, True
        return max_b, False

    def actualizar_ecosistema(self, captura_total):
        """
        Aplica el modelo logístico sobre el stock superviviente incorporando el efecto Allee
        (depensación biológica cuando la población cae por debajo del umbral de peligro).
        Devuelve (crecimiento_neto, factor_allee).
        """
        r = self.tasa_reproduccion[self.mes_idx]
        k = self.capacidad_carga
        p_superviviente = max(0.0, self.poblacion_peces - captura_total)

        if p_superviviente >= self.umbral_peligro:
            factor_allee = 1.0
        else:
            rango = max(1.0, self.umbral_peligro - self.umbral_colapso_allee)
            factor_allee = (p_superviviente - self.umbral_colapso_allee) / rango
            factor_allee = max(config.TASA_DECLIVE_ALLEE_MAX, factor_allee)

        crecimiento_base = r * p_superviviente * (1.0 - (p_superviviente / k))
        crecimiento = crecimiento_base * factor_allee
        nueva_poblacion = p_superviviente + crecimiento

        # Límites biológicos de seguridad
        self.poblacion_peces = min(k, max(self.poblacion_minima, nueva_poblacion))

        # Guardar en histórico
        self.historial_poblacion.append(self.poblacion_peces)
        self.historial_meses_nombres.append(self.meses[self.mes_idx][:3])

        return crecimiento, factor_allee

    def obtener_historial_visible(self):
        """
        Devuelve el histórico visible sin revelar la población del mes en curso antes de decidir.
        Al finalizar los 12 meses devuelve la serie completa.
        """
        if self.mes_idx < len(self.meses):
            return self.historial_meses_nombres[:-1], self.historial_poblacion[:-1]
        return self.historial_meses_nombres, self.historial_poblacion

    def resolver_mes(self, decisiones_barcos):
        """
        Procesa las decisiones financieras y ecológicas de todas las empresas en el mes actual.
        """
        precio_barco = self.calcular_precio_barco()
        precio_pescado_estimado = self.calcular_precio_pescado()
        nombre_mes = self.meses[self.mes_idx]
        poblacion_inicial_mes = self.poblacion_peces

        log = f"\n{'='*15} RESULTADOS: {nombre_mes.upper()} {'='*15}\n"
        log += f"Población ANTES de pescar: {int(poblacion_inicial_mes):,} peces.\n"

        barcos_totales = sum(decisiones_barcos.values())
        captura_total = 0

        # Fase 1: Captura exponencial (Baranov) con congestión natural de flota
        if barcos_totales > 0:
            fraccion_capturada = 1.0 - math.exp(-self.capturabilidad_efectiva * barcos_totales)
            captura_teorica_total = poblacion_inicial_mes * fraccion_capturada

            for emp in self.empresas:
                emp.barcos_alquilados = decisiones_barcos[emp.nombre]
                proporcion = emp.barcos_alquilados / float(barcos_totales)
                emp.captura_mes = int(captura_teorica_total * proporcion)
                captura_total += emp.captura_mes
        else:
            for emp in self.empresas:
                emp.barcos_alquilados = 0
                emp.captura_mes = 0

        # Fase 2: Liquidación real del precio de mercado (choque de oferta inmediato)
        precio_pescado_real = self.calcular_precio_pescado_para_captura(captura_total)

        log += (
            f"Total Barcos: {barcos_totales} | Captura Total: {captura_total:,} peces\n"
            f"Precio Pescado Real: {precio_pescado_real:,.2f} €/ud "
            f"(estimado previo: {precio_pescado_estimado:,.2f} €/ud)\n\n"
        )

        # Fase 3: Liquidación financiera individual
        for emp in self.empresas:
            _, es_rescate = self.obtener_max_barcos(emp, precio_barco)
            uso_rescate = es_rescate and emp.barcos_alquilados == 1
            emp.uso_rescate_mes = uso_rescate

            alquiler, sobrecoste, gasto_fijo = self.calcular_coste_flota(
                emp.barcos_alquilados,
                precio_barco,
                es_rescate=uso_rescate,
            )

            ingresos_brutos = emp.captura_mes * precio_pescado_real
            if uso_rescate:
                ingresos = round(ingresos_brutos * (1.0 - config.COMISION_BARCO_RESCATE), 2)
            else:
                ingresos = round(ingresos_brutos, 2)

            saldo_tras_alquiler = emp.dinero - alquiler - sobrecoste - gasto_fijo
            deuda_financiada = max(0.0, -saldo_tras_alquiler)
            intereses = round(deuda_financiada * config.TASA_INTERES_CREDITO, 2)

            gastos_totales = alquiler + sobrecoste + gasto_fijo + intereses
            beneficio = ingresos - gastos_totales

            emp.ingresos_mes = ingresos
            emp.sobrecoste_flota_mes = sobrecoste
            emp.gastos_mes = gastos_totales
            emp.intereses_mes = intereses
            emp.beneficio_mes = beneficio
            emp.dinero += beneficio

            etiquetas = []
            if uso_rescate:
                etiquetas.append("barco rescate -50% ing.")
            if sobrecoste > 0:
                etiquetas.append(f"sobrecoste flota: {sobrecoste:,.2f}€")
            if intereses > 0:
                etiquetas.append(f"int.: {intereses:,.2f}€")
            nota = f" ({', '.join(etiquetas)})" if etiquetas else ""

            log += f"{emp.nombre}: {emp.barcos_alquilados} barcos -> {emp.captura_mes:,} peces.\n"
            log += (
                f"   Gastos: {gastos_totales:,.2f}€{nota} | "
                f"Ingresos: {ingresos:,.2f}€ | Beneficio: {beneficio:+,.2f}€\n"
            )

        # Fase 4: Actualización biológica y reporte ecológico del mes
        crecimiento, factor_allee = self.actualizar_ecosistema(captura_total)
        balance_bio = crecimiento - captura_total

        log += (
            f"\nBalance biológico: Crecimiento natural {crecimiento:+,.0f} peces | "
            f"Variación neta {balance_bio:+,.0f} peces.\n"
        )
        if factor_allee < 1.0:
            if factor_allee < 0:
                log += "ALERTA ECOLÓGICA (Efecto Allee): Stock en colapso crítico; la población decrece de forma natural.\n"
            else:
                log += (
                    f"AVISO ECOLÓGICO (Efecto Allee): Stock en zona de peligro; "
                    f"reproducción reducida al {factor_allee * 100:.0f}%.\n"
                )

        self.barcos_totales_mes_anterior = barcos_totales
        self.captura_total_mes_anterior = captura_total
        self.mes_idx += 1
        return log

    def obtener_ranking(self):
        """Devuelve las empresas ordenadas de mayor a menor capital."""
        return sorted(self.empresas, key=lambda x: x.dinero, reverse=True)