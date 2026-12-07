"""Paquete del Simulador de Pesca Escolar."""

from .main import main
from .simulador import Alumno, SimuladorPesca
from .ui import AplicacionGUI

__all__ = [
    "Alumno",
    "AplicacionGUI",
    "SimuladorPesca",
    "main",
]
