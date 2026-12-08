"""
Capa de presentación e interfaz gráfica de usuario (GUI con Tkinter)
para el Simulador de Mercado Inmobiliario Avanzado.
"""

import os
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox

try:
    from . import config
    from .simulador import GestorPartidas, SimuladorInmobiliario
    from .graficas import (
        crear_figura_historial_dinero,
        crear_figura_piramide_demografica,
        graficar_historial_dinero,
        graficar_piramide_demografica,
    )
except ImportError:
    import config
    from simulador import GestorPartidas, SimuladorInmobiliario
    from graficas import (
        crear_figura_historial_dinero,
        crear_figura_piramide_demografica,
        graficar_historial_dinero,
        graficar_piramide_demografica,
    )


def _parsear_dimensiones(geometria, defecto):
    """Convierte una cadena 'ANCHOxALTO' en una tupla (ancho, alto)."""
    try:
        parte = geometria.split("+")[0]
        ancho_str, alto_str = parte.lower().split("x")
        return int(ancho_str), int(alto_str)
    except (ValueError, AttributeError):
        return defecto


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
        self.entry_minutos = None
        self.entry_nombres = None
        self.lbl_aviso_noticia = None
        self.panel_superior = None
        self.lbl_info_mercado = None
        self.canvas_ipc = None
        self.canvas_rentabilidad = None
        self.canvas_piramide = None
        self.canvas_timer_barra = None
        self.lbl_timer_turno = None
        self.lbl_timer_tiempo = None
        self.lbl_timer_estado = None
        self.btn_timer_toggle = None
        self.panel_central = None
        self.btn_confirmar = None
        self.btn_guardar = None
        self.panel_inferior = None
        self.txt_log = None
        self.frame_inicio = None

        self.root = root
        self.root.title(config.TITULO_APP)

        ancho_obj, alto_obj = _parsear_dimensiones(config.GEOMETRIA_VENTANA, (1480, 960))
        ancho_min, alto_min = _parsear_dimensiones(config.GEOMETRIA_MINIMA_VENTANA, (1200, 800))
        ancho_pantalla = self.root.winfo_screenwidth()
        alto_pantalla = self.root.winfo_screenheight()
        ancho = min(ancho_obj, max(ancho_min, ancho_pantalla - 60))
        alto = min(alto_obj, max(alto_min, alto_pantalla - 90))
        self.root.geometry(f"{ancho}x{alto}+20+15")
        self.root.minsize(ancho_min, alto_min)
        self.root.configure(bg=config.COLOR_FONDO)

        self.simulador = None
        self.filas_empresas = []
        self.ventana_ipc = None
        self.ventana_rentabilidad = None
        self.ventana_piramide = None
        self.ventana_temporizador = None
        self.ventanas_figuras_finales = []

        self.tiempo_limite_seg = config.TEMPORIZADOR_SEGUNDOS_INICIALES
        self.tiempo_restante_seg = self.tiempo_limite_seg
        self.timer_activo = False
        self.timer_agotado = False
        self.timer_after_id = None
        self.var_auto_iniciar_turno = tk.BooleanVar(master=self.root, value=False)
        self.var_bloquear_al_acabar = tk.BooleanVar(master=self.root, value=False)

        self.crear_pantalla_inicio()

    def limpiar_ventana(self):
        """Elimina los widgets y cierra las ventanas auxiliares al cambiar de pantalla."""
        self._cancelar_loop_temporizador()
        self.timer_activo = False
        self.timer_agotado = False
        for widget in self.root.winfo_children():
            widget.destroy()

        for ventana in (
            self.ventana_ipc,
            self.ventana_rentabilidad,
            self.ventana_piramide,
            self.ventana_temporizador,
            *self.ventanas_figuras_finales,
        ):
            if ventana and ventana.winfo_exists():
                ventana.destroy()

        self.ventana_ipc = None
        self.ventana_rentabilidad = None
        self.ventana_piramide = None
        self.ventana_temporizador = None
        self.ventanas_figuras_finales = []
        self.canvas_ipc = None
        self.canvas_rentabilidad = None
        self.canvas_piramide = None
        self.canvas_timer_barra = None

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

        vistos = set()
        duplicados = []
        for nombre in nombres:
            clave = nombre.casefold()
            if clave in vistos:
                duplicados.append(nombre)
            vistos.add(clave)
        if duplicados:
            messagebox.showerror(
                "Nombres duplicados",
                f"No puede haber empresas con el mismo nombre: {', '.join(duplicados)}.",
            )
            return

        self.simulador = SimuladorInmobiliario(nombres)
        self.filas_empresas = []
        self.tiempo_limite_seg = config.TEMPORIZADOR_SEGUNDOS_INICIALES
        self.reiniciar_temporizador()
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
            self.tiempo_limite_seg = config.TEMPORIZADOR_SEGUNDOS_INICIALES
            self.reiniciar_temporizador()
            self.crear_pantalla_principal()
            if self.simulador.historial_log and self.txt_log and self.txt_log.winfo_exists():
                self.txt_log.config(state="normal")
                for entrada in self.simulador.historial_log:
                    self.txt_log.insert(tk.END, entrada + "\n")
                self.txt_log.see(tk.END)
                self.txt_log.config(state="disabled")
            self.actualizar_pantalla()
            messagebox.showinfo("Éxito", f"Partida restaurada con éxito.\nGuardada el: {fecha}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la partida:\n{str(e)}")

    def _cancelar_loop_temporizador(self):
        if self.timer_after_id is not None:
            try:
                self.root.after_cancel(self.timer_after_id)
            except tk.TclError:
                pass
            self.timer_after_id = None

    def reiniciar_temporizador(self):
        self._cancelar_loop_temporizador()
        self.tiempo_restante_seg = self.tiempo_limite_seg
        self.timer_activo = False
        self.timer_agotado = False
        self._actualizar_vista_temporizador()
        self._sincronizar_bloqueo_casillas()

    def reiniciar_temporizador_nuevo_turno(self):
        self._cancelar_loop_temporizador()
        self.tiempo_restante_seg = self.tiempo_limite_seg
        self.timer_agotado = False
        self.timer_activo = bool(self.var_auto_iniciar_turno.get())
        self._actualizar_vista_temporizador()
        self._sincronizar_bloqueo_casillas()
        if self.timer_activo:
            self.timer_after_id = self.root.after(1000, self._temporizador_tick)

    def abrir_ventana_ipc(self):
        if self.ventana_ipc and self.ventana_ipc.winfo_exists():
            self.ventana_ipc.deiconify()
            self.ventana_ipc.lift()
            return
        self.ventana_ipc = tk.Toplevel(self.root)
        self.ventana_ipc.title(config.VENTANA_IPC_TITULO)
        self.ventana_ipc.geometry(config.VENTANA_IPC_GEOMETRIA)
        self.ventana_ipc.configure(bg=config.COLOR_FONDO)
        self.ventana_ipc.protocol("WM_DELETE_WINDOW", self._cerrar_ventana_ipc)
        self.canvas_ipc = tk.Canvas(
            self.ventana_ipc,
            width=config.CANVAS_IPC_ANCHO,
            height=config.CANVAS_IPC_ALTO,
            bg="white",
        )
        self.canvas_ipc.pack(padx=20, pady=20, fill="both", expand=True)
        self.canvas_ipc.bind("<Configure>", lambda event: self.dibujar_graficas())
        self.dibujar_graficas()

    def _cerrar_ventana_ipc(self):
        if self.ventana_ipc and self.ventana_ipc.winfo_exists():
            self.ventana_ipc.destroy()
        self.ventana_ipc = None
        self.canvas_ipc = None

    def abrir_ventana_rentabilidad(self):
        if self.ventana_rentabilidad and self.ventana_rentabilidad.winfo_exists():
            self.ventana_rentabilidad.deiconify()
            self.ventana_rentabilidad.lift()
            return
        self.ventana_rentabilidad = tk.Toplevel(self.root)
        self.ventana_rentabilidad.title(config.VENTANA_RENTABILIDAD_TITULO)
        self.ventana_rentabilidad.geometry(config.VENTANA_RENTABILIDAD_GEOMETRIA)
        self.ventana_rentabilidad.configure(bg=config.COLOR_FONDO)
        self.ventana_rentabilidad.protocol(
            "WM_DELETE_WINDOW", self._cerrar_ventana_rentabilidad
        )
        self.canvas_rentabilidad = tk.Canvas(
            self.ventana_rentabilidad,
            width=config.CANVAS_RENTABILIDAD_ANCHO,
            height=config.CANVAS_RENTABILIDAD_ALTO,
            bg="white",
        )
        self.canvas_rentabilidad.pack(padx=20, pady=20, fill="both", expand=True)
        self.canvas_rentabilidad.bind("<Configure>", lambda event: self.dibujar_graficas())
        self.dibujar_graficas()

    def _cerrar_ventana_rentabilidad(self):
        if self.ventana_rentabilidad and self.ventana_rentabilidad.winfo_exists():
            self.ventana_rentabilidad.destroy()
        self.ventana_rentabilidad = None
        self.canvas_rentabilidad = None

    def abrir_ventana_temporizador(self):
        if self.ventana_temporizador and self.ventana_temporizador.winfo_exists():
            self.ventana_temporizador.deiconify()
            self.ventana_temporizador.lift()
            return

        self.ventana_temporizador = tk.Toplevel(self.root)
        self.ventana_temporizador.title(config.VENTANA_TEMPORIZADOR_TITULO)
        self.ventana_temporizador.geometry(config.VENTANA_TEMPORIZADOR_GEOMETRIA)
        self.ventana_temporizador.configure(bg=config.COLOR_FONDO)
        self.ventana_temporizador.protocol(
            "WM_DELETE_WINDOW", self._cerrar_ventana_temporizador
        )

        marco = tk.Frame(self.ventana_temporizador, bg=config.COLOR_FONDO, padx=22, pady=18)
        marco.pack(fill="both", expand=True)
        tk.Label(
            marco,
            text="⏱ TIEMPO PARA TOMAR DECISIONES",
            font=("Arial", 15, "bold"),
            bg=config.COLOR_FONDO,
            fg="#2c3e50",
        ).pack(pady=(0, 8))

        self.lbl_timer_turno = tk.Label(
            marco, text="", font=("Arial", 12, "bold"), bg=config.COLOR_FONDO, fg="#34495e"
        )
        self.lbl_timer_turno.pack(pady=5)
        self.lbl_timer_tiempo = tk.Label(
            marco, text="", font=("Arial", 40, "bold"), bg=config.COLOR_FONDO, fg="#27ae60"
        )
        self.lbl_timer_tiempo.pack(pady=6)
        self.canvas_timer_barra = tk.Canvas(
            marco, height=28, bg="#dfe6e9", highlightthickness=1, highlightbackground="#bdc3c7"
        )
        self.canvas_timer_barra.pack(fill="x", pady=12)
        self.canvas_timer_barra.bind(
            "<Configure>", lambda event: self._dibujar_barra_temporizador()
        )
        self.lbl_timer_estado = tk.Label(
            marco, text="Temporizador detenido", font=("Arial", 11), bg=config.COLOR_FONDO
        )
        self.lbl_timer_estado.pack(pady=5)

        marco_botones = tk.Frame(marco, bg=config.COLOR_FONDO)
        marco_botones.pack(pady=8)
        self.btn_timer_toggle = tk.Button(
            marco_botones,
            text="▶ Iniciar",
            font=("Arial", 11, "bold"),
            bg="#27ae60",
            fg="white",
            width=14,
            command=self.alternar_temporizador,
        )
        self.btn_timer_toggle.pack(side="left", padx=5)
        tk.Button(
            marco_botones, text="↺ Reiniciar", width=12, command=self.reiniciar_temporizador
        ).pack(side="left", padx=5)
        tk.Button(
            marco_botones, text="+30 s", width=8, command=lambda: self.ajustar_tiempo(30)
        ).pack(side="left", padx=5)
        tk.Button(
            marco_botones, text="-30 s", width=8, command=lambda: self.ajustar_tiempo(-30)
        ).pack(side="left", padx=5)

        opciones = tk.Frame(marco, bg=config.COLOR_FONDO)
        opciones.pack(fill="x", pady=(8, 0))
        tk.Checkbutton(
            opciones,
            text="Iniciar automáticamente en cada turno",
            variable=self.var_auto_iniciar_turno,
            bg=config.COLOR_FONDO,
        ).pack(anchor="w")
        tk.Checkbutton(
            opciones,
            text="Bloquear las decisiones al terminar el tiempo",
            variable=self.var_bloquear_al_acabar,
            bg=config.COLOR_FONDO,
            command=self._sincronizar_bloqueo_casillas,
        ).pack(anchor="w")

        personalizar = tk.Frame(marco, bg=config.COLOR_FONDO)
        personalizar.pack(pady=12)
        tk.Label(personalizar, text="Duración (minutos):", bg=config.COLOR_FONDO).pack(
            side="left", padx=4
        )
        self.entry_minutos = tk.Entry(personalizar, width=6, justify="center")
        self.entry_minutos.insert(0, str(max(1, self.tiempo_limite_seg // 60)))
        self.entry_minutos.pack(side="left", padx=4)
        tk.Button(personalizar, text="Aplicar", command=self.aplicar_tiempo_personalizado).pack(
            side="left", padx=4
        )
        self._actualizar_vista_temporizador()

    def _cerrar_ventana_temporizador(self):
        if self.ventana_temporizador and self.ventana_temporizador.winfo_exists():
            self.ventana_temporizador.destroy()
        self.ventana_temporizador = None
        self.canvas_timer_barra = None

    def alternar_temporizador(self):
        if self.timer_activo:
            self.timer_activo = False
            self._cancelar_loop_temporizador()
        else:
            if self.tiempo_restante_seg <= 0:
                self.tiempo_restante_seg = self.tiempo_limite_seg
                self.timer_agotado = False
            self.timer_activo = True
            self.timer_after_id = self.root.after(1000, self._temporizador_tick)
        self._actualizar_vista_temporizador()
        self._sincronizar_bloqueo_casillas()

    def _temporizador_tick(self):
        self.timer_after_id = None
        if not self.timer_activo:
            return
        self.tiempo_restante_seg = max(0, self.tiempo_restante_seg - 1)
        if self.tiempo_restante_seg == 0:
            self.timer_activo = False
            self.timer_agotado = True
            self.root.bell()
            self._sincronizar_bloqueo_casillas()
        self._actualizar_vista_temporizador()
        if self.timer_activo:
            self.timer_after_id = self.root.after(1000, self._temporizador_tick)

    def ajustar_tiempo(self, segundos):
        self.tiempo_limite_seg = max(30, self.tiempo_limite_seg + segundos)
        self.tiempo_restante_seg = max(0, self.tiempo_restante_seg + segundos)
        self.timer_agotado = self.tiempo_restante_seg == 0
        self._actualizar_vista_temporizador()
        self._sincronizar_bloqueo_casillas()

    def aplicar_tiempo_personalizado(self):
        try:
            minutos = int(self.entry_minutos.get())
            if not 1 <= minutos <= 120:
                raise ValueError
        except (ValueError, AttributeError):
            messagebox.showwarning("Duración inválida", "Introduce entre 1 y 120 minutos.")
            return
        self._cancelar_loop_temporizador()
        self.tiempo_limite_seg = minutos * 60
        self.tiempo_restante_seg = self.tiempo_limite_seg
        self.timer_activo = False
        self.timer_agotado = False
        self._actualizar_vista_temporizador()
        self._sincronizar_bloqueo_casillas()

    def _dibujar_barra_temporizador(self):
        if not self.canvas_timer_barra or not self.canvas_timer_barra.winfo_exists():
            return
        canvas = self.canvas_timer_barra
        canvas.delete("all")
        ancho = max(2, canvas.winfo_width())
        alto = max(2, canvas.winfo_height())
        ratio = self.tiempo_restante_seg / max(1, self.tiempo_limite_seg)
        canvas.create_rectangle(
            0,
            0,
            ancho * ratio,
            alto,
            fill="#27ae60" if ratio > 0.25 else "#e74c3c",
            outline="",
        )

    def _actualizar_vista_temporizador(self):
        if not self.ventana_temporizador or not self.ventana_temporizador.winfo_exists():
            return
        minutos, segundos = divmod(self.tiempo_restante_seg, 60)
        if self.lbl_timer_tiempo and self.lbl_timer_tiempo.winfo_exists():
            self.lbl_timer_tiempo.config(
                text=f"{minutos:02d}:{segundos:02d}",
                fg="#c0392b" if self.tiempo_restante_seg <= 30 else "#27ae60",
            )
        if self.lbl_timer_turno and self.lbl_timer_turno.winfo_exists() and self.simulador:
            self.lbl_timer_turno.config(
                text=f"AÑO {self.simulador.año_actual} · TURNO "
                f"{min(self.simulador.turno_actual + 1, config.MAX_TURNOS)}/{config.MAX_TURNOS}"
            )
        if self.lbl_timer_estado and self.lbl_timer_estado.winfo_exists():
            estado = (
                "¡TIEMPO AGOTADO!"
                if self.timer_agotado
                else (
                    "Temporizador en marcha" if self.timer_activo else "Temporizador detenido"
                )
            )
            self.lbl_timer_estado.config(text=estado)
        if self.btn_timer_toggle and self.btn_timer_toggle.winfo_exists():
            self.btn_timer_toggle.config(
                text="⏸ Pausar" if self.timer_activo else "▶ Iniciar",
                bg="#e67e22" if self.timer_activo else "#27ae60",
            )
        self._dibujar_barra_temporizador()

    def _sincronizar_bloqueo_casillas(self):
        bloqueado = self.timer_agotado and self.var_bloquear_al_acabar.get()
        for fila in self.filas_empresas:
            if fila["empresa"].quebrada:
                continue
            for entry in fila["entries"]:
                if entry.winfo_exists():
                    entry.config(state="disabled" if bloqueado else "normal")
        if self.btn_confirmar and self.btn_confirmar.winfo_exists():
            self.btn_confirmar.config(state="disabled" if bloqueado else "normal")

    def abrir_ventana_piramide(self):
        if self.ventana_piramide and self.ventana_piramide.winfo_exists():
            self.ventana_piramide.deiconify()
            self.ventana_piramide.lift()
            return
        self.ventana_piramide = tk.Toplevel(self.root)
        self.ventana_piramide.title(config.VENTANA_PIRAMIDE_TITULO)
        self.ventana_piramide.geometry(config.VENTANA_PIRAMIDE_GEOMETRIA)
        self.ventana_piramide.configure(bg="white")
        self.ventana_piramide.protocol("WM_DELETE_WINDOW", self._cerrar_ventana_piramide)
        self.canvas_piramide = tk.Canvas(
            self.ventana_piramide,
            width=config.CANVAS_PIRAMIDE_ANCHO,
            height=config.CANVAS_PIRAMIDE_ALTO,
            bg="white",
            highlightthickness=0,
        )
        self.canvas_piramide.pack(fill="both", expand=True, padx=10, pady=10)
        self.canvas_piramide.bind("<Configure>", lambda event: self.dibujar_piramide_canvas())
        self.dibujar_piramide_canvas()

    def _cerrar_ventana_piramide(self):
        if self.ventana_piramide and self.ventana_piramide.winfo_exists():
            self.ventana_piramide.destroy()
        self.ventana_piramide = None
        self.canvas_piramide = None

    def abrir_todas_ventanas(self):
        """Reabre o trae al frente todas las ventanas auxiliares."""
        self.abrir_ventana_ipc()
        self.abrir_ventana_rentabilidad()
        self.abrir_ventana_piramide()
        self.abrir_ventana_temporizador()

    def crear_pantalla_principal(self):
        """Estructura el layout principal del juego: estadísticas, controles y log."""
        self.limpiar_ventana()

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

        # Ventanas auxiliares independientes (todas recuperables si se cierran)
        self.abrir_ventana_ipc()
        self.abrir_ventana_rentabilidad()
        self.abrir_ventana_piramide()
        self.abrir_ventana_temporizador()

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
            ("Empresa y Stock", 28),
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

        for i, emp in enumerate(self.simulador.empresas):
            fila_gui = i + 1
            lbl_nombre = tk.Label(
                self.panel_central,
                text=f"🏢 {emp.nombre}",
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
            text="▶ RESOLVER MERCADO (AVANZAR 5 AÑOS)",
            bg="#e74c3c",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.procesar_turno_completo,
        )
        self.btn_confirmar.pack(side="left", padx=10)

        tk.Button(
            frame_acciones_sim,
            text="⏱ Temporizador",
            bg="#d35400",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.abrir_ventana_temporizador,
        ).pack(side="left", padx=6)
        tk.Button(
            frame_acciones_sim,
            text="👥 Pirámide Demográfica",
            bg="#16a085",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.abrir_ventana_piramide,
        ).pack(side="left", padx=6)
        tk.Button(
            frame_acciones_sim,
            text="🪟 Mostrar Todas las Ventanas",
            bg="#2980b9",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self.abrir_todas_ventanas,
        ).pack(side="left", padx=6)

        self.btn_guardar = tk.Button(
            frame_acciones_sim,
            text="💾 Guardar Partida",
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
        """Renderiza gráficas vectoriales en los Canvas de las ventanas independientes."""
        if not self.simulador:
            return

        # 1) Gráfica de evolución del IPC
        if (
                self.ventana_ipc
                and self.ventana_ipc.winfo_exists()
                and self.canvas_ipc
                and self.canvas_ipc.winfo_exists()
        ):
            canvas = self.canvas_ipc
            canvas.delete("all")
            ancho_canvas = max(260, canvas.winfo_width())
            alto_canvas = max(200, canvas.winfo_height())
            canvas.create_text(
                ancho_canvas / 2,
                18,
                text="Evolución del IPC",
                font=("Arial", 13, "bold"),
                fill="#2c3e50",
            )

            hist_ipc = self.simulador.historial_ipc
            hist_anios = self.simulador.historial_anios
            min_ipc = min(90.0, min(hist_ipc) - 5.0)
            max_ipc = max(110.0, max(hist_ipc) + 5.0)
            rango_ipc = max(1.0, max_ipc - min_ipc)

            m_izq, m_der, m_sup, m_inf = 58, ancho_canvas - 26, 46, alto_canvas - 50
            w_plot = max(1, m_der - m_izq)
            h_plot = max(1, m_inf - m_sup)

            canvas.create_text(
                m_izq,
                m_sup - 12,
                text="Índice (base 100)",
                font=("Arial", 8, "italic"),
                anchor="w",
                fill="#7f8c8d",
            )
            canvas.create_text(
                m_izq + w_plot / 2,
                alto_canvas - 12,
                text="Año",
                font=("Arial", 8, "italic"),
                fill="#7f8c8d",
            )

            canvas.create_line(m_izq, m_sup, m_izq, m_inf, fill="#2c3e50", width=2)
            canvas.create_line(m_izq, m_inf, m_der, m_inf, fill="#2c3e50", width=2)

            for i in range(5):
                valor = max_ipc - rango_ipc * i / 4
                y = m_sup + h_plot * i / 4
                canvas.create_line(m_izq, y, m_der, y, fill="#dfe6e9", dash=(3, 3))
                canvas.create_line(m_izq - 4, y, m_izq, y, fill="#2c3e50")
                canvas.create_text(
                    m_izq - 8, y, text=f"{valor:.0f}", anchor="e", font=("Arial", 8)
                )

            n_puntos = len(hist_ipc)
            paso_etiqueta = max(1, int(n_puntos / max(2, w_plot // 55)))
            puntos = []
            for i, valor in enumerate(hist_ipc):
                x = m_izq if n_puntos == 1 else m_izq + i * w_plot / (n_puntos - 1)
                y = m_inf - (valor - min_ipc) * h_plot / rango_ipc
                puntos.append((x, y))
                if i % paso_etiqueta == 0 or i == n_puntos - 1:
                    canvas.create_line(x, m_inf, x, m_inf + 4, fill="#2c3e50")
                    anio_lbl = (
                        hist_anios[i]
                        if i < len(hist_anios)
                        else config.ANIO_INICIAL + i * config.PASO_ANIOS
                    )
                    canvas.create_text(x, m_inf + 15, text=str(anio_lbl), font=("Arial", 8))

            for i in range(len(puntos) - 1):
                canvas.create_line(*puntos[i], *puntos[i + 1], fill="#2980b9", width=3)
            for x, y in puntos:
                canvas.create_oval(
                    x - 3.5, y - 3.5, x + 3.5, y + 3.5, fill="#2980b9", outline="white"
                )

        # 2) Gráfica de análisis de rentabilidad neta
        if (
                self.ventana_rentabilidad
                and self.ventana_rentabilidad.winfo_exists()
                and self.canvas_rentabilidad
                and self.canvas_rentabilidad.winfo_exists()
        ):
            canvas = self.canvas_rentabilidad
            canvas.delete("all")
            todas_rentabilidades = [
                r for emp in self.simulador.empresas for r in emp.historial_rentabilidad
                                   ] or [0.0]
            max_r = max(20.0, max(todas_rentabilidades))
            min_r = min(-20.0, min(todas_rentabilidades))
            rango = max(1.0, max_r - min_r)

            ancho_canvas = max(320, canvas.winfo_width())
            alto_canvas = max(220, canvas.winfo_height())

            canvas.create_text(
                ancho_canvas / 2,
                16,
                text="Análisis de Rentabilidad Neta",
                font=("Arial", 12, "bold"),
                fill="#2c3e50",
            )

            # Leyenda dinámica de colores por empresa
            m_izq = 58
            x_ley = m_izq
            y_ley = 36
            for emp in self.simulador.empresas:
                etiqueta = f"{emp.nombre} (X)" if emp.quebrada else emp.nombre
                ancho_item = max(85, len(etiqueta) * 7 + 26)
                if x_ley + ancho_item > ancho_canvas - 20 and x_ley > m_izq:
                    x_ley = m_izq
                    y_ley += 16
                canvas.create_rectangle(
                    x_ley, y_ley - 5, x_ley + 10, y_ley + 5, fill=emp.color, outline=""
                )
                canvas.create_text(
                    x_ley + 15,
                    y_ley,
                    text=etiqueta,
                    anchor="w",
                    font=("Arial", 8, "bold"),
                    fill="#7f8c8d" if emp.quebrada else "#2c3e50",
                )
                x_ley += ancho_item

            m_sup = y_ley + 24
            m_inf = alto_canvas - 50
            w_r = max(1, ancho_canvas - m_izq - 26)
            h_r = max(1, m_inf - m_sup)

            canvas.create_text(
                m_izq,
                m_sup - 10,
                text="Rentabilidad (%)",
                font=("Arial", 8, "italic"),
                anchor="w",
                fill="#7f8c8d",
            )
            canvas.create_text(
                m_izq + w_r / 2,
                alto_canvas - 12,
                text="Línea de Tiempo (Años)",
                font=("Arial", 8, "italic"),
                fill="#7f8c8d",
            )

            canvas.create_line(m_izq, m_sup, m_izq, m_inf, fill="#2c3e50", width=2)
            canvas.create_line(m_izq, m_inf, m_izq + w_r, m_inf, fill="#2c3e50", width=2)

            num_marcas = 4
            for i in range(num_marcas + 1):
                val = max_r - (i * (rango / num_marcas))
                y_pos = m_sup + (i * (h_r / num_marcas))
                canvas.create_line(m_izq - 5, y_pos, m_izq, y_pos, fill="#2c3e50")
                canvas.create_text(
                    m_izq - 8, y_pos, text=f"{val:.0f}%", font=("Arial", 8), anchor="e"
                )
                canvas.create_line(
                    m_izq, y_pos, m_izq + w_r, y_pos, fill="#dfe6e9", dash=(2, 2)
                )

            y_cero = m_sup + h_r - ((0 - min_r) / rango) * h_r
            if m_sup <= y_cero <= m_inf:
                canvas.create_line(
                    m_izq, y_cero, m_izq + w_r, y_cero, fill="#2c3e50", dash=(4, 4), width=2
                )

            # Eje X basado siempre en el histórico global de años, nunca en empresas[0]
            hist_anios = self.simulador.historial_anios
            num_puntos_global = max(
                1,
                len(hist_anios),
                max(len(emp.historial_rentabilidad) for emp in self.simulador.empresas),
            )
            paso_etiqueta = max(1, int(num_puntos_global / max(2, w_r // 55)))
            for i in range(num_puntos_global):
                anio = (
                    hist_anios[i]
                    if i < len(hist_anios)
                    else config.ANIO_INICIAL + (i * config.PASO_ANIOS)
                )
                x_pos = (
                    m_izq
                    if num_puntos_global == 1
                    else m_izq + i * (w_r / (num_puntos_global - 1))
                )
                if i % paso_etiqueta == 0 or i == num_puntos_global - 1:
                    canvas.create_line(x_pos, m_inf, x_pos, m_inf + 5, fill="#2c3e50")
                    canvas.create_text(x_pos, m_inf + 15, text=str(anio), font=("Arial", 8))

            for emp in self.simulador.empresas:
                puntos = []
                for i, r in enumerate(emp.historial_rentabilidad):
                    x = (
                        m_izq
                        if num_puntos_global == 1
                        else m_izq + i * (w_r / (num_puntos_global - 1))
                    )
                    y = m_sup + h_r - ((r - min_r) / rango) * h_r
                    puntos.append((x, y))

                for i in range(len(puntos) - 1):
                    canvas.create_line(
                        puntos[i][0],
                        puntos[i][1],
                        puntos[i + 1][0],
                        puntos[i + 1][1],
                        fill=emp.color,
                        width=2,
                    )
                for idx_p, (px, py) in enumerate(puntos):
                    if emp.quebrada and idx_p == len(puntos) - 1:
                        canvas.create_line(
                            px - 5, py - 5, px + 5, py + 5, fill=emp.color, width=2.5
                        )
                        canvas.create_line(
                            px - 5, py + 5, px + 5, py - 5, fill=emp.color, width=2.5
                        )
                    elif idx_p > 0 or len(puntos) == 1:
                        canvas.create_oval(
                            px - 3, py - 3, px + 3, py + 3, fill=emp.color, outline="white"
                        )

        if self.ventana_piramide and self.ventana_piramide.winfo_exists():
            self.dibujar_piramide_canvas()

    def dibujar_piramide_canvas(self):
        if not self.simulador or not self.canvas_piramide:
            return
        if not self.ventana_piramide or not self.ventana_piramide.winfo_exists():
            return

        canvas = self.canvas_piramide
        canvas.delete("all")
        ancho = max(320, canvas.winfo_width())
        alto = max(300, canvas.winfo_height())
        cohortes = self.simulador.cohortes
        total = int(sum(cohortes))
        margen_izq, margen_der = 86, 24
        margen_sup, margen_inf = 80, alto - 42
        centro_x = margen_izq + (ancho - margen_izq - margen_der) / 2
        medio_ancho = (ancho - margen_izq - margen_der) / 2
        escala_max = max(500.0, max(cohortes) / 2)
        escala_max = ((int(escala_max * 1.1 / 500) + 1) * 500)

        canvas.create_text(
            ancho / 2,
            20,
            text=f"Pirámide Demográfica - Año {self.simulador.año_actual} "
            f"(Total: {total:,} hab.)",
            font=("Arial", 13, "bold"),
            fill="#2c3e50",
        )

        # Leyenda adaptable en 1 o 2 filas según ancho disponible
        items_leyenda = [
            ("#2980b9", "Hombres", "#2c3e50", ("Arial", 9)),
            ("#16a085", "Mujeres", "#2c3e50", ("Arial", 9)),
            ("#d4efdf", "25-29: emancipación", "#1e8449", ("Arial", 9, "bold")),
            ("#fadbd8", "70-85+: viviendas liberadas", "#c0392b", ("Arial", 9, "bold")),
        ]
        x_ley, y_ley = margen_izq, 44
        for color_caja, texto, color_txt, fuente in items_leyenda:
            ancho_item = len(texto) * 7 + 28
            if x_ley + ancho_item > ancho - margen_der and x_ley > margen_izq:
                x_ley = margen_izq
                y_ley += 18
            canvas.create_rectangle(x_ley, y_ley - 6, x_ley + 12, y_ley + 6, fill=color_caja, outline="")
            canvas.create_text(x_ley + 17, y_ley, text=texto, anchor="w", font=fuente, fill=color_txt)
            x_ley += ancho_item

        margen_sup = max(margen_sup, y_ley + 18)
        alto_franja = (margen_inf - margen_sup) / len(cohortes)

        for marca in (-escala_max, -escala_max / 2, 0, escala_max / 2, escala_max):
            x = centro_x + (marca / escala_max) * medio_ancho
            canvas.create_line(x, margen_sup, x, margen_inf, fill="#dfe6e9", dash=(3, 3))
            canvas.create_text(x, margen_inf + 16, text=f"{int(abs(marca)):,}", font=("Arial", 8))

        canvas.create_rectangle(
            margen_izq,
            margen_inf - 6 * alto_franja,
            ancho - margen_der,
            margen_inf - 5 * alto_franja,
            fill="#e8f8f5",
            outline="",
        )
        canvas.create_rectangle(
            margen_izq,
            margen_inf - 18 * alto_franja,
            ancho - margen_der,
            margen_inf - 14 * alto_franja,
            fill="#fdedec",
            outline="",
        )
        canvas.create_line(centro_x, margen_sup, centro_x, margen_inf, fill="#2c3e50", width=2)

        etiquetas = self.simulador.etiquetas_cohortes()
        for indice, poblacion in enumerate(cohortes):
            y = margen_inf - (indice + 0.5) * alto_franja
            mitad_barra = (poblacion / 2 / escala_max) * medio_ancho
            canvas.create_rectangle(
                centro_x - mitad_barra,
                y - alto_franja * 0.38,
                centro_x,
                y + alto_franja * 0.38,
                fill="#2980b9",
                outline="#1b4f72",
            )
            canvas.create_rectangle(
                centro_x,
                y - alto_franja * 0.38,
                centro_x + mitad_barra,
                y + alto_franja * 0.38,
                fill="#16a085",
                outline="#0e6251",
            )
            color = "#1e8449" if indice == 5 else "#c0392b" if indice >= 14 else "#2c3e50"
            fuente = ("Arial", 9, "bold") if indice == 5 or indice >= 14 else ("Arial", 9)
            canvas.create_text(
                margen_izq - 8, y, text=etiquetas[indice], anchor="e", font=fuente, fill=color
            )

    def actualizar_pantalla(self):
        """Refresca los datos informativos y de balances del turno."""
        todas_quebradas = all(emp.quebrada for emp in self.simulador.empresas)
        if self.simulador.turno_actual >= config.MAX_TURNOS or todas_quebradas:
            self.timer_activo = False
            self._cancelar_loop_temporizador()
            self.dibujar_graficas()
            self._actualizar_vista_temporizador()
            if todas_quebradas and self.simulador.turno_actual < config.MAX_TURNOS:
                messagebox.showinfo(
                    "Fin anticipado",
                    "Todas las empresas han quebrado. Se mostrará el resumen final.",
                )
            self.mostrar_pantalla_final()
            return

        demanda_neta, _ = self.simulador.estimar_demanda_y_costes()
        info = (
            f"--- AÑO {self.simulador.año_actual} "
            f"(Turno {self.simulador.turno_actual + 1}/{config.MAX_TURNOS}) ---\n"
        )
        info += (
            f"Población: {int(sum(self.simulador.cohortes)):,} | "
            f"Poder Adq: {self.simulador.poder_adquisitivo:.2f} | "
            f"IPC: {self.simulador.ipc_actual:.1f}\n"
        )
        info += f"DEMANDA NETA: {demanda_neta:,} casas\n"
        info += (
            f"Costes base/unidad: Baja {self.simulador.costes_actuales['Baja']:,.0f}€ | "
            f"Media {self.simulador.costes_actuales['Media']:,.0f}€ | "
            f"Alta {self.simulador.costes_actuales['Alta']:,.0f}€"
        )

        self.lbl_info_mercado.config(text=info)
        self.dibujar_graficas()

        self.lbl_aviso_noticia.config(
            text=f"📰 NOTICIA DEL TURNO: {self.simulador.evento_anunciado[0].upper()}"
        )

        for fila in self.filas_empresas:
            emp = fila["empresa"]
            if emp.quebrada:
                fila["lbl_nombre"].config(
                    text=f"❌ {emp.nombre}\nQUEBRADA / ELIMINADA",
                    fg="#7f8c8d",
                )
                fila["lbl_cap"].config(text=f"{emp.dinero:,.0f} €", fg="#c0392b")
                fila["var_b"].set("0")
                fila["var_m"].set("0")
                fila["var_a"].set("0")
                for ent in fila["entries"]:
                    ent.config(state="disabled")
            else:
                sub_text = (
                    f"🏢 {emp.nombre}\nStock: {emp.stock_b}B | {emp.stock_m}M | {emp.stock_a}A"
                )
                if emp.turnos_negativo > 0:
                    sub_text += (
                        f"\n⚠️ Capital negativo "
                        f"({emp.turnos_negativo}/{config.TURNOS_NEGATIVO_QUIEBRA})"
                    )
                if emp.prestamo_pendiente > 0:
                    sub_text += f"\n💳 Préstamo pendiente: {emp.prestamo_pendiente:,.0f}€"

                fila["lbl_nombre"].config(text=sub_text, fg=emp.color)
                fila["lbl_cap"].config(
                    text=f"{emp.dinero:,.0f} €",
                    fg="#c0392b" if emp.dinero < 0 else "#27ae60",
                )
                fila["var_b"].set("0")
                fila["var_m"].set("0")
                fila["var_a"].set("0")
        self._sincronizar_bloqueo_casillas()
        self._actualizar_vista_temporizador()

    def procesar_turno_completo(self):
        """Valida y procesa las decisiones de construcción y ejecuta la lógica económica del turno."""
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

            try:
                self.simulador.validar_decision_construccion(emp, b, m, a)
            except ValueError as err:
                messagebox.showwarning("Límite de crédito excedido", str(err))
                return

            decisiones.append((emp, b, m, a))

        self.timer_activo = False
        self._cancelar_loop_temporizador()
        for emp, b, m, a in decisiones:
            self.simulador.aplicar_decision_construccion(emp, b, m, a)

        log = self.simulador.resolver_mercado()
        self.txt_log.config(state="normal")
        self.txt_log.insert(tk.END, log + "\n")
        self.txt_log.see(tk.END)
        self.txt_log.config(state="disabled")

        self.actualizar_pantalla()
        if (
            self.simulador.turno_actual < config.MAX_TURNOS
            and not all(emp.quebrada for emp in self.simulador.empresas)
        ):
            self.reiniciar_temporizador_nuevo_turno()

    def _mostrar_figura_matplotlib(self, titulo, figura):
        """Muestra una figura de Matplotlib en una ventana Tkinter sin bloquear el bucle GUI."""
        try:
            from matplotlib.backends.backend_tkagg import (
                FigureCanvasTkAgg,
                NavigationToolbar2Tk,
            )

            ventana = tk.Toplevel(self.root)
            ventana.title(titulo)
            ventana.geometry("1080x700")
            ventana.configure(bg="white")
            self.ventanas_figuras_finales.append(ventana)

            canvas = FigureCanvasTkAgg(figura, master=ventana)
            canvas.draw()
            toolbar = NavigationToolbar2Tk(canvas, ventana)
            toolbar.update()
            canvas.get_tk_widget().pack(fill="both", expand=True)
        except Exception as err:
            messagebox.showerror("Error gráfico", f"No se pudo mostrar la gráfica:\n{err}")

    def mostrar_pantalla_final(self):
        """Guarda las gráficas y presenta el ranking final de la simulación."""
        self.timer_activo = False
        self._cancelar_loop_temporizador()
        self._cerrar_ventana_temporizador()

        # Actualizar cabecera superior para no mostrar un evento/turno futuro inexistente
        if self.lbl_aviso_noticia and self.lbl_aviso_noticia.winfo_exists():
            self.lbl_aviso_noticia.config(
                text="🏁 SIMULACIÓN FINALIZADA — RESUMEN Y CLASIFICACIÓN FINAL",
                fg="#1e8449",
                bg="#d4efdf",
            )
        if self.lbl_info_mercado and self.lbl_info_mercado.winfo_exists():
            resumen_macro = (
                f"--- CIERRE AÑO {self.simulador.año_actual} "
                f"({self.simulador.turno_actual} turnos completados) ---\n"
                f"Población Final: {int(sum(self.simulador.cohortes)):,} hab. | "
                f"Poder Adquisitivo Final: {self.simulador.poder_adquisitivo:.2f} | "
                f"IPC Final: {self.simulador.ipc_actual:.1f}"
            )
            self.lbl_info_mercado.config(text=resumen_macro)

        marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_foto_dinero = f"historial_dinero_{marca_tiempo}.png"
        nombre_foto_piramide = (
            f"piramide_demografica_{self.simulador.año_actual}_{marca_tiempo}.png"
        )
        try:
            ruta_dinero = graficar_historial_dinero(
                self.simulador,
                guardar_imagen=True,
                nombre_archivo=nombre_foto_dinero,
                mostrar_grafico=False,
            )
            ruta_piramide = graficar_piramide_demografica(
                self.simulador,
                guardar_imagen=True,
                nombre_archivo=nombre_foto_piramide,
                mostrar_grafico=False,
            )
            texto_fotos = (
                f"📸 Gráficas guardadas automáticamente:\n"
                f"• Capital: {os.path.abspath(ruta_dinero)}\n"
                f"• Pirámide: {os.path.abspath(ruta_piramide)}"
            )
            color_fotos = "#27ae60"
        except Exception as error:
            texto_fotos = f"⚠️ No se pudieron guardar automáticamente las gráficas: {error}"
            color_fotos = "#c0392b"

        self.panel_central.destroy()
        self.panel_inferior.destroy()

        panel_resumen = tk.Frame(self.root, bg=config.COLOR_FONDO)
        panel_resumen.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(
            panel_resumen,
            text=f"🏆 FIN DE LA SIMULACIÓN ({self.simulador.turno_actual * config.PASO_ANIOS} AÑOS) 🏆",
            font=("Arial", 18, "bold"),
            bg=config.COLOR_FONDO,
        ).pack(pady=10)

        tk.Label(
            panel_resumen,
            text=texto_fotos,
            font=("Arial", 10, "italic"),
            bg=config.COLOR_FONDO,
            fg=color_fotos,
            justify="left",
        ).pack(pady=5)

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

            tk.Label(frame_tabla, text=f"{i + 1}", bg="white").grid(row=i + 1, column=0)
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
            text="📈 Ver gráfico de capital",
            font=("Arial", 11, "bold"),
            bg="#8e44ad",
            fg="white",
            command=lambda: self._mostrar_figura_matplotlib(
                "Evolución del Capital", crear_figura_historial_dinero(self.simulador)
            ),
        ).pack(side="left", padx=6)
        tk.Button(
            frame_botones,
            text="👥 Ver pirámide final",
            font=("Arial", 11, "bold"),
            bg="#16a085",
            fg="white",
            command=lambda: self._mostrar_figura_matplotlib(
                "Pirámide Demográfica Final", crear_figura_piramide_demografica(self.simulador)
            ),
        ).pack(side="left", padx=6)
        tk.Button(
            frame_botones,
            text="📄 Exportar Informe Final (TXT)",
            font=("Arial", 12, "bold"),
            bg="#2980b9",
            fg="white",
            command=self.exportar_informe,
        ).pack(side="left", padx=10)
        tk.Button(
            frame_botones,
            text="🔄 Jugar de Nuevo",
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