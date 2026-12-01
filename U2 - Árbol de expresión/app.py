"""Interfaz de escritorio del laboratorio de programación genética."""

from queue import Empty, Queue
import random
import re
from threading import Event, Thread
import tkinter as tk
from tkinter import ttk

from evolucion import Configuracion, EvolucionCancelada, evolucionar
from expresiones import ALTURA_MAXIMA, OPERACIONES, a_texto, analizar, generar, validar_altura
from graficas import (ACENTO_OSCURO, BORDE, FONDO, FUENTE, GRIS, LAVANDA, LIENZO, MONO,
                      PAPEL, TINTA, VERDE, VIOLETA, DibujoArbol, DibujoCurvas, formato, series_regresion)
from regresion import calcular_metricas, comparar, leer_numero, leer_observaciones, muestrear, referencia_en


METRICAS = (("mse", "MSE", "Error cuadrático medio"), ("wmse", "WMSE", "Error cuadrático ponderado"),
            ("rmse", "RMSE", "Raíz del MSE"), ("r2", "R²", "Coeficiente de determinación"))
FUENTE_FUNCION = "Función de referencia"
FUENTE_DATOS = "Observaciones (CSV o TSV)"
AVISO = "#805000"
ERROR = "#9e2f43"


def _entero(texto):
    limpio = texto.strip()
    if not re.fullmatch(r"[+-]?[0-9]+", limpio):
        raise ValueError("Escribe un número entero.")
    try:
        return int(limpio)
    except ValueError as error:
        raise ValueError("Escribe un número entero.") from error


def _estilos(raiz):
    s = ttk.Style(raiz)
    s.theme_use("clam")
    s.configure(".", font=(FUENTE, 10), background=FONDO, foreground=TINTA, bordercolor=BORDE)
    s.configure("Panel.TFrame", background=PAPEL)
    s.configure("Metrica.TFrame", background=LIENZO)
    s.configure("TLabel", foreground=TINTA)
    s.configure("Panel.TLabel", background=PAPEL)
    s.configure("Suave.TLabel", background=PAPEL, foreground=GRIS, font=(FUENTE, 9))
    s.configure("Titulo.TLabel", background=PAPEL, font=(FUENTE, 12, "bold"))
    s.configure("Campo.TLabel", background=PAPEL, font=(FUENTE, 9, "bold"))
    s.configure("Metrica.TLabel", background=LIENZO, foreground=ACENTO_OSCURO, font=(FUENTE, 9, "bold"))
    s.configure("Cifra.TLabel", background=LIENZO, font=(MONO, 16, "bold"))
    s.configure("Detalle.TLabel", background=LIENZO, foreground=GRIS, font=(FUENTE, 8))
    s.configure("TButton", background=PAPEL, foreground=ACENTO_OSCURO, padding=(11, 6), font=(FUENTE, 10, "bold"))
    s.map("TButton", background=[("active", LAVANDA), ("pressed", LAVANDA)], foreground=[("disabled", GRIS)])
    s.configure("Principal.TButton", background=VIOLETA, foreground=PAPEL, bordercolor=VIOLETA, padding=(12, 7))
    s.map("Principal.TButton", background=[("disabled", "#eae5f3"), ("active", ACENTO_OSCURO), ("pressed", ACENTO_OSCURO)],
          foreground=[("disabled", GRIS), ("!disabled", PAPEL)])
    s.configure("TEntry", padding=(6, 5), fieldbackground=PAPEL, insertcolor=TINTA)
    s.configure("TCombobox", padding=(6, 4), fieldbackground=PAPEL, selectforeground=TINTA, selectbackground=PAPEL)
    s.map("TCombobox", fieldbackground=[("readonly", PAPEL)], selectbackground=[("readonly", PAPEL)])
    s.configure("TCheckbutton", background=PAPEL)
    s.configure("TNotebook", background=FONDO, borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", padding=(14, 7), background="#eeebf4", foreground=GRIS, font=(FUENTE, 10, "bold"))
    s.map("TNotebook.Tab", background=[("selected", LAVANDA), ("active", PAPEL)],
          foreground=[("selected", ACENTO_OSCURO)])
    s.configure("Resultados.TNotebook", background=PAPEL)
    s.configure("Treeview", background=PAPEL, fieldbackground=PAPEL, rowheight=26)
    s.configure("Treeview.Heading", background=LAVANDA, foreground=ACENTO_OSCURO, font=(FUENTE, 9, "bold"))
    s.map("Treeview", background=[("selected", LAVANDA)], foreground=[("selected", ACENTO_OSCURO)])
    s.configure("Horizontal.TProgressbar", background=VIOLETA, troughcolor=LAVANDA, bordercolor=BORDE)


class Laboratorio:
    def __init__(self, raiz):
        self.raiz = raiz
        self.raiz.title("Algoritmos evolutivos · Laboratorio de expresiones")
        ancho = min(1160, raiz.winfo_screenwidth() - 40)
        alto = min(775, raiz.winfo_screenheight() - 95)
        raiz.geometry(f"{ancho}x{alto}")
        raiz.minsize(min(860, ancho), min(620, alto))
        raiz.configure(background=FONDO)
        raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        _estilos(raiz)

        self.azar = random.Random()
        self.cola = Queue()
        self.detener = None
        self.resultado = None
        self.historial = []
        self.modelo = tk.StringVar(value="sin(x) + 0.3 * x")
        self.altura = tk.StringVar(value="6")
        self.fuente = tk.StringVar(value=FUENTE_FUNCION)
        self.referencia = tk.StringVar(value="sin(x) + 0.4 * x")
        self.inicio = tk.StringVar(value="-6")
        self.fin = tk.StringVar(value="6")
        self.paso = tk.StringVar(value="0.25")

        cabecera = ttk.Frame(raiz, style="Panel.TFrame", padding=(22, 9))
        cabecera.pack(fill="x")
        tk.Label(cabecera, text="ƒ", bg=VIOLETA, fg=PAPEL, font=(FUENTE, 15, "bold"),
                 padx=10, pady=1).pack(side="left", padx=(0, 10))
        ttk.Label(cabecera, text="Algoritmos evolutivos", style="Titulo.TLabel").pack(side="left")
        ttk.Button(cabecera, text="Biblioteca de operaciones", command=self.biblioteca).pack(side="right")

        area = ttk.Frame(raiz, padding=(20, 11, 20, 13))
        area.pack(fill="both", expand=True)
        ttk.Label(area, text="Laboratorio de expresiones", font=(FUENTE, 23, "bold")).pack(anchor="w")
        ttk.Label(area, text="Interpreta funciones, mide su error y evoluciona modelos de regresión.",
                  foreground=GRIS).pack(anchor="w", pady=(0, 8))
        self.vistas = ttk.Notebook(area)
        self.vistas.pack(fill="both", expand=True)
        self.vistas.enable_traversal()
        self.vista_expresiones = ttk.Frame(self.vistas, padding=(0, 8, 0, 0))
        self.vista_evolucion = ttk.Frame(self.vistas, padding=(0, 8, 0, 0))
        self.vistas.add(self.vista_expresiones, text="Expresiones", underline=0)
        self.vistas.add(self.vista_evolucion, text="Evolución genética", underline=1)
        self._crear_expresiones()
        self._crear_evolucion()
        for variable in (self.modelo, self.altura, self.fuente, self.referencia, self.inicio, self.fin, self.paso):
            variable.trace_add("write", self._cambio)
        raiz.after_idle(self.evaluar)

    @staticmethod
    def _dos_paneles(padre):
        padre.columnconfigure(0, minsize=310)
        padre.columnconfigure(1, weight=1)
        padre.rowconfigure(0, weight=1)
        controles = ttk.Frame(padre, width=310, padding=(13, 13), style="Panel.TFrame")
        controles.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        salida = ttk.Frame(padre)
        salida.grid(row=0, column=1, sticky="nsew")
        return controles, salida

    @staticmethod
    def _campo(padre, titulo, variable, ancho=14, fuente=(FUENTE, 10)):
        grupo = ttk.Frame(padre, style="Panel.TFrame")
        ttk.Label(grupo, text=titulo, style="Campo.TLabel").pack(anchor="w", pady=(0, 3))
        entrada = ttk.Entry(grupo, textvariable=variable, width=ancho, font=fuente)
        entrada.pack(fill="x")
        return grupo, entrada

    @staticmethod
    def _tabla(padre, columnas, *, altura=10):
        caja = ttk.Frame(padre, style="Panel.TFrame")
        caja.pack(fill="both", expand=True)
        caja.columnconfigure(0, weight=1)
        caja.rowconfigure(0, weight=1)
        tabla = ttk.Treeview(caja, columns=[nombre for nombre, _, _ in columnas], show="headings", height=altura)
        tabla.grid(row=0, column=0, sticky="nsew")
        barra = ttk.Scrollbar(caja, orient="vertical", command=tabla.yview)
        barra.grid(row=0, column=1, sticky="ns")
        lateral = ttk.Scrollbar(caja, orient="horizontal", command=tabla.xview)
        lateral.grid(row=1, column=0, sticky="ew")
        tabla.configure(yscrollcommand=barra.set, xscrollcommand=lateral.set)
        for nombre, ancho, ancla in columnas:
            tabla.heading(nombre, text=nombre, anchor=ancla)
            tabla.column(nombre, width=ancho, minwidth=50, anchor=ancla)
        tabla.tag_configure("par", background="#f8f6fc")
        tabla.tag_configure("aviso", foreground=AVISO, background="#fff7e9")
        return tabla

    def _crear_expresiones(self):
        controles, salida = self._dos_paneles(self.vista_expresiones)
        ttk.Label(controles, text="Función del modelo", style="Titulo.TLabel").pack(anchor="w")
        grupo, self.entrada_modelo = self._campo(controles, "Expresión  f(x)", self.modelo, 31, (MONO, 10))
        grupo.pack(fill="x", pady=(8, 0))
        self.entrada_modelo.bind("<Return>", lambda _: self.evaluar())
        ttk.Label(controles, text="Usa x y punto decimal en la fórmula.", style="Suave.TLabel").pack(anchor="w", pady=(3, 5))
        linea = ttk.Frame(controles, style="Panel.TFrame")
        linea.pack(fill="x", pady=(2, 7))
        ttk.Label(linea, text="Altura máxima", style="Campo.TLabel").pack(side="left")
        ttk.Label(linea, text="Raíz en nivel 0", style="Suave.TLabel").pack(side="left", padx=(8, 0))
        ttk.Entry(linea, textvariable=self.altura, width=5).pack(side="right")
        ttk.Button(controles, text="Generar función aleatoria", command=self.aleatoria).pack(fill="x")

        ttk.Separator(controles).pack(fill="x", pady=11)
        ttk.Label(controles, text="Datos de referencia", style="Titulo.TLabel").pack(anchor="w", pady=(0, 6))
        fuente = ttk.Combobox(controles, state="readonly", textvariable=self.fuente, values=(FUENTE_FUNCION, FUENTE_DATOS))
        fuente.pack(fill="x")
        fuente.bind("<<ComboboxSelected>>", self._mostrar_fuente)
        caja = ttk.Frame(controles, style="Panel.TFrame")
        caja.pack(fill="x", pady=(6, 0))
        self.caja_funcion = ttk.Frame(caja, style="Panel.TFrame")
        grupo, _ = self._campo(self.caja_funcion, "Expresión  y(x)", self.referencia, 31, (MONO, 10))
        grupo.pack(fill="x")
        ttk.Label(self.caja_funcion, text="Intervalo de muestreo", style="Campo.TLabel").pack(anchor="w", pady=(7, 4))
        intervalo = ttk.Frame(self.caja_funcion, style="Panel.TFrame")
        intervalo.pack(fill="x")
        for indice, (titulo, variable) in enumerate((("Desde", self.inicio), ("Hasta", self.fin), ("Paso", self.paso))):
            grupo, _ = self._campo(intervalo, titulo, variable, 7)
            intervalo.columnconfigure(indice, weight=1)
            grupo.grid(row=0, column=indice, sticky="ew", padx=(0, 6 if indice < 2 else 0))

        self.caja_datos = ttk.Frame(caja, style="Panel.TFrame")
        ttk.Label(self.caja_datos, text="Columnas x, y y peso opcional", style="Campo.TLabel").pack(anchor="w")
        self.observaciones = tk.Text(self.caja_datos, height=5, width=30, wrap="none", font=(MONO, 10),
                                    bg=PAPEL, fg=TINTA, relief="solid", borderwidth=1, padx=6, pady=4, undo=True)
        self.observaciones.pack(fill="x", pady=(4, 0))
        self.observaciones.insert("1.0", "x,y,peso\n0,1,1\n1,3,3")
        self.observaciones.edit_modified(False)
        self.observaciones.bind("<<Modified>>", self._cambio_datos)
        self._mostrar_fuente()
        ttk.Button(controles, text="Evaluar función", style="Principal.TButton", command=self.evaluar).pack(fill="x", pady=(10, 4))
        self.estado_modelo = ttk.Label(controles, style="Suave.TLabel", wraplength=275)
        self.estado_modelo.pack(anchor="w")

        resultados = ttk.Frame(salida, style="Panel.TFrame", padding=(12, 10))
        resultados.pack(fill="x", pady=(0, 9))
        fila = ttk.Frame(resultados, style="Panel.TFrame")
        fila.pack(fill="x", pady=(0, 7))
        ttk.Label(fila, text="Métricas de regresión", style="Titulo.TLabel").pack(side="left")
        self.pares = ttk.Label(fila, style="Suave.TLabel", foreground=VERDE)
        self.pares.pack(side="right")
        tarjetas = ttk.Frame(resultados, style="Panel.TFrame")
        tarjetas.pack(fill="x")
        self.cifras = {}
        self.razones = {}
        for columna, (clave, nombre, detalle) in enumerate(METRICAS):
            tarjetas.columnconfigure(columna, weight=1, uniform="metrica")
            tarjeta = ttk.Frame(tarjetas, style="Metrica.TFrame", padding=(7, 5))
            tarjeta.grid(row=0, column=columna, padx=(0, 5 if columna < 3 else 0), sticky="nsew")
            ttk.Label(tarjeta, text=nombre, style="Metrica.TLabel").pack(anchor="w")
            self.cifras[clave] = ttk.Label(tarjeta, text="—", style="Cifra.TLabel")
            self.cifras[clave].pack(anchor="w")
            ttk.Label(tarjeta, text=detalle, style="Detalle.TLabel", wraplength=108).pack(anchor="w")
            self.razones[clave] = ttk.Label(tarjeta, style="Detalle.TLabel", foreground=AVISO, wraplength=106)

        self.pestañas_resultado = ttk.Notebook(salida, style="Resultados.TNotebook")
        self.pestañas_resultado.pack(fill="both", expand=True)
        self.pestañas_resultado.enable_traversal()
        arbol, grafica, valores = [ttk.Frame(self.pestañas_resultado, padding=10, style="Panel.TFrame") for _ in range(3)]
        for panel, titulo in zip((arbol, grafica, valores), ("Árbol", "Gráfica", "Valores")):
            self.pestañas_resultado.add(panel, text=titulo)
        encabezado = ttk.Frame(arbol, style="Panel.TFrame")
        encabezado.pack(fill="x", pady=(0, 8))
        ttk.Label(encabezado, text="Árbol de expresión", style="Titulo.TLabel").pack(side="left")
        self.tamano_arbol = ttk.Label(encabezado, style="Suave.TLabel")
        self.tamano_arbol.pack(side="right")
        self.arbol = DibujoArbol(arbol)
        self.arbol.pack(fill="both", expand=True)
        ttk.Label(arbol, text="■ Operación    □ Variable o constante", style="Suave.TLabel").pack(anchor="w", pady=(5, 0))
        self.grafica = DibujoCurvas(grafica)
        self.grafica.pack(fill="both", expand=True)
        leyenda = ttk.Frame(grafica, style="Panel.TFrame")
        leyenda.pack(fill="x", pady=(5, 0))
        ttk.Label(leyenda, text="━ Modelo", foreground=VIOLETA, style="Panel.TLabel").pack(side="left", padx=(0, 10))
        self.leyenda_referencia = ttk.Label(leyenda, foreground=VERDE, style="Panel.TLabel")
        self.leyenda_referencia.pack(side="left")
        columnas = (("x", 66, "e"), ("Referencia", 85, "e"), ("Modelo", 80, "e"), ("Residuo", 79, "e"),
                    ("Peso", 55, "e"), ("Diagnóstico", 155, "w"))
        self.tabla_valores = self._tabla(valores, columnas)

    def _crear_evolucion(self):
        controles, salida = self._dos_paneles(self.vista_evolucion)
        ttk.Label(controles, text="Parámetros de búsqueda", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(controles, text="Usa el límite de altura y los datos de Expresiones.", style="Suave.TLabel", wraplength=267).pack(anchor="w", pady=(3, 9))
        config = Configuracion()
        campos = (("poblacion", "Población"), ("generaciones", "Generaciones"), ("torneo", "Participantes por torneo"),
                  ("elite", "Élite"), ("cruce", "Probabilidad de cruce"), ("mutacion", "Probabilidad de mutación"), ("semilla", "Semilla"))
        self.parametros = {}
        rejilla = ttk.Frame(controles, style="Panel.TFrame")
        rejilla.pack(fill="x")
        rejilla.columnconfigure((0, 1), weight=1, uniform="parametro")
        for posicion, (clave, titulo) in enumerate(campos):
            variable = tk.StringVar(value=str(getattr(config, clave)))
            self.parametros[clave] = variable
            grupo, _ = self._campo(rejilla, titulo, variable, 10)
            grupo.grid(row=posicion // 2, column=posicion % 2, sticky="ew", padx=(0, 8 if posicion % 2 == 0 else 0), pady=(0, 7))
        objetivo = ttk.Frame(rejilla, style="Panel.TFrame")
        objetivo.grid(row=3, column=1, sticky="ew", pady=(0, 7))
        ttk.Label(objetivo, text="Minimizar", style="Campo.TLabel").pack(anchor="w", pady=(0, 3))
        self.objetivo = tk.StringVar(value=config.objetivo.upper())
        ttk.Combobox(objetivo, state="readonly", values=("MSE", "WMSE"), textvariable=self.objetivo, width=8).pack(fill="x")
        self.incluir_inicial = tk.BooleanVar(value=True)
        ttk.Checkbutton(controles, text="Incluir la función del editor", variable=self.incluir_inicial).pack(anchor="w")
        self.boton_iniciar = ttk.Button(controles, text="Iniciar evolución", style="Principal.TButton", command=self.iniciar_evolucion)
        self.boton_iniciar.pack(fill="x", pady=(10, 5))
        self.boton_detener = ttk.Button(controles, text="Detener", command=self.detener_evolucion, state="disabled")
        self.boton_detener.pack(fill="x")
        self.progreso = ttk.Progressbar(controles, mode="determinate")
        self.progreso.pack(fill="x", pady=(8, 4))
        self.estado_evolucion = ttk.Label(controles, text="Lista para iniciar.", style="Suave.TLabel", wraplength=275)
        self.estado_evolucion.pack(anchor="w")

        resumen = ttk.Frame(salida, padding=(12, 9), style="Panel.TFrame")
        resumen.pack(fill="x", pady=(0, 8))
        fila = ttk.Frame(resumen, style="Panel.TFrame")
        fila.pack(fill="x")
        ttk.Label(fila, text="Mejor función encontrada", style="Titulo.TLabel").pack(side="left")
        self.boton_usar = ttk.Button(fila, text="Evaluar la mejor función", command=self.usar_mejor, state="disabled")
        self.boton_usar.pack(side="right")
        self.texto_mejor = tk.Text(resumen, height=2, width=35, wrap="word", relief="flat", bg=LIENZO, fg=ACENTO_OSCURO,
                                  font=(MONO, 10), padx=7, pady=5, state="disabled")
        self.texto_mejor.pack(fill="x", pady=(4, 3))
        self.metricas_mejor = ttk.Label(resumen, style="Suave.TLabel")
        self.metricas_mejor.pack(anchor="w")
        self._poner_mejor(None)

        vistas = ttk.Notebook(salida, style="Resultados.TNotebook")
        vistas.pack(fill="both", expand=True)
        curva = ttk.Frame(vistas, padding=10, style="Panel.TFrame")
        historial = ttk.Frame(vistas, padding=10, style="Panel.TFrame")
        vistas.add(curva, text="Convergencia")
        vistas.add(historial, text="Generaciones")
        self.curva_evolucion = DibujoCurvas(curva)
        self.curva_evolucion.pack(fill="both", expand=True)
        self.curva_evolucion.mostrar((), mensaje="Inicia una búsqueda para ver la convergencia.")
        ttk.Label(curva, text="La curva muestra el mejor error por generación con cobertura completa.",
                  style="Suave.TLabel", wraplength=450).pack(anchor="w", pady=(5, 0))
        columnas = (("Generación", 93, "e"), ("Error objetivo", 110, "e"), ("Pares válidos", 108, "e"),
                    ("Nodos", 75, "e"), ("Expresiones distintas", 140, "e"))
        self.tabla_historial = self._tabla(historial, columnas)

    def _mostrar_fuente(self, _evento=None):
        datos = self.fuente.get() == FUENTE_DATOS
        (self.caja_funcion if datos else self.caja_datos).pack_forget()
        (self.caja_datos if datos else self.caja_funcion).pack(fill="x")

    def _cambio(self, *_argumentos):
        self.estado_modelo.configure(text="Cambios sin evaluar.", foreground=AVISO)

    def _cambio_datos(self, _evento):
        if self.observaciones.edit_modified():
            self.observaciones.edit_modified(False)
            self._cambio()

    def _altura(self):
        try:
            return validar_altura(_entero(self.altura.get()))
        except ValueError as error:
            raise ValueError(f"La altura máxima debe ser un entero de 0 a {ALTURA_MAXIMA}.") from error

    def _muestras(self):
        if self.fuente.get() == FUENTE_DATOS:
            return leer_observaciones(self.observaciones.get("1.0", "end-1c"))
        try:
            referencia = analizar(self.referencia.get())
        except ValueError as error:
            raise ValueError(f"Función de referencia. {error}") from error
        extremos = []
        for titulo, variable in (("Desde", self.inicio), ("Hasta", self.fin), ("Paso", self.paso)):
            try:
                extremos.append(leer_numero(variable.get(), coma_decimal=True))
            except ValueError as error:
                raise ValueError(f"{titulo}. {error}") from error
        return referencia_en(referencia, muestrear(*extremos))

    def evaluar(self):
        try:
            arbol = analizar(self.modelo.get(), self._altura())
            filas = comparar(arbol, self._muestras())
        except ValueError as error:
            self.estado_modelo.configure(text=str(error), foreground=ERROR)
            return False
        metricas = calcular_metricas(filas)
        for clave, _, _ in METRICAS:
            self.cifras[clave].configure(text=formato(getattr(metricas, clave)))
            razon = self.razones[clave]
            if clave in metricas.razones:
                razon.configure(text=metricas.razones[clave])
                razon.pack(anchor="w", pady=(3, 0))
            else:
                razon.pack_forget()
        self.pares.configure(text=f"{metricas.cantidad} / {len(filas)} pares válidos")
        self.tamano_arbol.configure(text=f"{arbol.nodos} {'nodo' if arbol.nodos == 1 else 'nodos'}   ·   Altura {arbol.altura}")
        self.arbol.mostrar(arbol)
        observadas = self.fuente.get() == FUENTE_DATOS
        self.grafica.mostrar(series_regresion(filas, observadas))
        self.leyenda_referencia.configure(text="● Observaciones" if observadas else "┄ Referencia")
        tabla = self.tabla_valores
        tabla.delete(*tabla.get_children())
        for indice, fila in enumerate(filas):
            dato = fila.muestra
            motivos = " ".join(f"{parte}. {error}" for parte, error in (("Modelo", fila.error), ("Referencia", dato.error)) if error)
            valores = [formato(valor) for valor in (dato.x, dato.real, fila.prediccion, fila.residuo, dato.peso)]
            tabla.insert("", "end", values=(*valores, motivos), tags=("aviso" if motivos else "par" if indice % 2 else "",))
        tabla.yview_moveto(0)
        excluidos = len(filas) - metricas.cantidad
        estado = f"Puntos excluidos: {excluidos}. Consulta Valores." if excluidos else "Evaluación actualizada."
        self.estado_modelo.configure(text=estado, foreground=AVISO if excluidos else VERDE)
        return True

    def aleatoria(self):
        try:
            nuevo = generar(self._altura(), self.azar)
        except ValueError as error:
            self.estado_modelo.configure(text=str(error), foreground=ERROR)
            return
        self.modelo.set(a_texto(nuevo))
        self.evaluar()

    def iniciar_evolucion(self):
        if self.detener is not None:
            return
        try:
            valores = {}
            for clave, variable in self.parametros.items():
                leer = leer_numero if clave in ("cruce", "mutacion") else _entero
                try:
                    valores[clave] = leer(variable.get().replace(",", "."))
                except ValueError as error:
                    raise ValueError(f"{clave.capitalize()}. {error}") from error
            config = Configuracion(**valores, altura=self._altura(), objetivo=self.objetivo.get().lower())
            inicial = analizar(self.modelo.get(), config.altura) if self.incluir_inicial.get() else None
            muestras = self._muestras()
        except ValueError as error:
            self.estado_evolucion.configure(text=str(error), foreground=ERROR)
            return
        self.resultado = None
        self.historial.clear()
        self.tabla_historial.delete(*self.tabla_historial.get_children())
        self._poner_mejor(None)
        self.curva_evolucion.mostrar((), mensaje="Evaluando la población inicial…")
        self.progreso.configure(maximum=config.generaciones + 1, value=0)
        self.estado_evolucion.configure(text="Evaluando la población inicial…", foreground=GRIS)
        self.boton_iniciar.state(["disabled"])
        self.boton_detener.state(["!disabled"])
        self.boton_usar.state(["disabled"])
        self.detener = Event()
        Thread(target=self._ejecutar, args=(muestras, config, inicial, self.detener), daemon=True).start()
        self.raiz.after(45, self._consultar, config)

    def _ejecutar(self, muestras, config, inicial, detener):
        try:
            resultado = evolucionar(muestras, config, inicial, informar=lambda generacion: self.cola.put(("avance", generacion)),
                                    cancelar=detener.is_set)
        except EvolucionCancelada:
            self.cola.put(("cancelado", None))
        except Exception as error:
            self.cola.put(("error", str(error)))
        else:
            self.cola.put(("fin", resultado))

    def _consultar(self, config):
        actualizado = False
        while True:
            try:
                tipo, valor = self.cola.get_nowait()
            except Empty:
                break
            if tipo == "avance":
                actualizado = True
                self.historial.append(valor)
                mejor = valor.mejor
                total = mejor.metricas.cantidad + mejor.faltantes
                self.tabla_historial.insert("", "end", values=(valor.numero, formato(mejor.error_objetivo),
                                            f"{mejor.metricas.cantidad}/{total}", mejor.arbol.nodos, valor.expresiones_distintas),
                                            tags=("par" if valor.numero % 2 else "",))
                self.progreso.configure(value=valor.numero + 1)
                if not self.detener.is_set():
                    self.estado_evolucion.configure(text=f"Generación {valor.numero} de {config.generaciones}", foreground=GRIS)
            else:
                self._terminar(tipo, valor)
        if actualizado:
            puntos = [(gen.numero, gen.mejor.error_objetivo if gen.mejor.faltantes == 0 else None) for gen in self.historial]
            self.curva_evolucion.mostrar(((puntos, VIOLETA, "linea"),), ("Generación", config.objetivo.upper()),
                                        "Todavía no hay candidatos con todos los puntos y error finito.")
            if self.detener is not None:
                self._poner_mejor(min((gen.mejor for gen in self.historial), key=lambda mejor: mejor.orden))
        if self.detener is not None:
            self.raiz.after(45, self._consultar, config)

    def _poner_mejor(self, mejor):
        texto = a_texto(mejor.arbol) if mejor else "La mejor expresión aparecerá después de evaluar la población."
        self.texto_mejor.configure(state="normal")
        self.texto_mejor.delete("1.0", "end")
        self.texto_mejor.insert("1.0", texto)
        self.texto_mejor.configure(state="disabled")
        resumen = ""
        if mejor:
            cifras = [f"{nombre} {formato(getattr(mejor.metricas, clave))}" for clave, nombre, _ in METRICAS]
            total = mejor.metricas.cantidad + mejor.faltantes
            cifras.append(f"{mejor.metricas.cantidad}/{total} pares válidos")
            resumen = "  ·  ".join(cifras)
        self.metricas_mejor.configure(text=resumen)

    def _terminar(self, tipo, valor):
        self.detener = None
        self.boton_iniciar.state(["!disabled"])
        self.boton_detener.state(["disabled"])
        if tipo == "fin":
            self.resultado = valor
            self._poner_mejor(valor.mejor)
            self.boton_usar.state(["!disabled"])
            titulo = "Interrumpida" if valor.cancelado else "Evolución completada"
            self.estado_evolucion.configure(text=f"{titulo}. Última generación {valor.historial[-1].numero}.",
                                            foreground=AVISO if valor.cancelado else VERDE)
        else:
            texto = valor if tipo == "error" else "Búsqueda detenida antes de completar la población inicial."
            self.estado_evolucion.configure(text=texto, foreground=ERROR if tipo == "error" else AVISO)
            self.curva_evolucion.mostrar((), mensaje="Inicia una búsqueda para ver la convergencia.")

    def detener_evolucion(self):
        if self.detener is not None:
            self.detener.set()
            self.boton_detener.state(["disabled"])
            self.estado_evolucion.configure(text="Deteniendo la búsqueda…", foreground=AVISO)

    def usar_mejor(self):
        if self.resultado is not None:
            self.modelo.set(a_texto(self.resultado.mejor.arbol))
            self.vistas.select(self.vista_expresiones)
            self.pestañas_resultado.select(0)
            self.evaluar()

    def biblioteca(self):
        dialogo = tk.Toplevel(self.raiz)
        dialogo.title("Biblioteca de operaciones")
        dialogo.transient(self.raiz)
        dialogo.minsize(485, 425)
        dialogo.configure(background=PAPEL)
        panel = ttk.Frame(dialogo, padding=15, style="Panel.TFrame")
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Biblioteca de operaciones", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Usa x, pi (π), e, números y paréntesis. Separa argumentos con coma.",
                  style="Suave.TLabel", wraplength=445).pack(anchor="w", pady=(4, 8))
        tabla = self._tabla(panel, (("Sintaxis", 165, "w"), ("Operación", 270, "w")), altura=11)
        filas = [("a + b, a - b", "Suma, resta y signos unarios"), ("a * b, a / b", "Multiplicación y división (2x es 2 * x)"),
                 ("a ^ b, a ** b", "Potencia"), ("a % b", "Resto de la división")]
        filas.extend((", ".join(alias + ("(x)" if op.aridad == 1 else "(a, b)") for alias in (nombre, *op.alias)), op.descripcion)
                     for nombre, op in OPERACIONES.items() if op.descripcion)
        for indice, valores in enumerate(filas):
            tabla.insert("", "end", values=valores, tags=("par" if indice % 2 else "",))
        ttk.Label(panel, style="Suave.TLabel", wraplength=420,
                  text="La división y el módulo requieren un denominador distinto de cero. sqrt(-9) devuelve 3.").pack(anchor="w", pady=(7, 5))
        boton = ttk.Button(panel, text="Cerrar", command=dialogo.destroy)
        boton.pack(anchor="e")
        dialogo.bind("<Escape>", lambda _: dialogo.destroy())
        dialogo.grab_set()
        boton.focus_set()

    def cerrar(self):
        if self.detener is not None:
            self.detener.set()
        self.raiz.destroy()
