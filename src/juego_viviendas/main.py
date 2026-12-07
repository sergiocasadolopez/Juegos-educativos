"""
Punto de entrada principal del Simulador de Mercado Inmobiliario Avanzado.
"""

import tkinter as tk

try:
    from .ui import AplicacionGUI
except ImportError:
    from ui import AplicacionGUI


def main():
    """Inicializa la ventana raíz de Tkinter y lanza la interfaz gráfica."""
    root = tk.Tk()
    AplicacionGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
