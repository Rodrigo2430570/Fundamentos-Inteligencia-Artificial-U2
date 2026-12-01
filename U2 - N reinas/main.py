import tkinter as tk
from time import perf_counter
from tkinter import ttk

from genetico import CROSSOVERS, MUTATIONS, SELECTIONS, Evolution, Settings
from paneles import Gallery, HistoryPlot, TracePanel
from tablero import ChessBoard
from taller import Workshop
from tema import BG, DEEP, FONT, MUTED, PAPER, apply_theme, metric

PRESETS = {
    "Clásico · 8 reinas": Settings(),
    "Explorar · 12 reinas": Settings(size=12, population=72, seed=73),
    "Reto · 20 reinas": Settings(size=20, population=90, seed=94, limit=650,
                                selection=SELECTIONS[1], crossover=CROSSOVERS[1]),
    "Dos soluciones · 4 reinas": Settings(size=4, population=18, seed=6),
}
SPEEDS = {"Visual": (1, 190), "Normal": (6, 45), "Rápida": (60, 12)}


class QueensApp:
    def __init__(self, root):
        self.root = root
        root.title("Las N reinas")
        root.geometry("1170x795")
        root.minsize(960, 715)
        root.configure(bg=BG)
        apply_theme(root)
        self.evolution = Evolution(Settings())
        self.job = None
        self.target_solutions = None
        self.view_index = 0
        self.individual_index = 0
        self.focus_column = None
        self.gallery_selection = None
        self.generation = tk.DoubleVar(value=0)
        self.status = tk.StringVar()
        self.summary = tk.StringVar()
        self.individual_summary = tk.StringVar()
        self.individual_note = tk.StringVar()
        self.show_attacks = tk.BooleanVar(value=True)
        self.speed = tk.StringVar(value="Normal")
        self.fields = {}
        self.stats = [tk.StringVar() for _ in range(4)]
        self._build()
        self._show_latest()
        self._update_status()

    @property
    def record(self):
        return self.evolution.history[self.view_index]

    @property
    def individual(self):
        return self.record.population[self.individual_index]

    def _visible_genes(self):
        return self.gallery_selection[1] if self.gallery_selection else self.individual.genes

    def _build(self):
        header = tk.Frame(self.root, bg=DEEP, padx=25, pady=15)
        header.pack(fill="x")
        tk.Label(header, text="Las N reinas", font=(FONT, 25, "bold"), bg=DEEP, fg=PAPER).pack(anchor="w")
        tk.Label(header, text="Evoluciona tableros hasta que ninguna reina ataque a otra.",
                 font=(FONT, 10), bg=DEEP, fg="#d8cfe8").pack(anchor="w", pady=(1, 0))

        self.pages = ttk.Notebook(self.root)
        self.pages.pack(fill="both", expand=True, padx=17, pady=(13, 14))
        evolution_page = ttk.Frame(self.pages, padding=(13, 10))
        self.pages.add(evolution_page, text="Evolución genética")
        self.workshop = Workshop(self.pages, self._visible_genes)
        self.pages.add(self.workshop, text="Taller de tablero")

        toolbar = ttk.Frame(evolution_page)
        toolbar.pack(fill="x")
        self.run = ttk.Button(toolbar, text="Buscar solución", style="Primary.TButton",
                              command=self._toggle_run, width=16)
        self.run.pack(side="left")
        self.step = ttk.Button(toolbar, text="+1 generación", command=self._step)
        self.step.pack(side="left", padx=7)
        ttk.Label(toolbar, text="Velocidad").pack(side="left", padx=(4, 6))
        ttk.Combobox(toolbar, textvariable=self.speed, values=tuple(SPEEDS), state="readonly",
                     width=9).pack(side="left")
        ttk.Label(toolbar, textvariable=self.summary, style="Hint.TLabel").pack(side="right")

        metrics = ttk.Frame(evolution_page)
        metrics.pack(fill="x", pady=(9, 9))
        for index, (name, variable) in enumerate(zip(
            ("Generación mostrada", "Menor número de conflictos", "Promedio de conflictos", "Diversidad"), self.stats
        )):
            metrics.columnconfigure(index, weight=1, uniform="stats")
            metric(metrics, name, variable).grid(row=0, column=index, sticky="ew", padx=(0, 5))

        footer = ttk.Frame(evolution_page)
        footer.pack(side="bottom", fill="x")
        ttk.Separator(footer).pack(fill="x", pady=(7, 5))
        ttk.Label(footer, textvariable=self.status, wraplength=840).pack(fill="x", anchor="w")

        body = ttk.Frame(evolution_page)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=4, minsize=340)
        body.columnconfigure(1, weight=5, minsize=475)
        body.rowconfigure(0, weight=1)
        board_panel = ttk.Frame(body, padding=(0, 6, 12, 0))
        board_panel.grid(row=0, column=0, sticky="nsew")
        ttk.Label(board_panel, textvariable=self.individual_summary, style="Heading.TLabel").pack(anchor="w")
        ttk.Label(board_panel, textvariable=self.individual_note, style="Hint.TLabel").pack(anchor="w")
        self.board = ChessBoard(board_panel, self._focus)
        self.board.pack(fill="both", expand=True)
        ttk.Checkbutton(board_panel, text="Mostrar líneas de ataque", variable=self.show_attacks,
                        command=self._draw_board).pack(anchor="w")

        self.tabs = ttk.Notebook(body, style="Detail.TNotebook")
        self.tabs.grid(row=0, column=1, sticky="nsew")
        population = ttk.Frame(self.tabs, padding=(11, 9))
        self.trace = TracePanel(self.tabs)
        self.plot = HistoryPlot(self.tabs, lambda: (self.evolution, self.view_index), self._seek_index)
        self.gallery = Gallery(self.tabs, self._show_solution, self._search_more)
        configuration = ttk.Frame(self.tabs, padding=(11, 7))
        for page, label in ((population, "Población"), (self.trace, "Trazado"),
                            (self.plot, "Convergencia"), (self.gallery, "Soluciones"),
                            (configuration, "Parámetros")):
            self.tabs.add(page, text=label)
        self.tabs.bind("<<NotebookTabChanged>>", self._tab_changed)
        self._build_history(population)
        self._build_settings(configuration)

    def _build_history(self, parent):
        bar = ttk.Frame(parent)
        bar.pack(fill="x")
        self.history_label = ttk.Label(bar, width=12, style="Hint.TLabel")
        self.history_label.pack(side="left")
        self.timeline = ttk.Scale(bar, variable=self.generation, from_=0, to=1,
                                  command=lambda value: self._seek_index(round(float(value))))
        self.timeline.pack(side="left", fill="x", expand=True, padx=(5, 7))
        ttk.Button(bar, text="Última gen.", command=self._show_latest).pack(side="left")

        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=(7, 7))
        self.table = ttk.Treeview(frame, columns=("rank", "conflicts", "origin"),
                                  show="headings", selectmode="browse", height=5)
        for name, title, width in (("rank", "Puesto", 64), ("conflicts", "Conflictos", 88),
                                   ("origin", "Origen del cromosoma", 179)):
            self.table.heading(name, text=title, anchor="w")
            self.table.column(name, width=width, stretch=name == "origin", anchor="w")
        self.table.tag_configure("alternate", background="#f7f4f9")
        self.table.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.bind("<<TreeviewSelect>>", self._select_individual)

        self.chromosome = tk.StringVar()
        ttk.Label(parent, text="Filas por columna", style="Subheading.TLabel").pack(anchor="w")
        ttk.Label(parent, textvariable=self.chromosome, foreground=MUTED,
                  wraplength=410).pack(anchor="w", pady=(1, 6))
        ttk.Button(parent, text="Ver padres y cambios", command=lambda: self.tabs.select(self.trace)).pack(anchor="w")

    def _build_settings(self, parent):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(0, 4))
        ttk.Label(bar, text="Preajuste").pack(side="left", padx=(0, 8))
        self.preset = tk.StringVar(value=next(iter(PRESETS)))
        picker = ttk.Combobox(bar, textvariable=self.preset, values=tuple(PRESETS), width=23, state="readonly")
        picker.pack(side="left")
        picker.bind("<<ComboboxSelected>>", self._fill_preset)
        form = ttk.Frame(parent)
        form.pack(anchor="w", fill="x")
        settings = self.evolution.settings
        inputs = (
            ("size", "Reinas (1–24)", ()),
            ("population", "Individuos (12–160)", ()),
            ("limit", "Generaciones (1–1500)", ()),
            ("seed", "Semilla", ()),
            ("selection", "Selección", SELECTIONS),
            ("crossover", "Cruza", CROSSOVERS),
            ("crossover_rate", "Prob. de cruza (%)", ()),
            ("mutation", "Mutación", MUTATIONS),
            ("mutation_rate", "Prob. de mutación (%)", ()),
        )
        for index, (key, label, options) in enumerate(inputs):
            variable = tk.StringVar(value=str(getattr(settings, key)))
            self.fields[key] = variable
            ttk.Label(form, text=label).grid(row=index, column=0, sticky="w", padx=(0, 10))
            if options:
                widget = ttk.Combobox(form, textvariable=variable, values=options, width=20, state="readonly")
            else:
                widget = ttk.Entry(form, textvariable=variable, width=12)
            widget.grid(row=index, column=1, sticky="w")

        ttk.Button(parent, text="Aplicar y reiniciar", style="Primary.TButton", command=self._apply).pack(
            anchor="w", pady=(6, 3))
        self.settings_note = tk.StringVar(value="Aplicar crea una población nueva y reinicia el historial.")
        ttk.Label(parent, textvariable=self.settings_note, style="Hint.TLabel",
                  wraplength=416).pack(anchor="w")

    def _fill_preset(self, event):
        settings = PRESETS[self.preset.get()]
        for key, variable in self.fields.items():
            variable.set(str(getattr(settings, key)))
        self.settings_note.set("Pulsa Aplicar y reiniciar para usar este preajuste.")

    def _apply(self):
        values = {key: field.get() for key, field in self.fields.items()}
        try:
            for key in ("size", "population", "limit", "seed", "crossover_rate", "mutation_rate"):
                values[key] = int(values[key])
        except ValueError:
            self.settings_note.set("Escribe números enteros en los campos numéricos.")
            return
        try:
            settings = Settings(**values)
        except ValueError as error:
            self.settings_note.set(str(error))
            return
        self._cancel()
        self.gallery.clear()
        self.evolution = Evolution(settings)
        self.settings_note.set("Parámetros aplicados. La población nueva empieza en la generación 0.")
        self._show_latest()
        self._update_status()

    def _step(self):
        self.evolution.advance()
        self._show_latest()
        self._update_status()

    def _cancel(self):
        if self.job is not None:
            self.root.after_cancel(self.job)
        self.job, self.target_solutions = None, None

    def _toggle_run(self):
        if self.job is not None:
            self._cancel()
            self._update_status(override="Evolución en pausa. Puedes revisar las generaciones guardadas.")
        else:
            self._tick()

    def _search_more(self):
        if self.job is None and self.evolution.can_collect and self.evolution.solutions:
            self.target_solutions = len(self.evolution.solutions) + 1
            self._tick()

    def _should_continue(self):
        engine = self.evolution
        if self.target_solutions is None:
            return engine.can_advance
        return engine.can_collect and len(engine.solutions) < self.target_solutions

    def _tick(self):
        self.job = None
        steps, delay = SPEEDS[self.speed.get()]
        deadline = perf_counter() + .023
        collecting = self.target_solutions is not None
        for _ in range(steps):
            if not self._should_continue() or perf_counter() >= deadline:
                break
            self.evolution.advance(collect=collecting)
        message = ""
        if self._should_continue():
            self.job = self.root.after(delay, self._tick)
        elif collecting:
            if len(self.evolution.solutions) >= self.target_solutions:
                message = "Nueva solución registrada. Selecciónala en Soluciones."
            else:
                message = "Se alcanzó el límite de generaciones mientras se buscaba otra solución."
            self.target_solutions = None
        self._show_latest()
        self._update_status(override=message)

    def _update_status(self, override=""):
        engine = self.evolution
        settings = engine.settings
        latest = len(engine.history)-1
        best = engine.current.best.conflicts
        running = self.job is not None
        self.summary.set(f"{settings.size} × {settings.size}  ·  {settings.population} individuos  ·  "
                         f"Semilla {settings.seed}")
        if override:
            text = override
        elif self.target_solutions is not None:
            text = f"Buscando otra solución · Generación {latest}."
        elif settings.size in (2, 3):
            text = f"El tablero de {settings.size} × {settings.size} carece de solución."
        elif best == 0:
            first = next(iter(engine.solutions.values()))
            text = f"Solución encontrada en la generación {first}. Consulta las disposiciones en Soluciones."
        elif not engine.can_advance:
            text = f"Límite alcanzado en la generación {latest} · {best} conflictos en el mejor individuo."
        else:
            text = f"Generación {latest} · {best} {'conflicto' if best == 1 else 'conflictos'} en el mejor individuo."
        self.status.set(text)
        self.run.configure(text="Pausar" if running else "Buscar solución")
        self.run.state(["!disabled"] if running or engine.can_advance else ["disabled"])
        self.step.state(["!disabled"] if engine.can_advance and not running else ["disabled"])
        self.timeline.state(["!disabled"] if latest and not running else ["disabled"])
        self.gallery.refresh(engine, running)

    def _seek_index(self, index):
        if self.job is None:
            self._show_generation(index)

    def _show_latest(self):
        self._show_generation(len(self.evolution.history)-1)

    def _show_generation(self, index):
        latest = len(self.evolution.history)-1
        self.view_index = max(0, min(latest, index))
        self.individual_index, self.focus_column, self.gallery_selection = 0, None, None
        self.gallery.deselect()
        self.timeline.configure(to=max(1, latest))
        self.generation.set(self.view_index)
        self.history_label.configure(text=f"Gen. {self.view_index} de {latest}")
        if rows := self.table.get_children():
            self.table.delete(*rows)
        record = self.record
        for position, individual in enumerate(record.population):
            self.table.insert("", "end", iid=str(position), tags=("alternate",) if position % 2 else (),
                              values=(position+1, individual.conflicts, individual.origin))
        self.table.selection_set("0")
        self.table.see("0")
        values = (self.view_index, record.best.conflicts, f"{record.average:.2f}",
                  f"{record.unique/len(record.population):.0%}")
        for variable, value in zip(self.stats, values):
            variable.set(value)
        self._show_individual()
        self.plot.draw()

    def _select_individual(self, event):
        if selected := self.table.selection():
            index = int(selected[0])
            if index != self.individual_index:
                self.individual_index, self.focus_column, self.gallery_selection = index, None, None
                self._show_individual()

    def _show_individual(self):
        item = self.individual
        noun = "conflicto" if item.conflicts == 1 else "conflictos"
        self.individual_summary.set(f"Individuo {self.individual_index+1} · {item.conflicts} {noun}")
        self.individual_note.set("Haz clic en una reina para enfocar sus ataques.")
        self.chromosome.set(" · ".join(str(value+1) for value in item.genes))
        self.trace.show(item, self.view_index, self.individual_index+1)
        self._draw_board()

    def _show_solution(self, index, genes, generation):
        self.gallery_selection = index, genes, generation
        self.focus_column = None
        self.individual_summary.set(f"Solución {index+1} · 0 conflictos")
        self.individual_note.set(f"Hallada en la generación {generation}.")
        self._draw_board()

    def _tab_changed(self, event):
        if self.tabs.select() == str(self.gallery):
            self.gallery.select()
        elif self.gallery_selection is not None:
            self.gallery_selection, self.focus_column = None, None
            self._show_individual()

    def _focus(self, cell):
        genes = self._visible_genes()
        if cell is not None and genes[cell[0]] == cell[1] and self.focus_column != cell[0]:
            self.focus_column = cell[0]
        else:
            self.focus_column = None
        self._draw_board()

    def _draw_board(self):
        self.board.show(self._visible_genes(), self.show_attacks.get(), self.focus_column)


if __name__ == "__main__":
    window = tk.Tk()
    QueensApp(window)
    window.mainloop()
