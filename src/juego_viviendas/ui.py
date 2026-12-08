"""
Capa de presentación e interfaz gráfica de usuario (GUI con Tkinter)
para el Simulador de Mercado Inmobiliario Avanzado.
"""

from datetime import datetime
import os
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    from . import config
    from .simulador import GestorPartidas, SimuladorInmobiliario
except ImportError:
    import config
    from simulador import GestorPartidas, SimuladorInmobiliario


# =========================================================================
# BLOQUE 4: CAPA DE PRESENTACIÓN - INTERFAZ DE USUARIO (GUI CON TKINTER)
# =========================================================================
class AplicacionGUI:
    """
    Controlador gráfico de la aplicación.
    Construye las vistas mediante Tkinter, gestiona los campos de entrada de datos y
    renderiza los gráficos en ventanas independientes para analizarlos de forma paralela.
    """

    def __init__(self, root):
        self.entry_nombres = None
        self.lbl_aviso_noticia = None
        self.panel_superior = None
        self.lbl_info_mercado = None
        self.canvas_ipc = None
        self.canvas_rentabilidad = None
        self.panel_central = None
        self.btn_confirmar = None
        self.btn_guardar = None
        self.panel_inferior = None
        self.txt_log = None
        self.frame_inicio = None
        self.root = root
        self.root.title(config.TITULO_APP)
        self.root.geometry(config.GEOMETRIA_VENTANA)
        self.root.configure(bg=config.COLOR_FONDO)

        self.simulador = None
        self.filas_empresas = []
        self.ventana_ipc = None
        self.ventana_rentabilidad = None

        self.crear_pantalla_inicio()

    def limpiar_ventana(self):
        """Elimina todos los widgets para realizar transiciones entre pantallas."""
        for widget in self.root.winfo_children():
            widget.destroy()

        # Destruir ventanas adicionales de gráficos si existen al reiniciar o cambiar de pantalla
        if self.ventana_ipc and self.ventana_ipc.winfo_exists():
            self.ventana_ipc.destroy()
        if self.ventana_rentabilidad and self.ventana_rentabilidad.winfo_exists():
            self.ventana_rentabilidad.destroy()

    def crear_pantalla_inicio(self):
        """Genera la vista de bienvenida donde se configuran los equipos participantes."""
        self.limpiar_ventana()
        self.frame_inicio = tk.Frame(self.root, bg=config.COLOR_FONDO)
        self.frame_inicio.pack(expand=True)

        tk.Label(
            self.frame_inicio,
            text="🏢 SIMULADOR INMOBILIARIO Y FINANCIERO",
            font=("Arial", 20, "bold"),
            bg=config.COLOR_FONDO,
            fg="#2c3e50",
        ).pack(pady=20)
        tk.Label(
            self.frame_inicio,
            text="Introduce los nombres de las empresas (separados por comas):",
            bg=config.COLOR_FONDO,
            font=("Arial", 12),
        ).pack(pady=10)

        self.entry_nombres = tk.Entry(self.frame_inicio, width=60, font=("Arial", 14))
        self.entry_nombres.pack(pady=10)

        frame_opciones = tk.Frame(self.frame_inicio, bg=config.COLOR_FONDO)
        frame_opciones.pack(pady=20)

        tk.Button(
            frame_opciones,
            text="Comenzar Simulación",
            font=("Arial", 14, "bold"),
            bg="#27ae60",
            fg="white",
            command=self.iniciar_juego,
        ).pack(side="left", padx=10)
        tk.Button(
            frame_opciones,
            text="📂 Cargar Partida Guardada",
            font=("Arial", 12, "bold"),
            bg="#8e44ad",
            fg="white",
            command=self.cargar_partida_desde_inicio,
        ).pack(side="left", padx=10)

    def iniciar_juego(self):
        """Inicializa el motor del simulador con las constructoras ingresadas."""
        nombres = [n.strip() for n in self.entry_nombres.get().split(",") if n.strip()]
        if not nombres:
            messagebox.showerror("Error", "Debes introducir al menos un nombre.")
            return

        self.simulador = SimuladorInmobiliario(nombres)
        self.filas_empresas = []
        self.crear_pantalla_principal()
        self.actualizar_pantalla()

    def cargar_partida_desde_inicio(self):
        """Manejador para abrir y deserializar archivos de partida JSON."""
        archivo = filedialog.askopenfilename(
            title="Selecciona partida guardada",
            filetypes=[("JSON Files", "*.json")],
        )
        if not archivo:
            return
        try:
            self.simulador, fecha = GestorPartidas.cargar_partida(archivo)
            self.filas_empresas = []
            self.crear_pantalla_principal()
            self.actualizar_pantalla()
            messagebox.showinfo("Éxito", f"Partida restaurada con éxito.\nGuardada el: {fecha}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la partida:\n{str(e)}")

    def crear_pantalla_principal(self):
        """Estructura el layout principal del juego: estadísticas, controles y log."""
        self.limpiar_ventana()

        # Banner de Noticia/Evento de Turno
        self.lbl_aviso_noticia = tk.Label(
            self.root,
            text="",
            font=("Arial", 11, "bold"),
            fg="#d35400",
            bg="#fcf3cf",
            bd=3,
            relief="ridge",
            padx=10,
            pady=8,
        )
        self.lbl_aviso_noticia.pack(fill="x", padx=10, pady=(10, 0))

        # Panel Superior: Datos macro (los gráficos se muestran en ventanas independientes)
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
            font=("Courier", 11),
            justify="left",
            bg=config.COLOR_PANEL_SUPERIOR,
        )
        self.lbl_info_mercado.pack(side="left", fill="x", expand=True, padx=20, pady=10)

        # Crear ventana independiente para el gráfico del IPC
        self.ventana_ipc = tk.Toplevel(self.root)
        self.ventana_ipc.title(config.VENTANA_IPC_TITULO)
        self.ventana_ipc.geometry(config.VENTANA_IPC_GEOMETRIA)
        self.ventana_ipc.configure(bg=config.COLOR_FONDO)
        self.canvas_ipc = tk.Canvas(
            self.ventana_ipc,
            width=config.CANVAS_IPC_ANCHO,
            height=config.CANVAS_IPC_ALTO,
            bg="white",
        )
        self.canvas_ipc.pack(padx=20, pady=20, fill="both", expand=True)

        # Crear ventana independiente para el gráfico de Rentabilidad
        self.ventana_rentabilidad = tk.Toplevel(self.root)
        self.ventana_rentabilidad.title(config.VENTANA_RENTABILIDAD_TITULO)
        self.ventana_rentabilidad.geometry(config.VENTANA_RENTABILIDAD_GEOMETRIA)
        self.ventana_rentabilidad.configure(bg=config.COLOR_FONDO)
        self.canvas_rentabilidad = tk.Canvas(
            self.ventana_rentabilidad,
            width=config.CANVAS_RENTABILIDAD_ANCHO,
            height=config.CANVAS_RENTABILIDAD_ALTO,
            bg="white",
        )
        self.canvas_rentabilidad.pack(padx=20, pady=20, fill="both", expand=True)

        # Panel Central: Entrada de decisiones de los equipos
        self.panel_central = tk.LabelFrame(
            self.root,
            text="Decisiones de Construcción e Inventario (IBI y Mantenimiento)",
            font=("Arial", 12, "bold"),
            padx=10,
            pady=10,
            bg=config.COLOR_PANEL_CENTRAL,
        )
        self.panel_central.pack(fill="x", padx=10, pady=5)

        cabeceras = [
            ("Empresa, Stock y Préstamos", 25),
            ("Capital Disponible", 20),
            ("Nuevas Baja", 15),
            ("Nuevas Media", 15),
            ("Nuevas Alta", 15),
        ]
        for col_idx, (texto, ancho) in enumerate(cabeceras):
            tk.Label(
                self.panel_central,
                text=texto,
                font=("Arial", 10, "bold"),
                bg=config.COLOR_PANEL_CENTRAL,
                width=ancho,
            ).grid(row=0, column=col_idx, pady=5)

        # Generación dinámica de inputs por cada constructora en la partida
        for i, emp in enumerate(self.simulador.empresas):
            fila_gui = i + 1
            lbl_nombre = tk.Label(
                self.panel_central,
                text=f"{emp.nombre}",
                font=("Arial", 9, "bold"),
                fg=emp.color,
                bg=config.COLOR_PANEL_CENTRAL,
            )
            lbl_nombre.grid(row=fila_gui, column=0, pady=5)

            lbl_cap = tk.Label(
                self.panel_central,
                text="",
                font=("Arial", 10, "bold"),
                fg="#27ae60",
                bg=config.COLOR_PANEL_CENTRAL,
            )
            lbl_cap.grid(row=fila_gui, column=1, pady=5)

            var_b, var_m, var_a = (
                tk.StringVar(value="0"),
                tk.StringVar(value="0"),
                tk.StringVar(value="0"),
            )
            ent_b = tk.Entry(self.panel_central, textvariable=var_b, width=8, justify="center")
            ent_b.grid(row=fila_gui, column=2, pady=5)
            ent_m = tk.Entry(self.panel_central, textvariable=var_m, width=8, justify="center")
            ent_m.grid(row=fila_gui, column=3, pady=5)
            ent_a = tk.Entry(self.panel_central, textvariable=var_a, width=8, justify="center")
            ent_a.grid(row=fila_gui, column=4, pady=5)

            self.filas_empresas.append({
                "empresa": emp,
                "lbl_nombre": lbl_nombre,
                "lbl_cap": lbl_cap,
                "var_b": var_b,
                "var_m": var_m,
                "var_a": var_a,
                "entries": [ent_b, ent_m, ent_a],
            })

        frame_acciones_sim = tk.Frame(self.panel_central, bg=config.COLOR_PANEL_CENTRAL)
        frame_acciones_sim.grid(
            row=len(self.simulador.empresas) + 1,
            column=0,
            columnspan=5,
            pady=15,
        )

        self.btn_confirmar = tk.Button(
            frame_acciones_sim,
            text="ሗ RESOLVER MERCADO (AVANZAR 5 AÑOS) ሗ",
            bg="#e74c3c",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.procesar_turno_completo,
        )
        self.btn_confirmar.pack(side="left", padx=10)

        self.btn_guardar = tk.Button(
            frame_acciones_sim,
            text="ሐ Guardar Partida",
            bg="#34495e",
            fg="white",
            font=("Arial", 10, "bold"),
            command=self.guardar_partida_juego,
        )
        self.btn_guardar.pack(side="left", padx=10)

        # Panel Inferior: Consola e historial detallado del turno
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

    def guardar_partida_juego(self):
        archivo = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json")],
        )
        if not archivo:
            return
        try:
            ruta = GestorPartidas.guardar_partida(self.simulador, archivo)
            messagebox.showinfo(
                "Éxito",
                f"Partida guardada correctamente en:\n{os.path.basename(ruta)}",
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar la partida:\n{str(e)}")

    def dibujar_graficas(self):
        """Renderiza gráficas vectoriales personalizadas directamente en los Canvas de las ventanas independientes."""
        if self.ventana_ipc and self.ventana_ipc.winfo_exists():
            self.canvas_ipc.delete("all")
            self.canvas_ipc.create_text(
                110,
                15,
                text="Var. IPC (% Periodo)",
                font=("Arial", 10, "bold"),
            )
            hist_ipc = self.simulador.historial_ipc
            variaciones = []
            for i in range(len(hist_ipc)):
                if i == 0:
                    variaciones.append(0.0)
                else:
                    prev = hist_ipc[i - 1]
                    if prev != 0:
                        variaciones.append(((hist_ipc[i] - prev) / prev) * 100.0)
                    else:
                        variaciones.append(0.0)
            max_v = max(10.0, max(abs(v) for v in variaciones))
            w, h, m_centro_ipc = 180, 110, 95
            num_p = max(1, len(variaciones))
            for i, var in enumerate(variaciones):
                x0 = 20 + i * (w / num_p)
                offset_y = (var / max_v) * (h / 2)
                if var >= 0:
                    y0 = m_centro_ipc - offset_y
                    y1 = m_centro_ipc
                    color = "#e74c3c"
                else:
                    y0 = m_centro_ipc
                    y1 = m_centro_ipc - offset_y
                    color = "#3498db"
                self.canvas_ipc.create_rectangle(
                    x0,
                    y0,
                    x0 + min(15, w / num_p - 2),
                    y1,
                    fill=color,
                    outline="black",
                )
            self.canvas_ipc.create_line(15, m_centro_ipc, 205, m_centro_ipc, fill="#7f8c8d")

        if self.ventana_rentabilidad and self.ventana_rentabilidad.winfo_exists():
            # Renderizado de la gráfica de análisis de rentabilidad para cada constructora
            self.canvas_rentabilidad.delete("all")
            todas_rentabilidades = [
                r for emp in self.simulador.empresas for r in emp.historial_rentabilidad
            ]
            if not todas_rentabilidades:
                todas_rentabilidades = [0]
            max_r = max(20.0, max(todas_rentabilidades))
            min_r = min(-20.0, min(todas_rentabilidades))
            rango = max_r - min_r

            m_izq = 55
            m_sup = 30
            m_inf = 145
            w_r = 440
            h_r = m_inf - m_sup

            self.canvas_rentabilidad.create_text(
                260,
                12,
                text="Análisis de Rentabilidad Neta",
                font=("Arial", 11, "bold"),
            )
            self.canvas_rentabilidad.create_text(
                m_izq,
                m_sup - 12,
                text="Rentabilidad (%)",
                font=("Arial", 9, "italic"),
                anchor="w",
                fill="#7f8c8d",
            )
            self.canvas_rentabilidad.create_text(
                m_izq + w_r / 2,
                m_inf + 30,
                text="Línea de Tiempo (Años)",
                font=("Arial", 9, "italic"),
                fill="#7f8c8d",
            )

            self.canvas_rentabilidad.create_line(m_izq, m_sup, m_izq, m_inf, fill="black", width=2)
            self.canvas_rentabilidad.create_line(
                m_izq, m_inf, m_izq + w_r, m_inf, fill="black", width=2
            )

            num_marcas = 4
            for i in range(num_marcas + 1):
                val = max_r - (i * (rango / num_marcas))
                y_pos = m_sup + (i * (h_r / num_marcas))
                self.canvas_rentabilidad.create_line(m_izq - 5, y_pos, m_izq, y_pos, fill="black")
                self.canvas_rentabilidad.create_text(
                    m_izq - 8, y_pos, text=f"{val:.0f}%", font=("Arial", 8), anchor="e"
                )
                self.canvas_rentabilidad.create_line(
                    m_izq, y_pos, m_izq + w_r, y_pos, fill="#bdc3c7", dash=(2, 2)
                )

            y_cero = m_sup + h_r - ((0 - min_r) / rango) * h_r
            if m_sup <= y_cero <= m_inf:
                self.canvas_rentabilidad.create_line(
                    m_izq, y_cero, m_izq + w_r, y_cero, fill="#2c3e50", dash=(4, 4), width=2
                )

            num_puntos = len(self.simulador.empresas[0].historial_rentabilidad)
            for i in range(num_puntos):
                anio = config.ANIO_INICIAL + (i * config.PASO_ANIOS)
                x_pos = m_izq + i * (w_r / max(1, num_puntos - 1))
                self.canvas_rentabilidad.create_line(x_pos, m_inf, x_pos, m_inf + 5, fill="black")
                y_text = m_inf + 12 if i % 2 == 0 else m_inf + 24
                self.canvas_rentabilidad.create_text(x_pos, y_text, text=str(anio), font=("Arial", 8))

            for emp in self.simulador.empresas:
                puntos = []
                for i, r in enumerate(emp.historial_rentabilidad):
                    x = m_izq + i * (w_r / max(1, len(emp.historial_rentabilidad) - 1))
                    y = m_sup + h_r - ((r - min_r) / rango) * h_r
                    puntos.append((x, y))

                if len(puntos) > 1:
                    for i in range(len(puntos) - 1):
                        self.canvas_rentabilidad.create_line(
                            puntos[i][0],
                            puntos[i][1],
                            puntos[i + 1][0],
                            puntos[i + 1][1],
                            fill=emp.color,
                            width=2,
                        )
                        self.canvas_rentabilidad.create_oval(
                            puntos[i + 1][0] - 3,
                            puntos[i + 1][1] - 3,
                            puntos[i + 1][0] + 3,
                            puntos[i + 1][1] + 3,
                            fill=emp.color,
                        )

    def actualizar_pantalla(self):
        """Refresca los datos informativos y de balances del turno."""
        if self.simulador.turno_actual >= config.MAX_TURNOS:
            self.mostrar_pantalla_final()
            return

        demanda_neta, _ = self.simulador.estimar_demanda_y_costes()
        info = f"--- AÑO {self.simulador.año_actual} ---\n"
        info += f"Población: {int(sum(self.simulador.cohortes)):,} | Poder Adq: {self.simulador.poder_adquisitivo:.2f}\n"
        info += f"DEMANDA NETA: {demanda_neta:,} casas\n"
        info += "Costes:\n"
        info += (
            f"Baja:{self.simulador.costes_actuales['Baja']:,.0f}€ | "
            f"Media:{self.simulador.costes_actuales['Media']:,.0f}€ | "
            f"Alta:{self.simulador.costes_actuales['Alta']:,.0f}€\n"
        )

        self.lbl_info_mercado.config(text=info)
        self.dibujar_graficas()

        # Evento actual del mercado en el banner superior a lo ancho
        self.lbl_aviso_noticia.config(
            text=f"ሐ NOTICIA DEL TURNO: {self.simulador.evento_anunciado[0].upper()}"
        )

        # Actualización de la lista de inputs de cada constructora activa
        for fila in self.filas_empresas:
            emp = fila["empresa"]
            if emp.quebrada:
                fila["lbl_nombre"].config(
                    text=f"❌ {emp.nombre}\nQUEBRADA / ELIMINADA",
                    fg="#7f8c8d",
                )
                fila["lbl_cap"].config(text="0 €", fg="#c0392b")
                fila["var_b"].set("0")
                fila["var_m"].set("0")
                fila["var_a"].set("0")
                for ent in fila["entries"]:
                    ent.config(state="disabled")
            else:
                sub_text = (
                    f"᎒ {emp.nombre}\nStock: {emp.stock_b}B | {emp.stock_m}M | {emp.stock_a}A"
                )
                if emp.prestamo_pendiente > 0:
                    sub_text += f"\n⚠️ Préstamo: {emp.prestamo_pendiente:,.0f}€"
                fila["lbl_nombre"].config(text=sub_text)
                fila["lbl_cap"].config(text=f"{emp.dinero:,.0f} €")
                fila["var_b"].set("0")
                fila["var_m"].set("0")
                fila["var_a"].set("0")

    def procesar_turno_completo(self):
        """Procesa las decisiones financieras de construcción y ejecuta la lógica económica del turno."""
        decisiones = []
        for fila in self.filas_empresas:
            emp = fila["empresa"]
            if emp.quebrada:
                continue
            try:
                b = int(fila["var_b"].get())
                m = int(fila["var_m"].get())
                a = int(fila["var_a"].get())
                if b < 0 or m < 0 or a < 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Error", f"Valores inválidos en {emp.nombre}.")
                return

            decisiones.append((emp, b, m, a))

        for emp, b, m, a in decisiones:
            self.simulador.aplicar_decision_construccion(emp, b, m, a)

        # Invoca el resolvedor de mercado e imprime el reporte en la consola integrada
        log = self.simulador.resolver_mercado()
        self.txt_log.config(state="normal")
        self.txt_log.insert(tk.END, log + "\n")
        self.txt_log.see(tk.END)
        self.txt_log.config(state="disabled")

        self.actualizar_pantalla()

    def mostrar_pantalla_final(self):
        """Muestra la pantalla de finalización de juego con las estadísticas históricas y ranking final."""
        self.panel_central.destroy()
        self.panel_inferior.destroy()

        panel_resumen = tk.Frame(self.root, bg=config.COLOR_FONDO)
        panel_resumen.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            panel_resumen,
            text="Ꮑ FIN DE LA SIMULACIÓN (100 AÑO) Ꮑ",
            font=("Arial", 18, "bold"),
            bg=config.COLOR_FONDO,
        ).pack(pady=10)

        frame_tabla = tk.Frame(panel_resumen, bg="white", bd=2, relief="solid")
        frame_tabla.pack(pady=10)

        columnas = [
            "Pos",
            "Empresa",
            "Capital Final",
            "Rentabilidad Media",
            "Casas Construidas",
            "Casas Vendidas",
            "Estado",
        ]
        for j, col in enumerate(columnas):
            tk.Label(
                frame_tabla,
                text=col,
                font=("Arial", 10, "bold"),
                bg="#bdc3c7",
                width=15,
                borderwidth=1,
                relief="solid",
            ).grid(row=0, column=j)

        ranking = self.simulador.obtener_ranking()
        for i, emp in enumerate(ranking):
            rent_media = sum(emp.historial_rentabilidad[1:]) / max(
                1, len(emp.historial_rentabilidad) - 1
            )
            estado_str = "QUEBRADA" if emp.quebrada else "ACTIVA"

            tk.Label(frame_tabla, text=f"{i+1}", bg="white").grid(row=i + 1, column=0)
            tk.Label(
                frame_tabla,
                text=emp.nombre,
                bg="white",
                fg=emp.color,
                font=("Arial", 10, "bold"),
            ).grid(row=i + 1, column=1)
            tk.Label(frame_tabla, text=f"{emp.dinero:,.0f} €", bg="white").grid(
                row=i + 1, column=2
            )
            tk.Label(frame_tabla, text=f"{rent_media:.1f} %", bg="white").grid(
                row=i + 1, column=3
            )
            tk.Label(frame_tabla, text=f"{emp.total_construidas}", bg="white").grid(
                row=i + 1, column=4
            )
            tk.Label(frame_tabla, text=f"{emp.total_vendidas}", bg="white").grid(
                row=i + 1, column=5
            )
            tk.Label(
                frame_tabla,
                text=estado_str,
                bg="white",
                fg="red" if emp.quebrada else "green",
            ).grid(row=i + 1, column=6)

        frame_botones = tk.Frame(panel_resumen, bg=config.COLOR_FONDO)
        frame_botones.pack(pady=30)

        tk.Button(
            frame_botones,
            text="Ꭺ Exportar Informe Final (TXT)",
            font=("Arial", 12, "bold"),
            bg="#2980b9",
            fg="white",
            command=self.exportar_informe,
        ).pack(side="left", padx=10)
        tk.Button(
            frame_botones,
            text="Ꭼ Jugar de Nuevo",
            font=("Arial", 12, "bold"),
            bg="#27ae60",
            fg="white",
            command=self.crear_pantalla_inicio,
        ).pack(side="left", padx=10)
        tk.Button(
            frame_botones,
            text="❌ Salir",
            font=("Arial", 12, "bold"),
            bg="#c0392b",
            fg="white",
            command=self.root.quit,
        ).pack(side="left", padx=10)

    def exportar_informe(self):
        """Exporta un informe académico pormenorizado en un archivo TXT plano."""
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            initialfile=f"Informe_Inmobiliario_{datetime.now().strftime('%Y%m%d')}.txt",
            title="Guardar Informe",
            filetypes=[("Archivos de texto", "*.txt")],
        )
        if not filepath:
            return

        try:
            contenido = self.simulador.generar_informe_texto()
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(contenido)

            messagebox.showinfo(
                "Éxito",
                "El informe se ha guardado correctamente.\nPuedes compartir este documento con tus alumnos.",
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el archivo:\n{str(e)}")
