"""
Vista e interfaz gráfica de usuario (GUI - Tkinter + Matplotlib/Seaborn)
para el Simulador de Pesca Escolar.
"""

import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

try:
    from . import config
    from .simulador import SimuladorPesca
except ImportError:
    import config
    from simulador import SimuladorPesca

# Configuración de estilo global para seaborn
sns.set_theme(style=config.SEABORN_STYLE)


def _formatear_k(valor: float) -> str:
    """Formatea cifras grandes para etiquetas de leyenda (ej. 250000 -> '250k')."""
    if valor >= 1000:
        return f"{valor / 1000:g}k"
    return str(int(valor))


# =====================================================================
# MÓDULO 2: VISTA E INTERFAZ GRÁFICA DE USUARIO (GUI - TKINTER)
# =====================================================================
class AplicacionGUI:
    """
    Controla la renderización visual y las interacciones de entrada de la simulación.
    """

    def __init__(self, root):
        self.frame_inicio = None
        self.entry_nombres = None
        self.var_perfil = tk.StringVar(value=config.PERFIL_POR_DEFECTO)
        self.panel_superior = None
        self.lbl_info_mercado = None
        self.frame_grafica = None
        self.panel_central = None
        self.btn_confirmar = None
        self.panel_inferior = None
        self.txt_log = None
        self.root = root
        self.root.title(config.TITULO_APP)
        self.root.geometry(config.GEOMETRIA_VENTANA)
        self.root.configure(bg=config.COLOR_FONDO)
        self.root.protocol("WM_DELETE_WINDOW", self.al_cerrar)

        self.simulador = None
        self.filas_empresas = []

        # Atributos para la gráfica matplotlib
        self.fig, self.ax = plt.subplots(figsize=config.GRAFICA_FIGSIZE, dpi=config.GRAFICA_DPI)
        self.canvas_plot = None

        self.crear_pantalla_inicio()

    def al_cerrar(self):
        """Libera la figura de Matplotlib y cierra la aplicación de forma limpia."""
        plt.close(self.fig)
        self.root.destroy()

    # -----------------------------------------------------------------
    # Pantalla 1: Formulario de Registro Inicial
    # -----------------------------------------------------------------
    def crear_pantalla_inicio(self):
        self.frame_inicio = tk.Frame(self.root, bg=config.COLOR_FONDO)
        self.frame_inicio.pack(expand=True)

        tk.Label(
            self.frame_inicio,
            text="SIMULADOR DE ECOSISTEMA PESQUERO",
            font=("Arial", 18, "bold"),
            bg=config.COLOR_FONDO,
            fg="#2980b9",
        ).pack(pady=20)

        tk.Label(
            self.frame_inicio,
            text="Introduce los nombres de las empresas separados por comas:\n(Ejemplo: Equipo 1, Equipo 2, Equipo 3, Equipo 4)",
            bg=config.COLOR_FONDO,
            font=("Arial", 12),
        ).pack(pady=10)

        self.entry_nombres = tk.Entry(self.frame_inicio, width=50, font=("Arial", 12))
        self.entry_nombres.pack(pady=10)

        frame_perfil = tk.Frame(self.frame_inicio, bg=config.COLOR_FONDO)
        frame_perfil.pack(pady=10)

        tk.Label(
            frame_perfil,
            text="Escenario biológico y económico:",
            bg=config.COLOR_FONDO,
            font=("Arial", 11, "bold"),
        ).pack(side="left", padx=8)

        combo_perfil = ttk.Combobox(
            frame_perfil,
            textvariable=self.var_perfil,
            values=list(config.PERFILES_DIFICULTAD.keys()),
            state="readonly",
            width=26,
            font=("Arial", 11),
        )
        combo_perfil.pack(side="left")

        tk.Button(
            self.frame_inicio,
            text="Zarpar (Comenzar)",
            font=("Arial", 12, "bold"),
            bg="#27ae60",
            fg="white",
            command=self.iniciar_juego,
        ).pack(pady=20)

    # -----------------------------------------------------------------
    # Pantalla 2: Panel de Control Principal del Juego
    # -----------------------------------------------------------------
    def crear_pantalla_principal(self):
        # --- Panel Superior: Estado del Mercado y Gráfica ---
        self.panel_superior = tk.Frame(
            self.root,
            bg=config.COLOR_PANEL_SUPERIOR,
            bd=2,
            relief="groove",
        )
        self.panel_superior.pack(fill="x", padx=10, pady=10)

        self.lbl_info_mercado = tk.Label(
            self.panel_superior,
            text="",
            font=("Courier", 10, "bold"),
            justify="left",
            bg=config.COLOR_PANEL_SUPERIOR,
            fg="#2c3e50",
        )
        self.lbl_info_mercado.pack(side="left", padx=15, pady=10)

        self.frame_grafica = tk.Frame(self.panel_superior, bg="white")
        self.frame_grafica.pack(side="right", padx=15, pady=10)

        self.canvas_plot = FigureCanvasTkAgg(self.fig, master=self.frame_grafica)
        self.canvas_plot.get_tk_widget().pack(fill="both", expand=True)

        # --- Panel Central: Tabla Dinámica de Decisiones ---
        self.panel_central = tk.LabelFrame(
            self.root,
            text=(
                f"Flota Pesquera — Escenario: {self.simulador.perfil_nombre} "
                f"(+{self.simulador.recargo_barco_extra * 100:.0f}% coste extra por barco > {config.BARCOS_REF_POR_EQUIPO})"
            ),
            font=("Arial", 11, "bold"),
            padx=10,
            pady=10,
            bg=config.COLOR_PANEL_CENTRAL,
        )
        self.panel_central.pack(fill="x", padx=10, pady=5)

        cabeceras = [
            ("Empresa", 16),
            ("Capital", 16),
            ("Capacidad Flota", 20),
            ("¿Cuántos alquilas?", 18),
        ]
        for col_idx, (texto, ancho) in enumerate(cabeceras):
            tk.Label(
                self.panel_central,
                text=texto,
                font=("Arial", 10, "bold"),
                bg=config.COLOR_PANEL_CENTRAL,
                width=ancho,
            ).grid(row=0, column=col_idx, pady=5)

        for i, emp in enumerate(self.simulador.empresas):
            fila_gui = i + 1
            tk.Label(
                self.panel_central,
                text=emp.nombre,
                font=("Arial", 10, "bold"),
                bg=config.COLOR_PANEL_CENTRAL,
                fg="#2980b9",
            ).grid(row=fila_gui, column=0, pady=5)

            lbl_cap = tk.Label(
                self.panel_central,
                text="",
                font=("Arial", 10, "bold"),
                bg=config.COLOR_PANEL_CENTRAL,
                fg="#27ae60",
            )
            lbl_cap.grid(row=fila_gui, column=1, pady=5)

            lbl_max = tk.Label(
                self.panel_central,
                text="",
                font=("Arial", 10),
                bg=config.COLOR_PANEL_CENTRAL,
                fg="#7f8c8d",
            )
            lbl_max.grid(row=fila_gui, column=2, pady=5)

            var_barcos = tk.StringVar(value="0")
            entry_barcos = tk.Entry(
                self.panel_central,
                textvariable=var_barcos,
                width=15,
                justify="center",
                font=("Arial", 11),
            )
            entry_barcos.grid(row=fila_gui, column=3, pady=5)

            self.filas_empresas.append({
                "empresa": emp,
                "lbl_cap": lbl_cap,
                "lbl_max": lbl_max,
                "var_barcos": var_barcos,
                "entry_barcos": entry_barcos,
            })

        self.btn_confirmar = tk.Button(
            self.panel_central,
            text="PESCAR Y AVANZAR MES",
            bg="#3498db",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.procesar_turno_completo,
        )
        self.btn_confirmar.grid(
            row=len(self.simulador.empresas) + 1,
            column=0,
            columnspan=4,
            pady=15,
        )

        # --- Panel Inferior: Consola de Texto Log / Historial con Scroll ---
        self.panel_inferior = tk.Frame(self.root)
        self.panel_inferior.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar = tk.Scrollbar(self.panel_inferior)
        scrollbar.pack(side="right", fill="y")

        self.txt_log = tk.Text(
            self.panel_inferior,
            state="disabled",
            font=("Courier", 10),
            bg=config.COLOR_CONSOLA_BG,
            fg=config.COLOR_CONSOLA_FG,
            yscrollcommand=scrollbar.set,
        )
        self.txt_log.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.txt_log.yview)

    # -----------------------------------------------------------------
    # Funciones de Dibujo en Tiempo Real (Matplotlib)
    # -----------------------------------------------------------------
    def dibujar_grafica_ecosistema(self):
        """
        Dibuja el histórico confirmado de la población de peces usando matplotlib/seaborn.
        """
        self.ax.clear()

        meses, historial = self.simulador.obtener_historial_visible()
        juego_terminado = self.simulador.mes_idx >= len(self.simulador.meses)

        # Líneas de referencia dinámicas
        self.ax.axhline(
            self.simulador.capacidad_carga,
            color="#2ecc71",
            linestyle="--",
            label=f"Capacidad ({_formatear_k(self.simulador.capacidad_carga)})",
        )
        self.ax.axhline(
            self.simulador.umbral_sostenible,
            color="#f39c12",
            linestyle=":",
            label=f"Sostenible ({_formatear_k(self.simulador.umbral_sostenible)})",
        )
        self.ax.axhline(
            self.simulador.umbral_peligro,
            color="#e74c3c",
            linestyle="--",
            label=f"Peligro/Allee ({_formatear_k(self.simulador.umbral_peligro)})",
        )

        if historial:
            sns.lineplot(
                x=range(len(historial)),
                y=historial,
                marker="o",
                ax=self.ax,
                color="#3498db",
                label="Población",
            )
            self.ax.set_xticks(range(len(historial)))
            self.ax.set_xticklabels(meses, rotation=45, ha="right", fontsize=8)
        else:
            self.ax.set_xlim(0, 1)
            self.ax.set_xticks([])
            self.ax.text(
                0.5,
                self.simulador.capacidad_carga * 0.5,
                "Sin datos confirmados aún\n(Se revelarán al cerrar el primer mes)",
                ha="center",
                va="center",
                fontsize=9,
                color="#7f8c8d",
            )

        titulo = (
            "Histórico Final: Población de Peces"
            if juego_terminado
            else "Población Confirmada (hasta el turno anterior)"
        )
        self.ax.set_title(titulo, fontsize=10, fontweight="bold")
        self.ax.set_ylabel("Nº Peces", fontsize=8)
        self.ax.tick_params(axis="both", which="major", labelsize=8)
        self.ax.legend(fontsize=7, loc="upper left")
        self.ax.set_ylim(0, self.simulador.capacidad_carga * 1.1)

        self.fig.tight_layout()
        self.canvas_plot.draw()

    # =====================================================================
    # MÓDULO 3: CONTROLADOR Y GESTIÓN DE FLUJO (CONTROLADOR)
    # =====================================================================
    def iniciar_juego(self):
        """
        Controlador: Valida la entrada de participantes (no vacía y sin duplicados)
        e inicializa el simulador con el perfil seleccionado.
        """
        nombres = [n.strip() for n in self.entry_nombres.get().split(",") if n.strip()]
        if not nombres:
            messagebox.showerror("Error", "Debes introducir al menos un nombre.")
            return

        vistos = set()
        duplicados = []
        for nombre in nombres:
            clave = nombre.lower()
            if clave in vistos:
                duplicados.append(nombre)
            vistos.add(clave)

        if duplicados:
            messagebox.showerror(
                "Nombres duplicados",
                f"Cada empresa debe tener un nombre único. Repetidos: {', '.join(duplicados)}",
            )
            return

        self.simulador = SimuladorPesca(nombres, perfil=self.var_perfil.get())
        self.frame_inicio.destroy()
        self.crear_pantalla_principal()
        self.actualizar_pantalla()

    def actualizar_pantalla(self):
        """
        Sincroniza el estado del Modelo de datos con la interfaz de usuario en cada turno
        y asegura el refresco final tras cerrar el último mes.
        """
        juego_terminado = self.simulador.mes_idx >= len(self.simulador.meses)

        # 1. Actualizar gráfica siempre (incluyendo el cierre de agosto)
        self.dibujar_grafica_ecosistema()

        # 2. Caso de fin de año
        if juego_terminado:
            pob_final = self.simulador.poblacion_peces
            if pob_final < self.simulador.umbral_peligro:
                estado_eco = "COLAPSADO por sobrepesca"
                mensaje_eco = "El ecosistema ha COLAPSADO por la sobrepesca."
            elif pob_final >= self.simulador.umbral_sostenible:
                estado_eco = "SOSTENIBLE"
                mensaje_eco = "ÉXITO: Habéis mantenido el ecosistema sostenible."
            else:
                estado_eco = "DÉBIL (en riesgo)"
                mensaje_eco = "El ecosistema está muy débil, pero ha sobrevivido."

            info_final = "TEMPORADA FINALIZADA (12 MESES)\n"
            info_final += "------------------------------------\n"
            info_final += f"Escenario:        {self.simulador.perfil_nombre}\n"
            info_final += f"Población final:  {int(pob_final):,} peces\n"
            info_final += f"Estado ecosistema:{estado_eco}\n"
            self.lbl_info_mercado.config(text=info_final)

            for fila in self.filas_empresas:
                emp = fila["empresa"]
                color_cap = "#27ae60" if emp.dinero >= 0 else "#e74c3c"
                fila["lbl_cap"].config(text=f"{emp.dinero:,.2f} €", fg=color_cap)
                fila["lbl_max"].config(text="Fin", fg="#7f8c8d")
                fila["var_barcos"].set("0")
                fila["entry_barcos"].config(state="disabled")

            self.btn_confirmar.config(state="disabled")
            messagebox.showinfo("Fin del Juego", f"¡El año ha terminado!\n{mensaje_eco}")
            return

        # 3. Turno activo
        precio_barco = self.simulador.calcular_precio_barco()
        precio_pescado_est = self.simulador.calcular_precio_pescado()
        mes_actual = self.simulador.meses[self.simulador.mes_idx]
        demanda_idx = self.simulador.demanda_pescado[self.simulador.mes_idx]

        info = f"MES ACTUAL: {mes_actual.upper()} ({self.simulador.mes_idx + 1}/{len(self.simulador.meses)})\n"
        info += "---------------------------------------\n"
        info += f"Alquiler Barco:   {precio_barco:,.2f} €\n"
        info += f"Pescado (est.):   {precio_pescado_est:,.2f} €/ud (dem. x{demanda_idx:.1f})\n"
        info += f"Coste Fijo:       {config.COSTE_FIJO_OPERATIVO:,.0f} € (amarre: {config.COSTE_FIJO_AMARRE:,.0f} €)\n"
        info += f"Línea Crédito:    {config.LIMITE_CREDITO:,.0f} € ({config.TASA_INTERES_CREDITO * 100:.0f}% int.)\n"
        info += "\n* El precio final del pescado varía\n  según la captura total de este mes."

        self.lbl_info_mercado.config(text=info)

        for fila in self.filas_empresas:
            emp = fila["empresa"]
            max_barcos, es_rescate = self.simulador.obtener_max_barcos(emp, precio_barco)
            color_cap = "#27ae60" if emp.dinero >= 0 else "#e74c3c"

            fila["lbl_cap"].config(text=f"{emp.dinero:,.2f} €", fg=color_cap)
            if es_rescate:
                fila["lbl_max"].config(text="Rescate: 0 o 1", fg="#d35400")
            else:
                fila["lbl_max"].config(text=f"Máx: {max_barcos}", fg="#7f8c8d")
            fila["var_barcos"].set("0")

    def procesar_turno_completo(self):
        """
        Controlador: Recolecta las decisiones de barcos, las valida y ejecuta el mes.
        """
        precio_barco = self.simulador.calcular_precio_barco()
        decisiones = {}

        # 1. Validación de entradas considerando sobrecoste de flota y modo rescate
        for fila in self.filas_empresas:
            emp = fila["empresa"]
            try:
                b = int(fila["var_barcos"].get())
                if b < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning(
                    "Error",
                    f"Valor inválido en {emp.nombre}. Usa números enteros positivos o 0.",
                )
                return

            max_barcos, es_rescate = self.simulador.obtener_max_barcos(emp, precio_barco)
            if b > max_barcos:
                if es_rescate:
                    messagebox.showerror(
                        "Modo Rescate Activo",
                        f"{emp.nombre} ha agotado su crédito y solo puede elegir 0 o 1 barco "
                        f"artesanal subvencionado (cede el {config.COMISION_BARCO_RESCATE * 100:.0f}% de ingresos).",
                    )
                else:
                    alquiler, sobrecoste, _ = self.simulador.calcular_coste_flota(b, precio_barco)
                    poder_adquisitivo = emp.dinero + config.LIMITE_CREDITO
                    messagebox.showerror(
                        "Límite de crédito superado",
                        f"¡{emp.nombre} no puede financiar {b} barcos!\n"
                        f"Disponible con crédito: {poder_adquisitivo:,.2f} €\n"
                        f"Coste flota (alquiler + sobrecoste): {alquiler + sobrecoste:,.2f} €\n"
                        f"Máximo permitido este mes: {max_barcos} barcos.",
                    )
                return

            decisiones[emp.nombre] = b

        # 2. Resolver mes en el modelo matemático
        log_resultado = self.simulador.resolver_mes(decisiones)
        self.escribir_log(log_resultado)

        # 3. Mostrar ranking actualizado en consola
        ranking = self.simulador.obtener_ranking()
        log_ranking = "RANKING ACTUAL\n"
        for i, emp in enumerate(ranking):
            log_ranking += f"{i+1}. {emp.nombre}: {emp.dinero:,.2f} €\n"
        self.escribir_log(log_ranking + "\n")

        # 4. Avanzar interfaz al siguiente mes (o cierre de temporada)
        self.actualizar_pantalla()

    def escribir_log(self, texto):
        """
        Escribe texto en la consola inferior de la GUI.
        """
        self.txt_log.config(state="normal")
        self.txt_log.insert(tk.END, texto)
        self.txt_log.see(tk.END)
        self.txt_log.config(state="disabled")