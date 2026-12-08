"""Gráficas de cierre del Simulador de Mercado Inmobiliario."""

from datetime import datetime

try:
    from . import config
except ImportError:
    import config


def crear_figura_historial_dinero(simulador):
    """Construye la figura de Matplotlib con el capital disponible por constructora."""
    from matplotlib.figure import Figure
    import matplotlib.ticker as mticker

    fig = Figure(figsize=(12, 6.5), dpi=100)
    ax = fig.add_subplot(111)

    for empresa in simulador.empresas:
        n_puntos = len(empresa.historial_dinero)
        if len(simulador.historial_anios) >= n_puntos:
            anios = simulador.historial_anios[:n_puntos]
        else:
            anios = [
                config.ANIO_INICIAL + i * config.PASO_ANIOS
                for i in range(n_puntos)
            ]
        etiqueta = f"{empresa.nombre} (Quebrada)" if empresa.quebrada else empresa.nombre
        ax.plot(
            anios,
            empresa.historial_dinero,
            marker="o",
            color=empresa.color,
            label=etiqueta,
            linewidth=2.5,
        )
        if empresa.quebrada and anios:
            ax.scatter(
                [anios[-1]],
                [empresa.historial_dinero[-1]],
                marker="x",
                s=110,
                linewidths=2.5,
                color=empresa.color,
                zorder=5,
            )

    ax.set_title(
        "Evolución del Capital Disponible de las Constructoras",
        fontsize=15,
        fontweight="bold",
    )
    ax.set_xlabel("Año", fontsize=13)
    ax.set_ylabel("Dinero (€)", fontsize=13)
    ax.grid(True, linestyle="--", alpha=0.6)
    ax.axhline(0, color="red", linestyle=":", alpha=0.7, label="Límite de Bancarrota")
    ax.legend(loc="best", frameon=True, shadow=True, facecolor="white", edgecolor="gray")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, pos: f"{x:,.0f}€"))
    fig.tight_layout()
    return fig


def graficar_historial_dinero(
        simulador, guardar_imagen=True, nombre_archivo=None, mostrar_grafico=False
):
    """Genera el gráfico histórico del capital disponible por constructora."""
    if not nombre_archivo:
        marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"historial_dinero_{marca_tiempo}.png"

    fig = crear_figura_historial_dinero(simulador)

    if guardar_imagen:
        fig.savefig(nombre_archivo, dpi=300)
    if mostrar_grafico:
        import matplotlib.pyplot as plt

        # Para uso interactivo fuera de Tkinter se vincula a un gestor pyplot
        dummy = plt.figure()
        manager = dummy.canvas.manager
        manager.canvas.figure = fig
        fig.set_canvas(manager.canvas)
        plt.show()
    return nombre_archivo


def crear_figura_piramide_demografica(simulador):
    """Construye la figura de Matplotlib con la pirámide demográfica."""
    from matplotlib.figure import Figure
    from matplotlib.patches import Patch
    import matplotlib.ticker as mticker

    etiquetas = simulador.etiquetas_cohortes()
    posiciones = list(range(len(simulador.cohortes)))
    hombres = [-cohorte / 2 for cohorte in simulador.cohortes]
    mujeres = [cohorte / 2 for cohorte in simulador.cohortes]
    poblacion_total = int(sum(simulador.cohortes))
    demanda_neta, casas_liberadas = simulador.estimar_demanda_y_costes()

    fig = Figure(figsize=(10.5, 7.5), dpi=100)
    ax = fig.add_subplot(111)
    ax.axhspan(4.5, 5.5, color="#d4efdf", alpha=0.7, zorder=0)
    ax.axhspan(13.5, 17.5, color="#fadbd8", alpha=0.65, zorder=0)
    ax.barh(posiciones, hombres, height=0.78, color="#2980b9", edgecolor="#1b4f72")
    ax.barh(posiciones, mujeres, height=0.78, color="#16a085", edgecolor="#0e6251")
    ax.axvline(0, color="#2c3e50", linewidth=1.3, zorder=4)
    ax.grid(axis="x", linestyle="--", alpha=0.5, zorder=1)

    max_lado = max(500.0, max(simulador.cohortes) / 2)
    limite_x = ((int(max_lado * 1.15 / 500) + 1) * 500)
    ax.set_xlim(-limite_x, limite_x)
    ax.set_yticks(posiciones)
    ax.set_yticklabels(etiquetas, fontsize=10)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, pos: f"{int(abs(x)):,}"))
    for indice, etiqueta in enumerate(ax.get_yticklabels()):
        if indice == 5:
            etiqueta.set_color("#1e8449")
            etiqueta.set_fontweight("bold")
        elif indice >= 14:
            etiqueta.set_color("#c0392b")
            etiqueta.set_fontweight("bold")

    ax.set_title(
        f"Pirámide Demográfica - Año {simulador.ano_actual}\n"
        f"Población Total: {poblacion_total:,} hab. | "
        f"Demanda Neta: {demanda_neta:,} casas | Liberadas: {casas_liberadas:,}",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Población por sexo (habitantes)", fontsize=12)
    ax.set_ylabel("Tramo de edad (años)", fontsize=12)
    leyenda = [
        Patch(facecolor="#2980b9", edgecolor="#1b4f72", label="Hombres (50%)"),
        Patch(facecolor="#16a085", edgecolor="#0e6251", label="Mujeres (50%)"),
        Patch(facecolor="#d4efdf", edgecolor="#1e8449", label="25-29: Emancipación (Demanda)"),
        Patch(facecolor="#fadbd8", edgecolor="#c0392b", label="70-85+: Defunción (Oferta liberada)"),
    ]
    ax.legend(handles=leyenda, loc="upper right", frameon=True, facecolor="white", edgecolor="gray")
    fig.tight_layout()
    return fig


def graficar_piramide_demografica(
        simulador, guardar_imagen=True, nombre_archivo=None, mostrar_grafico=False
):
    """Genera una pirámide demográfica con los tramos clave del modelo resaltados."""
    if not nombre_archivo:
        marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_archivo = f"piramide_demografica_{simulador.ano_actual}_{marca_tiempo}.png"

    fig = crear_figura_piramide_demografica(simulador)

    if guardar_imagen:
        fig.savefig(nombre_archivo, dpi=300)
    if mostrar_grafico:
        import matplotlib.pyplot as plt

        dummy = plt.figure()
        manager = dummy.canvas.manager
        manager.canvas.figure = fig
        fig.set_canvas(manager.canvas)
        plt.show()
    return nombre_archivo