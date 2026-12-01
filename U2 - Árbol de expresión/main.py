"""Punto de entrada de la aplicación local."""

import tkinter as tk

from app import Laboratorio


def main():
    raiz = tk.Tk()
    Laboratorio(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
