"""Ventana Tkinter: parámetros, reproducción y exploración del historial."""
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from evolucion import Configuracion, Evolucion
from exportar import exportar
from funciones import FUNCIONES
from graficas import Graficas


class Aplicacion(tk.Tk):
    def __init__(self, config=None):
        super().__init__()
        self.title("Proyecto 1 · Versiones 1.0 y 2.0 · Python + DEAP")
        self.geometry("1400x900")
        self.minsize(1120, 780)
        self.configure(bg="#f5f7fb")
        self.en_marcha = False
        self.temporizador = None
        self.indice = 0
        self.ajustando = False
        self.canvas = None
        self.motor = None
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("TFrame", background="#f5f7fb")
        estilo.configure("TLabel", background="#f5f7fb", foreground="#253858", font=("Segoe UI", 10))
        estilo.configure("Titulo.TLabel", font=("Segoe UI", 20, "bold"))
        estilo.configure("Dato.TLabel", font=("Segoe UI", 11, "bold"), foreground="#137c8c")
        estilo.configure("TButton", padding=(10, 6), font=("Segoe UI", 10))
        estilo.configure("Treeview", rowheight=23, font=("Consolas", 9))
        exterior = ttk.Frame(self, padding=16)
        exterior.pack(fill="both", expand=True)
        ttk.Label(exterior, text="Laboratorio de evolución", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(exterior, text="Proyecto 1 · codificación binaria    |    1.0 Maximización / 2.0 Minimización    |    Araujo y Cervigón").pack(anchor="w", pady=(0, 12))
        parametros = ttk.Frame(exterior)
        parametros.pack(fill="x")
        self.version = tk.StringVar()
        self.funcion = tk.StringVar()
        ttk.Label(parametros, text="Versión del Proyecto 1").grid(row=0, column=0, sticky="w")
        versiones = ttk.Combobox(parametros, textvariable=self.version,
                                values=["1.0 · Maximización", "2.0 · Minimización"], state="readonly", width=20)
        versiones.grid(row=1, column=0, padx=(0, 8), sticky="w")
        versiones.bind("<<ComboboxSelected>>", self.cambiar_version)
        ttk.Label(parametros, text="Función del libro").grid(row=0, column=1, sticky="w")
        self.selector_funcion = ttk.Combobox(parametros, textvariable=self.funcion, state="readonly", width=29)
        self.selector_funcion.grid(row=1, column=1, padx=(0, 8), sticky="w")
        self.campos = {}
        for columna, (clave, etiqueta) in enumerate([
            ("poblacion", "Población"), ("generaciones", "Generaciones"),
            ("tolerancia", "Tolerancia"), ("cruce", "P. cruce"),
            ("mutacion", "P. mutación"), ("elite", "Fracción élite"), ("semilla", "Semilla")], start=2):
            ttk.Label(parametros, text=etiqueta, font=("Segoe UI", 9)).grid(row=0, column=columna, sticky="w")
            self.campos[clave] = tk.StringVar()
            ttk.Entry(parametros, textvariable=self.campos[clave], width=10).grid(row=1, column=columna, padx=(0, 8))
        acciones = ttk.Frame(exterior)
        acciones.pack(fill="x", pady=(10, 4))
        ttk.Button(acciones, text="Aplicar / nueva ejecución", command=self.nueva).pack(side="left")
        ttk.Button(acciones, text="Ejemplo del apéndice", command=self.ejemplo_libro).pack(side="left", padx=6)
        ttk.Label(acciones, text="Los cambios se aplican al crear una nueva ejecución.", font=("Segoe UI", 9)).pack(side="left", padx=8)
        self.descripcion = ttk.Label(exterior, wraplength=1250)
        self.descripcion.pack(anchor="w", pady=(3, 2))
        self.resumen = ttk.Label(exterior, style="Dato.TLabel")
        self.resumen.pack(anchor="w", pady=(3, 6))
        cuerpo = ttk.Frame(exterior)
        cuerpo.pack(fill="both", expand=True)
        self.panel_grafica = ttk.Frame(cuerpo)
        self.panel_grafica.pack(side="left", fill="both", expand=True)
        tabla_panel = ttk.Frame(cuerpo, padding=(8, 6, 0, 0))
        tabla_panel.pack(side="right", fill="y")
        ttk.Label(tabla_panel, text="Individuos de la generación", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(tabla_panel, text="Ordenados por aptitud · selecciona una fila", font=("Segoe UI", 8)).pack(anchor="w", pady=(0, 6))
        contenedor_tabla = ttk.Frame(tabla_panel)
        contenedor_tabla.pack(fill="both", expand=True)
        self.tabla = ttk.Treeview(contenedor_tabla, columns=("id", "x", "f"), show="headings", height=14)
        for clave, etiqueta, ancho in (("id", "Índice", 48), ("x", "x", 92), ("f", "f(x)", 102)):
            self.tabla.heading(clave, text=etiqueta)
            self.tabla.column(clave, width=ancho, stretch=False, anchor="e")
        scroll = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tabla.bind("<<TreeviewSelect>>", self.detalle_individuo)
        self.detalle = ttk.Label(tabla_panel, text="", wraplength=250, font=("Consolas", 9))
        self.detalle.pack(anchor="w", pady=8)
        controles = ttk.Frame(exterior)
        controles.pack(fill="x", pady=(10, 0))
        ttk.Button(controles, text="|◀ Inicio", command=lambda: self.ir(0)).pack(side="left")
        ttk.Button(controles, text="◀ Anterior", command=lambda: self.ir(self.indice - 1)).pack(side="left", padx=4)
        self.boton_play = ttk.Button(controles, text="▶ Reproducir", command=self.alternar)
        self.boton_play.pack(side="left")
        ttk.Button(controles, text="Siguiente ▶", command=self.siguiente_manual).pack(side="left", padx=4)
        ttk.Button(controles, text="Última calculada ▶|", command=lambda: self.ir(len(self.motor.historial) - 1)).pack(side="left")
        ttk.Label(controles, text="Intervalo (ms)").pack(side="left", padx=(16, 4))
        self.velocidad = tk.StringVar(value="150")
        ttk.Combobox(controles, textvariable=self.velocidad, values=["50", "150", "400", "1000"],
                     width=6, state="readonly").pack(side="left")
        ttk.Button(controles, text="Exportar CSV + PNG", command=self.exportar).pack(side="right")
        self.linea_tiempo = ttk.Scale(exterior, from_=0, to=1, command=self.deslizar)
        self.linea_tiempo.pack(fill="x", pady=5)
        self.estado = ttk.Label(exterior, font=("Segoe UI", 9))
        self.estado.pack(anchor="w")
        # Reservar primero el espacio inferior: la figura debe ceder altura,
        # nunca ocultar los controles en pantallas de 1366x768 o 1536x864.
        for widget in (cuerpo, controles, self.linea_tiempo, self.estado):
            widget.pack_forget()
        self.estado.pack(side="bottom", anchor="w")
        self.linea_tiempo.pack(side="bottom", fill="x", pady=5)
        controles.pack(side="bottom", fill="x", pady=(10, 0))
        cuerpo.pack(fill="both", expand=True)
        self.cargar_campos(config or Configuracion())
        self.nueva()

    def cargar_campos(self, config):
        f = FUNCIONES[config.funcion]
        self.version.set("1.0 · Maximización" if f.maximizar else "2.0 · Minimización")
        self.cambiar_version()
        self.funcion.set(FUNCIONES[config.funcion].nombre)
        for clave, variable in self.campos.items():
            variable.set(str(getattr(config, clave)))

    def cambiar_version(self, _evento=None):
        version = self.version.get()[:3]
        funciones = [f.nombre for f in FUNCIONES.values() if f.version == version]
        self.selector_funcion.configure(values=funciones)
        if self.funcion.get() not in funciones:
            clave = "f2" if version == "1.0" else "min2"
            self.funcion.set(FUNCIONES[clave].nombre)

    def nueva(self):
        try:
            clave = next(k for k, f in FUNCIONES.items() if f.nombre == self.funcion.get())
            valores = {k: (int(v.get()) if k in ("poblacion", "generaciones", "semilla")
                            else float(v.get().replace(",", "."))) for k, v in self.campos.items()}
            config = Configuracion(funcion=clave, **valores)
            motor = Evolucion(config)
        except (ValueError, StopIteration) as error:
            messagebox.showerror("Revisa los parámetros", str(error), parent=self)
            return
        self.pausar()
        self.motor = motor
        if self.canvas:
            self.canvas.get_tk_widget().destroy()
            self.graficas.figura.clear()
        self.graficas = Graficas(motor)
        self.canvas = FigureCanvasTkAgg(self.graficas.figura, master=self.panel_grafica)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        f = motor.funcion
        codificacion = f"Versión {f.version} · {motor.bits} bits · resolución {motor.metadatos()['resolucion']:.3g}"
        self.descripcion.config(text=f"{f.formula}    |    x ∈ [{f.inferior}, {f.superior}]    |    {codificacion}")
        self.mostrar(0)

    def ejemplo_libro(self):
        self.cargar_campos(Configuracion(funcion="f2", poblacion=500, generaciones=1000,
                                         cruce=0.4, mutacion=0.001))
        self.nueva()

    def mostrar(self, indice):
        self.indice = max(0, min(indice, len(self.motor.historial) - 1))
        g = self.motor.historial[self.indice]
        self.graficas.actualizar(self.indice)
        self.canvas.draw_idle()
        self.resumen.config(text=f"Generación {g.numero}/{self.motor.config.generaciones}    "
                            f"Mejor x = {g.mejor_x:.7f}    f(x) = {g.mejor:.7f}    "
                            f"Media = {g.media:.5f}    Diversidad = {g.diversidad:.0%}")
        self.tabla.delete(*self.tabla.get_children())
        orden = sorted(range(len(g.posiciones)), key=lambda i: g.aptitudes[i], reverse=self.motor.funcion.maximizar)
        for i in orden:
            self.tabla.insert("", "end", iid=str(i), values=(i, f"{g.posiciones[i]:.6f}", f"{g.aptitudes[i]:.6f}"))
        self.tabla.selection_set(str(g.mejor_indice))
        self.detalle_individuo()
        self.ajustando = True
        self.linea_tiempo.configure(to=max(1, len(self.motor.historial) - 1))
        self.linea_tiempo.set(self.indice)
        self.ajustando = False
        estado = "Ejecución completa" if self.motor.terminada else "Calcula con Siguiente o Reproducir"
        self.estado.config(text=f"{estado} · {len(self.motor.historial)-1} generaciones calculadas · "
                           f"Semilla {self.motor.config.semilla} · Élite: {self.motor.n_elite} · "
                           "El deslizador recorre el historial disponible.")

    def detalle_individuo(self, _evento=None):
        seleccion = self.tabla.selection()
        if not seleccion or not self.motor:
            return
        g = self.motor.historial[self.indice]
        i = int(seleccion[0])
        formato = "Bits (LSB primero)"
        self.detalle.config(text=f"{formato}:\n{g.cromosomas[i]}\nx = {g.posiciones[i]:.10g}\nf = {g.aptitudes[i]:.10g}")

    def pausar(self):
        self.en_marcha = False
        self.boton_play.config(text="▶ Reproducir")
        if self.temporizador is not None:
            self.after_cancel(self.temporizador)
            self.temporizador = None

    def ir(self, indice):
        self.pausar()
        self.mostrar(indice)

    def deslizar(self, valor):
        if not self.ajustando and self.motor:
            self.ir(round(float(valor)))

    def avanzar(self):
        if self.indice < len(self.motor.historial) - 1:
            self.mostrar(self.indice + 1)
            return True
        if not self.motor.terminada:
            self.motor.paso()
            self.mostrar(self.indice + 1)
            return True
        return False

    def siguiente_manual(self):
        self.pausar()
        self.avanzar()

    def alternar(self):
        if self.en_marcha:
            self.pausar()
        else:
            self.en_marcha = True
            self.boton_play.config(text="Ⅱ Pausar")
            self.tick()

    def tick(self):
        self.temporizador = None
        if self.en_marcha and self.avanzar():
            self.temporizador = self.after(int(self.velocidad.get()), self.tick)
        else:
            self.pausar()

    def exportar(self):
        self.pausar()
        carpeta = filedialog.askdirectory(title="Selecciona dónde crear la carpeta de resultados", parent=self)
        if carpeta:
            nombre = f"P1_v{self.motor.funcion.version}_{self.motor.config.funcion}_{datetime.now():%Y%m%d_%H%M%S_%f}"
            try:
                ruta = exportar(self.motor, Path(carpeta) / nombre, self.indice)
            except OSError as error:
                messagebox.showerror("No se pudo exportar", str(error), parent=self)
                return
            messagebox.showinfo("Resultados exportados", f"Guardados en:\n{ruta}\n\nCSV: todo el historial calculado.\nPNG: generación que estás viendo.", parent=self)

    def cerrar(self):
        self.pausar()
        self.destroy()
