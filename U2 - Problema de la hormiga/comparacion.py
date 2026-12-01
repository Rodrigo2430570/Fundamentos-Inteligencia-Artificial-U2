import csv
import tkinter as tk
from time import perf_counter
from tkinter import filedialog, ttk

from rutas import Search
from tema import ACCENT, FONT, MUTED, PAPER, SOFT

ORDER = ("BFS", "Dijkstra", "A*")


class ComparisonPanel(ttk.Frame):
    def __init__(self, parent, read_map):
        super().__init__(parent, padding=(22, 16))
        self.read_map = read_map
        self.job = None
        self.board = None
        self.active = None
        self.elapsed = 0.0
        self.results = []
        self.status = tk.StringVar(value="Ejecuta la comparación sobre el mapa de Explorar.")
        ttk.Label(self, text="Un mapa, tres algoritmos", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, text="Compara la longitud de la ruta y el esfuerzo para encontrarla.",
                  style="Hint.TLabel").pack(anchor="w", pady=(2, 10))
        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(0, 10))
        self.run = ttk.Button(actions, text="Comparar mapa actual", style="Primary.TButton",
                              command=self.start)
        self.run.pack(side="left")
        self.stop = ttk.Button(actions, text="Cancelar", command=self.cancel, state="disabled")
        self.stop.pack(side="left", padx=6)
        self.export = ttk.Button(actions, text="Exportar CSV", command=self.save, state="disabled")
        self.export.pack(side="right")
        headers = ("Algoritmo", "Movimientos", "Expandidos", "Frontera máxima", "Tiempo (ms)")
        self.table = ttk.Treeview(self, columns=headers, show="headings", height=3, selectmode="none")
        for key, width in zip(headers, (130, 105, 105, 135, 100)):
            self.table.heading(key, text=key, anchor="w")
            self.table.column(key, width=width, anchor="w")
        self.table.pack(fill="x")
        ttk.Label(self, text="Estados expandidos", style="Heading.TLabel").pack(anchor="w", pady=(15, 4))
        self.chart = tk.Canvas(self, bg=PAPER, highlightthickness=0, height=160, width=400)
        self.chart.pack(fill="both", expand=True)
        self.chart.bind("<Configure>", lambda event: self.draw())
        ttk.Label(self, textvariable=self.status, wraplength=770).pack(anchor="w", pady=(6, 0))
        ttk.Label(self, text="El tiempo incluye la preparación de cada búsqueda y varía según el equipo.",
                  style="Hint.TLabel").pack(anchor="w", pady=(4, 0))

    def start(self):
        self.board, self.map_name = self.read_map()
        self.results.clear()
        for row in self.table.get_children():
            self.table.delete(row)
        for label in ORDER:
            self.table.insert("", "end", iid=label, values=(label, "—", "—", "—", "—"))
        self.run.state(["disabled"])
        self.stop.state(["!disabled"])
        self.export.state(["disabled"])
        self._start_algorithm()

    def _start_algorithm(self):
        algorithm = ORDER[len(self.results)]
        start = perf_counter()
        self.active = Search(self.board, algorithm)
        self.elapsed = perf_counter() - start
        self.status.set(f"{self.map_name} · Comparando con {algorithm}…")
        self.job = self.after(1, self._tick)

    def _tick(self):
        self.job = None
        search = self.active
        start = perf_counter()
        for _ in range(650):
            search.step()
            if search.finished:
                break
        self.elapsed += perf_counter() - start
        if not search.finished:
            self.job = self.after(1, self._tick)
            return
        moves = len(search.path) - 1 if search.path else "Sin ruta"
        row = search.algorithm, moves, search.expanded, search.peak_pending, round(self.elapsed * 1000, 3)
        self.results.append(row)
        self.table.item(search.algorithm, values=row)
        self.draw()
        if len(self.results) < len(ORDER):
            self._start_algorithm()
            return
        self.active = None
        self.run.state(["!disabled"])
        self.stop.state(["disabled"])
        self.export.state(["!disabled"])
        self.note_map_changed()

    def note_map_changed(self):
        if len(self.results) == len(ORDER):
            current, _ = self.read_map()
            message = f"{self.map_name} · {self.board.width} × {self.board.height} · "
            if current == self.board:
                message += f"Comparación completa con {len(self.board.food)} alimentos."
            else:
                message += "Estos resultados pertenecen al mapa anterior. Vuelve a comparar para actualizar."
            self.status.set(message)

    def cancel(self):
        if self.job is not None:
            self.after_cancel(self.job)
            self.job = None
        self.active = None
        self.stop.state(["disabled"])
        self.run.state(["!disabled"])
        self.status.set(f"{self.map_name} · Comparación cancelada. Puedes volver a ejecutarla.")

    def draw(self):
        chart = self.chart
        chart.delete("all")
        width, height = chart.winfo_width(), chart.winfo_height()
        if width < 210 or height < 85:
            return
        by_algorithm = {row[0]: row[2] for row in self.results}
        maximum = max(by_algorithm.values(), default=1)
        left, right = 90, width - 66
        spacing = min(55, height / 3)
        for index, algorithm in enumerate(ORDER):
            y = 4 + index * spacing
            chart.create_text(0, y+13, text=algorithm, anchor="w", fill=MUTED, font=(FONT, 10))
            chart.create_rectangle(left, y, right, y+25, fill=SOFT, outline="")
            if algorithm in by_algorithm:
                value = by_algorithm[algorithm]
                chart.create_rectangle(left, y, left + (right-left)*value/maximum, y+25,
                                       fill=ACCENT, outline="")
                chart.create_text(right+9, y+13, text=f"{value:,}", anchor="w", fill=MUTED)

    def save(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv",
                                            filetypes=[("Archivo CSV", "*.csv")],
                                            initialfile="comparacion_hormiga.csv")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as output:
                writer = csv.writer(output)
                writer.writerow(("Algoritmo", "Movimientos", "Expandidos", "Frontera máxima",
                                 "Tiempo (ms)", "Columnas", "Filas", "Alimentos"))
                for row in self.results:
                    writer.writerow((*row, self.board.width, self.board.height, len(self.board.food)))
        except OSError as error:
            self.status.set(f"No se pudo guardar el CSV. {error}")
            return
        self.status.set("Comparación exportada.")
