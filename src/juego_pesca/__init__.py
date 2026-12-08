"""Paquete del Simulador de Pesca Escolar."""

if __package__:
    from .main import main
    from .simulador import Alumno, SimuladorPesca
    from .ui import AplicacionGUI
else:
    from main import main
    from simulador import Alumno, SimuladorPesca
    from ui import AplicacionGUI

__all__ = [
    "Alumno",
    "AplicacionGUI",
    "SimuladorPesca",
    "main",
]

if __name__ == "__main__":
    main()
