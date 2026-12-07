"""Paquete del Simulador de Pesca Escolar."""

from .simulador import Alumno, SimuladorPesca

__all__ = [
    "Alumno",
    "AplicacionGUI",
    "SimuladorPesca",
    "main",
]


def __getattr__(name):
    if name == "AplicacionGUI":
        from .ui import AplicacionGUI

        return AplicacionGUI
    if name == "main":
        from .main import main

        return main
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
