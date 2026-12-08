"""
Vista e interfaz gráfica de usuario (GUI - Tkinter + Matplotlib/Seaborn)
para el Simulador de Pesca Escolar.
"""

import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns

try:
    from . import config
    from .simulador import SimuladorPesca
except ImportError:
    import config
    from simulador import SimuladorPesca

# Configuración de estilo global para seaborn
sns.set_theme(style=config.SEABORN_STYLE)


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

        self.simulador = None
        self.filas_empresas = []

        # Atributos para la gráfica matplotlib
        self.fig, self.ax = plt.subplots(figsize=config.GRAFICA_FIGSIZE, dpi=config.GRAFICA_DPI)
        self.canvas_plot = None

        self.crear_pantalla_inicio()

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
            text="Introduce los nombres de las empresas separados por comas:\n(Ejemplo: Equipo 1, Equipo 2, Equipo 3)",
            bg=config.COLOR_FONDO,
            font=("Arial", 12),
        ).pack(pady=10)

        self.entry_nombres = tk.Entry(self.frame_inicio, width=50, font=("Arial", 12))
        self.entry_nombres.pack(pady=10)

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

        # Textos informativos de precios del mercado
        self.lbl_info_mercado = tk.Label(
            self.panel_superior,
            text="",
            font=("Courier", 12, "bold"),
            justify="left",
            bg=config.COLOR_PANEL_SUPERIOR,
            fg="#2c3e50",
        )
        self.lbl_info_mercado.pack(side="left", padx=15, pady=10)

        # Contenedor para el gráfico de matplotlib
        self.frame_grafica = tk.Frame(self.panel_superior, bg="white")
        self.frame_grafica.pack(side="right", padx=15, pady=10)

        self.canvas_plot = FigureCanvasTkAgg(self.fig, master=self.frame_grafica)
        self.canvas_plot.get_tk_widget().pack(fill="both", expand=True)

        # --- Panel Central: Tabla Dinámica de Decisiones ---
        self.panel_central = tk.LabelFrame(
            self.root,
            text="Flota Pesquera (Completar todos a la vez)",
            font=("Arial", 12, "bold"),
            padx=10,
            pady=10,
            bg=config.COLOR_PANEL_CENTRAL,
        )
        self.panel_central.pack(fill="x", padx=10, pady=5)

        # Cabeceras de tabla
        cabeceras = [
            ("Empresa", 15),
            ("Capital", 15),
            ("Barcos Máximos", 15),
            ("¿Cuántos alquilas?", 20),
        ]
        for col_idx, (texto, ancho) in enumerate(cabeceras):
            tk.Label(
                self.panel_central,
                text=texto,
                font=("Arial", 10, "bold"),
                bg=config.COLOR_PANEL_CENTRAL,
                width=ancho,
            ).grid(row=0, column=col_idx, pady=5)

        # Filas adaptativas según el número de empresas participantes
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
            tk.Entry(
                self.panel_central,
                textvariable=var_barcos,
                width=15,
                justify="center",
                font=("Arial", 11),
            ).grid(row=fila_gui, column=3, pady=5)

            self.filas_empresas.append({
                "empresa": emp,
                "lbl_cap": lbl_cap,
                "lbl_max": lbl_max,
                "var_barcos": var_barcos,
            })

        # Botón para ejecutar transacciones y pasar el turno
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

        # --- Panel Inferior: Consola de Texto Log / Historial ---
        self.panel_inferior = tk.Frame(self.root)
        self.panel_inferior.pack(fill="both", expand=True, padx=10, pady=10)

        self.txt_log = tk.Text(
            self.panel_inferior,
            state="disabled",
            font=("Courier", 10),
            bg=config.COLOR_CONSOLA_BG,
            fg=config.COLOR_CONSOLA_FG,
        )
        self.txt_log.pack(fill="both", expand=True)

    # -----------------------------------------------------------------
    # Funciones de Dibujo en Tiempo Real (Matplotlib)
    # -----------------------------------------------------------------
    def dibujar_grafica_ecosistema(self):
        """
        Dibuja el histórico dinámico de la población de peces usando matplotlib/seaborn embebido.
        """
        self.ax.clear()

        historial = self.simulador.historial_poblacion
        meses = self.simulador.historial_meses_nombres

        # Graficar población
        sns.lineplot(
            x=range(len(historial)),
            y=historial,
            marker="o",
            ax=self.ax,
            color="#3498db",
            label="Población",
        )

        # Líneas de referencia
        self.ax.axhline(
            self.simulador.capacidad_carga,
            color="#2ecc71",
            linestyle="--",
            label="Límite (250k)",
        )
        self.ax.axhline(
            config.UMBRAL_PELIGRO_PECES,
            color="#e74c3c",
            linestyle="--",
            label="Peligro (20k)",
        )

        # Configurar ejes y título
        self.ax.set_title("Histórico Población de Peces", fontsize=10, fontweight="bold")
        self.ax.set_xticks(range(len(historial)))
        self.ax.set_xticklabels(meses, rotation=45, ha="right", fontsize=8)
        self.ax.set_ylabel("Nº Peces", fontsize=8)
        self.ax.tick_params(axis="both", which="major", labelsize=8)
        self.ax.legend(fontsize=8, loc="upper left")
        self.ax.set_ylim(0, self.simulador.capacidad_carga + 20000)

        self.fig.tight_layout()
        self.canvas_plot.draw()

    # =====================================================================
    # MÓDULO 3: CONTROLADOR Y GESTIÓN DE FLUJO (CONTROLADOR)
    # =====================================================================
    def iniciar_juego(self):
        """
        Controlador: Valida la entrada de participantes e inicializa el simulador principal.
        """
        nombres = [n.strip() for n in self.entry_nombres.get().split(",") if n.strip()]
        if not nombres:
            messagebox.showerror("Error", "Debes introducir al menos un nombre.")
            return

        self.simulador = SimuladorPesca(nombres)
        self.frame_inicio.destroy()
        self.crear_pantalla_principal()
        self.actualizar_pantalla()

    def actualizar_pantalla(self):
        """
        Sincroniza el estado del Modelo de datos con la interfaz de usuario en cada nuevo mes.
        """
        # Verificación de fin del año de pesca (12 meses transcurridos)
        if self.simulador.mes_idx >= len(self.simulador.meses):
            mensaje = "¡El año ha terminado!\n"
            pob_final = self.simulador.poblacion_peces
            if pob_final < config.UMBRAL_PELIGRO_PECES:
                mensaje += "El ecosistema ha COLAPSADO por la sobrepesca."
            elif pob_final > config.UMBRAL_SOSTENIBLE_PECES:
                mensaje += "ÉXITO: Habéis mantenido el ecosistema sostenible."
            else:
                mensaje += "El ecosistema está muy débil, pero ha sobrevivido."

            messagebox.showinfo("Fin del Juego", mensaje)
            self.btn_confirmar.config(state="disabled")
            return

        precio_barco = self.simulador.calcular_precio_barco()
        precio_pescado = self.simulador.calcular_precio_pescado()
        mes_actual = self.simulador.meses[self.simulador.mes_idx]

        # Actualizar labels principales de datos de mercado
        info = f"MES ACTUAL: {mes_actual.upper()}\n"
        info += "--------------------------------\n"
        info += f"Precio alquiler Barco: {precio_barco:,.2f} €\n"
        info += f"Precio Venta Pescado:  {precio_pescado:,.2f} €/ud\n"
        info += "\n(La población de peces real\nse revelará tras alquilar)"

        self.lbl_info_mercado.config(text=info)
        self.dibujar_grafica_ecosistema()

        # Sincronización de capital individual de empresas en la interfaz
        for fila in self.filas_empresas:
            emp = fila["empresa"]
            max_barcos = int(emp.dinero // precio_barco)

            fila["lbl_cap"].config(text=f"{emp.dinero:,.2f} €")
            fila["lbl_max"].config(text=f"Máx: {max_barcos}")
            fila["var_barcos"].set("0")

    def procesar_turno_completo(self):
        """
        Controlador: Recolecta las decisiones de barcos, las valida y ejecuta el mes.
        """
        precio_barco = self.simulador.calcular_precio_barco()
        decisiones = {}

        # 1. Validación de datos de los campos de entrada de la interfaz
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

            coste = b * precio_barco
            if coste > emp.dinero:
                messagebox.showerror(
                    "Bancarrota",
                    f"¡{emp.nombre} no tiene dinero!\nDinero: {emp.dinero:,.2f} €\nIntenta gastar: {coste:,.2f} €",
                )
                return

            decisiones[emp.nombre] = b

        # 2. Transfiere y resuelve el mes en el modelo matemático
        log_resultado = self.simulador.resolver_mes(decisiones)
        self.escribir_log(log_resultado)

        # 3. Ordena y actualiza el Ranking de capital actual en consola
        ranking = self.simulador.obtener_ranking()
        log_ranking = "RANKING ACTUAL\n"
        for i, emp in enumerate(ranking):
            log_ranking += f"{i+1}. {emp.nombre}: {emp.dinero:,.2f} €\n"
        self.escribir_log(log_ranking + "\n")

        # 4. Actualizar Interfaz (Avanzar al siguiente mes)
        self.actualizar_pantalla()

    def escribir_log(self, texto):
        """
        Escribe texto en la consola inferior de la GUI.
        """
        self.txt_log.config(state="normal")
        self.txt_log.insert(tk.END, texto)
        self.txt_log.see(tk.END)
        self.txt_log.config(state="disabled")
