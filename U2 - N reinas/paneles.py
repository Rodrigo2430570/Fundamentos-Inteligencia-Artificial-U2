import csv
import tkinter as tk
from math import ceil
from tkinter import filedialog, ttk

from genetico import count_conflicts, swap
from tema import ACCENT, ALERT, FONT, GOLD, INK, LINE, MUTED, PAPER, SECOND, SOFT


class TracePanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=(13, 11))
        self.item = None
        self.caption = tk.StringVar()
        self.note = tk.StringVar()
        ttk.Label(self, text="De los padres al resultado", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, textvariable=self.caption, style="Hint.TLabel").pack(anchor="w", pady=(2, 8))
        self.canvas = tk.Canvas(self, bg=PAPER, highlightthickness=0, height=187, width=380)
        self.canvas.pack(fill="x")
        self.canvas.bind("<Configure>", lambda event: self.draw())
        ttk.Label(self, textvariable=self.note, wraplength=450).pack(anchor="w", pady=(6, 0))

    def show(self, item, generation, rank):
        self.item = item
        self.caption.set(f"Generación {generation} · Individuo {rank} · {item.origin}")
        explanation = item.crossover or (
            "El cromosoma parte de un padre de la generación anterior." if item.parents
            else "Este cromosoma se generó con una permutación aleatoria.")
        if item.mutation:
            first, second = (chr(65+index) for index in item.mutation)
            before = swap(item.genes, *item.mutation)
            explanation += (f"\nLa mutación intercambió {first} y {second}. "
                            f"Conflictos antes y después · {count_conflicts(before)} → {item.conflicts}.")
        self.note.set(explanation)
        self.draw()

    def draw(self):
        chart = self.canvas
        chart.delete("all")
        item = self.item
        width, height = chart.winfo_width(), chart.winfo_height()
        if item is None or width < 160 or height < 60:
            return
        rows = [(f"Padre {index+1}", genes, color)
                for index, (genes, color) in enumerate(zip(item.parents, (ACCENT, SECOND)))]
        highlight = set(item.mutation or ())
        if item.mutation:
            rows.append(("Antes del cambio", swap(item.genes, *item.mutation), GOLD))
        rows.append(("Resultado", item.genes, INK))
        n = len(item.genes)
        x0 = 111
        cell = min(34, (width-x0-4)/n)
        y0 = min(30, height*.18)
        spacing = min(49, (height-y0-5)/len(rows))
        font = (FONT, max(6, min(11, int(cell*.40))), "bold")
        for col in range(n):
            chart.create_text(x0 + (col+.5)*cell, y0-11, text=chr(65+col), fill=MUTED, font=font)
        for row, (label, genes, color) in enumerate(rows):
            y = y0 + row * spacing
            h = min(cell, spacing-2)
            chart.create_text(2, y+h/2, text=label, anchor="w", fill=color, font=(FONT, 9, "bold"))
            for col, value in enumerate(genes):
                x = x0 + col*cell
                mark = row >= len(rows)-2 and col in highlight
                background = "#f1d1d9" if mark else SOFT
                chart.create_rectangle(x+1, y, x+cell-1, y+h, fill=background, outline="")
                chart.create_text(x+cell/2, y+h/2, text=str(value+1),
                                  fill=ALERT if mark else color, font=font)


class HistoryPlot(ttk.Frame):
    def __init__(self, parent, read_history, seek):
        super().__init__(parent, padding=(13, 11))
        self.read_history, self.seek = read_history, seek
        self.mode = tk.StringVar(value="Conflictos")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        for label in ("Conflictos", "Diversidad"):
            ttk.Radiobutton(bar, text=label, variable=self.mode, value=label,
                            command=self.draw).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="Exportar CSV", command=self.export).pack(side="right")
        self.legend = tk.StringVar()
        self.message = tk.StringVar(value="Haz clic en la gráfica para inspeccionar una generación.")
        ttk.Label(self, textvariable=self.legend, style="Hint.TLabel").pack(anchor="w")
        self.canvas = tk.Canvas(self, bg=PAPER, highlightthickness=0, width=380, height=175)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.canvas.bind("<Button-1>", self._click)
        ttk.Label(self, textvariable=self.message, style="Hint.TLabel").pack(anchor="w", pady=(6, 0))

    def _click(self, event):
        engine, _ = self.read_history()
        span = max(1, self.canvas.winfo_width() - 62)
        self.seek(round((len(engine.history)-1)*(event.x-47)/span))

    def draw(self):
        chart = self.canvas
        chart.delete("all")
        width, height = chart.winfo_width(), chart.winfo_height()
        if width < 130 or height < 95:
            return
        engine, cursor = self.read_history()
        history = engine.history
        left, right, top, bottom = 47, width - 15, 14, height - 38
        last = len(history)-1
        diversity = self.mode.get() == "Diversidad"
        if diversity:
            interval = 25
            self.legend.set("Porcentaje de cromosomas diferentes en cada generación")
            series = [(SECOND, [100*record.unique/len(record.population) for record in history])]
        else:
            interval = max(1, ceil(max(record.average for record in history)/4))
            self.legend.set("Morado · Mejor individuo     Dorado · Promedio")
            series = [(GOLD, [record.average for record in history]),
                      (ACCENT, [record.best.conflicts for record in history])]
        ceiling = interval*4

        def x(index):
            return left + (right-left)*index/max(1, last)

        def y(value):
            return bottom - (bottom-top)*value/ceiling

        for tick in range(5):
            value = interval*tick
            level = y(value)
            chart.create_line(left, level, right, level, fill=LINE)
            chart.create_text(left-7, level, anchor="e", text=f"{value}%" if diversity else str(value), fill=MUTED)
        for index in sorted({round(last*tick/4) for tick in range(5)}):
            chart.create_text(x(index), bottom+6, anchor="n", text=str(index), fill=MUTED)
        chart.create_text((left+right)/2, height-2, anchor="s", text="Generación", fill=MUTED)
        chart.create_line(x(cursor), top, x(cursor), bottom, fill=MUTED, dash=(3, 3))
        for color, values in series:
            points = [number for index, value in enumerate(values) for number in (x(index), y(value))]
            if last:
                chart.create_line(*points, fill=color, width=3)
            cx, cy = x(cursor), y(values[cursor])
            chart.create_oval(cx-4, cy-4, cx+4, cy+4, outline=PAPER, fill=color)

    def export(self):
        destination = filedialog.asksaveasfilename(parent=self, defaultextension=".csv",
                                                   initialfile="evolucion_reinas.csv",
                                                   filetypes=[("Archivo CSV", "*.csv")])
        if not destination:
            return
        engine, _ = self.read_history()
        try:
            with open(destination, "w", newline="", encoding="utf-8-sig") as output:
                writer = csv.writer(output)
                writer.writerow(("Generación", "Mejor", "Promedio", "Cromosomas únicos",
                                 "Diversidad (%)", "Población", "Reinas", "Semilla"))
                for index, record in enumerate(engine.history):
                    size = len(record.population)
                    writer.writerow((index, record.best.conflicts, round(record.average, 3),
                                     record.unique, round(record.unique/size*100, 2), size,
                                     engine.settings.size, engine.settings.seed))
        except OSError as error:
            self.message.set(f"No se pudo guardar el CSV. {error}")
            return
        self.message.set("Historial exportado.")


class Gallery(ttk.Frame):
    def __init__(self, parent, show, search_more):
        super().__init__(parent, padding=(13, 11))
        self.show = show
        self.items = []
        self.caption = tk.StringVar()
        self.vector = tk.StringVar()
        ttk.Label(self, text="Tableros sin ataques", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, textvariable=self.caption, style="Hint.TLabel").pack(anchor="w", pady=(3, 8))
        self.more = ttk.Button(self, text="Buscar otra solución", style="Primary.TButton", command=search_more)
        self.more.pack(anchor="w", pady=(0, 9))
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(table_frame, columns=("number", "generation"),
                                  show="headings", height=4, selectmode="browse")
        for key, heading in (("number", "Solución"), ("generation", "Hallada en")):
            self.table.heading(key, text=heading, anchor="w")
            self.table.column(key, width=90, stretch=True, anchor="w")
        self.table.pack(side="left", fill="both", expand=True)
        bar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        bar.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=bar.set)
        self.table.bind("<<TreeviewSelect>>", self.select)
        ttk.Label(self, text="Selecciona una solución para verla en el tablero.",
                  style="Hint.TLabel").pack(anchor="w", pady=(7, 0))
        ttk.Label(self, textvariable=self.vector, wraplength=420).pack(anchor="w", pady=(3, 0))

    def clear(self):
        self.items.clear()
        self.vector.set("")
        if children := self.table.get_children():
            self.table.delete(*children)

    def deselect(self):
        if selected := self.table.selection():
            self.table.selection_remove(*selected)
        self.vector.set("")

    def refresh(self, engine, running):
        if len(self.items) != len(engine.solutions):
            for index, (genes, generation) in enumerate(engine.solutions.items()):
                if index >= len(self.items):
                    self.items.append((genes, generation))
                    self.table.insert("", "end", iid=str(index), values=(index+1, f"Gen. {generation}"))
        count = len(self.items)
        caption = "Aparecen aquí cuando el algoritmo encuentra cero conflictos."
        if count:
            caption = f"{count} {'disposición guardada' if count == 1 else 'disposiciones guardadas'} en esta ejecución."
        self.caption.set(caption)
        self.more.state(["!disabled"] if count and engine.can_collect and not running else ["disabled"])

    def select(self, event=None):
        if selected := self.table.selection():
            index = int(selected[0])
            genes, generation = self.items[index]
            self.vector.set("Filas por columna · " + " · ".join(str(row+1) for row in genes))
            self.show(index, genes, generation)
