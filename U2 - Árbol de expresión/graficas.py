"""Diagramas y curvas de la aplicación de escritorio, dibujados con Tk."""

import math
import tkinter as tk
from tkinter import ttk

from expresiones import a_texto


FONDO = "#f5f4f9"
PAPEL = "#ffffff"
TINTA = "#211b2e"
GRIS = "#625a73"
BORDE = "#e6e1ed"
VIOLETA = "#6036bb"
ACENTO_OSCURO = "#48249d"
LAVANDA = "#f1ebfd"
VERDE = "#167569"
LIENZO = "#fcfbfe"
FUENTE = "Segoe UI"
MONO = "Consolas"


def formato(valor, cifras=6):
    if valor is None or not math.isfinite(valor):
        return "—"
    if valor == 0:
        return "0"
    if abs(valor) < 10 ** -cifras or abs(valor) >= 10 ** cifras:
        return f"{valor:.{min(cifras, 3)}e}"
    return f"{valor:.{cifras}f}".rstrip("0").rstrip(".")


class DibujoArbol(ttk.Frame):
    def __init__(self, padre):
        super().__init__(padre, style="Panel.TFrame")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.lienzo = tk.Canvas(self, bg=LIENZO, height=225, highlightthickness=1,
                                highlightbackground=BORDE, takefocus=True)
        self.lienzo.grid(row=0, column=0, sticky="nsew")
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.lienzo.xview)
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.lienzo.yview)
        horizontal.grid(row=1, column=0, sticky="ew")
        vertical.grid(row=0, column=1, sticky="ns")
        self.lienzo.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
        self.lienzo.bind("<Configure>", self._ajustar)
        self.lienzo.bind("<ButtonPress-1>", self._agarrar)
        self.lienzo.bind("<B1-Motion>", lambda evento: self.lienzo.scan_dragto(evento.x, evento.y, gain=1))
        self.lienzo.bind("<MouseWheel>", lambda evento: self.lienzo.yview_scroll(-evento.delta // 120, "units"))
        self.lienzo.bind("<Shift-MouseWheel>", lambda evento: self.lienzo.xview_scroll(-evento.delta // 120, "units"))
        self.lienzo.bind("<Left>", lambda _: self.lienzo.xview_scroll(-1, "units"))
        self.lienzo.bind("<Right>", lambda _: self.lienzo.xview_scroll(1, "units"))
        self.lienzo.bind("<Up>", lambda _: self.lienzo.yview_scroll(-1, "units"))
        self.lienzo.bind("<Down>", lambda _: self.lienzo.yview_scroll(1, "units"))
        self.arbol = None
        self.animaciones = []

    def _agarrar(self, evento):
        self.lienzo.focus_set()
        self.lienzo.scan_mark(evento.x, evento.y)

    def mostrar(self, arbol):
        self.arbol = arbol
        self._dibujar(animar=True)

    def _ajustar(self, _evento):
        self._dibujar()

    def _dibujar(self, animar=False):
        c = self.lienzo
        for animacion in self.animaciones:
            self.after_cancel(animacion)
        self.animaciones.clear()
        c.delete("all")
        if self.arbol is None:
            return
        simbolos = {"*": "×", "/": "÷", "-": "−", "negativo": "−", "positivo": "+"}
        posiciones = []
        cursor = 0

        def ubicar(nodo, nivel):
            nonlocal cursor
            hijos = [ubicar(hijo, nivel + 1) for hijo in nodo.hijos]
            nombre = formato(nodo.valor) if nodo.tipo == "numero" else str(nodo.valor)
            etiqueta = simbolos.get(nombre, nombre)
            ancho = max(44, 8 * len(etiqueta) + 16)
            if hijos:
                x = (hijos[0][0] + hijos[-1][0]) / 2
            else:
                x = cursor + ancho / 2
                cursor += ancho + 27
            sitio = (x, nivel, ancho, etiqueta, nodo.tipo == "operacion", hijos)
            posiciones.append(sitio)
            return sitio

        raiz = ubicar(self.arbol, 0)
        izquierda = min(x - ancho / 2 for x, _, ancho, *_ in posiciones)
        derecha = max(x + ancho / 2 for x, _, ancho, *_ in posiciones)
        ancho_actual = c.winfo_width()
        alto_actual = c.winfo_height()
        ancho_necesario = derecha - izquierda + 48
        alto_necesario = self.arbol.altura * 59 + 72
        ancho_total = max(ancho_actual, ancho_necesario)
        alto_total = max(alto_actual, alto_necesario)
        desplazar_x = (ancho_total - (derecha - izquierda)) / 2 - izquierda
        desplazar_y = (alto_total - self.arbol.altura * 59) / 2
        c.configure(scrollregion=(0, 0, ancho_total, alto_total))

        for x, nivel, _, _, _, hijos in posiciones:
            y = desplazar_y + nivel * 59
            for hijo, nivel_hijo, *_ in hijos:
                eje_x = desplazar_x + x
                x_hijo = desplazar_x + hijo
                c.create_line(eje_x, y + 16, eje_x, y + 30, x_hijo, y + 30, x_hijo, y + 43,
                              smooth=True, width=2, fill="#b3a3ca", tags=f"nivel{nivel_hijo}")
        for x, nivel, ancho, etiqueta, operacion, _ in posiciones:
            x += desplazar_x
            y = desplazar_y + nivel * 59
            cabecera = nivel == 0 and operacion
            relleno = VIOLETA if cabecera else LAVANDA if operacion else PAPEL
            borde = VIOLETA if cabecera else "#b8a3de" if operacion else "#d9d0e6"
            color = PAPEL if cabecera else ACENTO_OSCURO if operacion else TINTA
            a, b, d, e = x - ancho / 2, y - 16, x + ancho / 2, y + 16
            radio = 7
            c.create_polygon(a, b + radio, a, b, a + radio, b, d - radio, b, d, b, d, b + radio,
                             d, e - radio, d, e, d - radio, e, a + radio, e, a, e, a, e - radio,
                             smooth=True, fill=relleno, outline=borde, width=1, tags=f"nivel{nivel}")
            c.create_text(x, y, text=etiqueta, fill=color, font=(MONO, 11, "bold"), tags=f"nivel{nivel}")

        c.xview_moveto(max(raiz[0] + desplazar_x - ancho_actual / 2, 0) / ancho_total)
        c.yview_moveto(0)
        if animar:
            for nivel in range(1, self.arbol.altura + 1):
                tag = f"nivel{nivel}"
                c.itemconfigure(tag, state="hidden")
                self.animaciones.append(self.after(nivel * 30, lambda t=tag: c.itemconfigure(t, state="normal")))


def _eje(valores):
    minimo, maximo = min(valores), max(valores)
    if minimo == maximo:
        return lambda _: 0.5, [(0.5, minimo)]
    amplitud = maximo - minimo
    if math.isfinite(amplitud):
        situar = lambda valor: (valor - minimo) / amplitud
    else:
        situar = lambda valor: (valor / 2 - minimo / 2) / (maximo / 2 - minimo / 2)
    pasos = (0, 0.25, 0.5, 0.75, 1)
    return situar, [(t, minimo * (1 - t) + maximo * t) for t in pasos]


class DibujoCurvas(tk.Canvas):
    def __init__(self, padre, *, altura=245):
        super().__init__(padre, bg=LIENZO, height=altura, highlightthickness=1, highlightbackground=BORDE)
        self.series = ()
        self.etiquetas = ("x", "y")
        self.mensaje = "No hay valores finitos para graficar."
        self.bind("<Configure>", lambda _evento: self._dibujar())

    def mostrar(self, series, etiquetas=("x", "y"), mensaje="No hay valores finitos para graficar."):
        self.series = series
        self.etiquetas = etiquetas
        self.mensaje = mensaje
        self._dibujar()

    def _dibujar(self):
        self.delete("all")
        ancho, alto = self.winfo_width(), self.winfo_height()
        if ancho < 160 or alto < 90:
            return
        valores_y = [y for puntos, _, _ in self.series for _, y in puntos if y is not None]
        if not valores_y:
            self.create_text(ancho / 2, alto / 2, text=self.mensaje, width=max(ancho - 40, 100),
                             justify="center", fill=GRIS, font=(FUENTE, 10))
            return
        valores_x = [x for puntos, _, _ in self.series for x, _ in puntos]
        eje_x, marcas_x = _eje(valores_x)
        eje_y, marcas_y = _eje(valores_y)
        izquierda, derecha = 74, ancho - 22
        arriba, abajo = 22, alto - 34
        px = lambda t: izquierda + t * (derecha - izquierda)
        py = lambda t: abajo - t * (abajo - arriba)
        for t, etiqueta in marcas_x:
            x = px(t)
            self.create_line(x, arriba, x, abajo, fill=BORDE)
            self.create_text(x, abajo + 12, text=formato(etiqueta, 4), font=(MONO, 9), fill=GRIS)
        for t, etiqueta in marcas_y:
            y = py(t)
            self.create_line(izquierda, y, derecha, y, fill=BORDE)
            self.create_text(izquierda - 6, y, text=formato(etiqueta, 4), anchor="e", font=(MONO, 9), fill=GRIS)
        self.create_line(izquierda, arriba, izquierda, abajo, derecha, abajo, fill="#a89ab9")
        self.create_text(izquierda, arriba - 9, text=self.etiquetas[1], anchor="w", font=(FUENTE, 9), fill=GRIS)
        self.create_text(derecha, alto - 7, text=self.etiquetas[0], anchor="se", font=(FUENTE, 9), fill=GRIS)

        for puntos, color, estilo in self.series:
            tramo = []

            def dibujar_tramo():
                if len(tramo) >= 2:
                    self.create_line(tramo, fill=color, width=2, joinstyle="round", capstyle="round",
                                     dash=(5, 4) if estilo == "punteado" else ())
                elif tramo:
                    x, y = tramo[0]
                    self.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline="")

            for x, y in puntos:
                if y is None:
                    dibujar_tramo()
                    tramo.clear()
                    continue
                punto = (px(eje_x(x)), py(eje_y(y)))
                if estilo == "puntos":
                    x, y = punto
                    self.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline="")
                else:
                    tramo.append(punto)
            dibujar_tramo()


def series_regresion(filas, observadas):
    ordenadas = sorted(filas, key=lambda fila: fila.muestra.x)
    modelo = [(fila.muestra.x, fila.prediccion) for fila in ordenadas]
    referencia = [(fila.muestra.x, fila.muestra.real) for fila in ordenadas]
    if observadas:
        return (modelo, VIOLETA, "linea"), (referencia, VERDE, "puntos")
    return (referencia, VERDE, "punteado"), (modelo, VIOLETA, "linea")
