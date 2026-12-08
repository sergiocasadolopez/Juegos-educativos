"""Paquete del Simulador de Mercado Inmobiliario Avanzado."""

if __package__:
    from .main import main
    from .graficas import graficar_historial_dinero, graficar_piramide_demografica
    from .simulador import Constructora, GestorPartidas, SimuladorInmobiliario
    from .ui import AplicacionGUI
else:
    from main import main
    from graficas import graficar_historial_dinero, graficar_piramide_demografica
    from simulador import Constructora, GestorPartidas, SimuladorInmobiliario
    from ui import AplicacionGUI

__all__ = [
    "AplicacionGUI",
    "Constructora",
    "GestorPartidas",
    "SimuladorInmobiliario",
    "graficar_historial_dinero",
    "graficar_piramide_demografica",
    "main",
]

if __name__ == "__main__":
    main()
