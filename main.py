"""Punto de entrada de la aplicacion de aforo vehicular."""

from pathlib import Path
import tkinter as tk

from aforo.gui import AforoApp


def main() -> None:
    root = tk.Tk()
    AforoApp(root, Path(__file__).resolve().parent)
    root.mainloop()


if __name__ == "__main__":
    main()
