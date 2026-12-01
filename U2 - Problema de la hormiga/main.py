import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import filedialog, ttk

from comparacion import ComparisonPanel
from escenarios import PRESETS, load_board, save_board
from rutas import ALGORITHMS, Search, generate_board
from tablero import MapCanvas
from tema import (
    ACCENT, BG, DEEP, FOOD, FONT, FRONTIER, GOAL, PAPER, PATH, VISITED, WALL, apply_theme, metric,
)

DESCRIPTIONS = {
    "A*": "Prioriza el costo recorrido más una estimación de lo que falta.",
    "BFS": "Expande por niveles y toma primero el estado más antiguo de la cola.",
    "Dijkstra": "Toma el estado con menor costo acumulado. Aquí cada movimiento cuesta 1.",
}
SPEEDS = {"Visual": (1, 105, 260), "Normal": (28, 25, 125), "Rápida": (360, 8, 45)}


class AntApp:
    def __init__(self, root):
        self.root = root
        root.title("Problema de la hormiga")
        root.geometry("1130x765")
        root.minsize(920, 690)
        root.configure(bg=BG)
        apply_theme(root)
        self.name = next(iter(PRESETS))
        description, self.board = PRESETS[self.name]
        self.search = None
        self.search_job = self.play_job = None
        self.route_index = None
        self.preset = tk.StringVar(value=self.name)
        self.map_title = tk.StringVar(value=self.name)
        self.map_caption = tk.StringVar(value=description)
        self.tool = tk.StringVar(value="Inspeccionar")
        self.algorithm = tk.StringVar(value="A*")
        self.method_hint = tk.StringVar(value=DESCRIPTIONS["A*"])
        self.speed = tk.StringVar(value="Normal")
        self.show_visited = tk.BooleanVar(value=True)
        self.show_frontier = tk.BooleanVar(value=True)
        self.progress = tk.DoubleVar(value=0)
        self.status = tk.StringVar(value="Pulsa Buscar ruta o sigue la búsqueda por expansiones.")
        self.inspect = tk.StringVar(value="Pasa el cursor por el mapa.")
        self.metrics = [tk.StringVar(value="—") for _ in range(4)]
        self._build()
        self._refresh()

    def _build(self):
        header = tk.Frame(self.root, bg=DEEP, padx=25, pady=15)
        header.pack(fill="x")
        tk.Label(header, text="Problema de la hormiga", bg=DEEP, fg=PAPER,
                 font=(FONT, 25, "bold")).pack(anchor="w")
        tk.Label(header, text="Recolecta los alimentos y encuentra la ruta más corta hasta la meta.",
                 bg=DEEP, fg="#c9dece", font=(FONT, 10)).pack(anchor="w", pady=(1, 0))

        pages = ttk.Notebook(self.root)
        pages.pack(fill="both", expand=True, padx=17, pady=(13, 14))
        workspace = ttk.Frame(pages, padding=(13, 12))
        pages.add(workspace, text="Explorar mapa")
        self.comparison = ComparisonPanel(pages, lambda: (self.board, self.name))
        pages.add(self.comparison, text="Comparar algoritmos")

        toolbar = ttk.Frame(workspace)
        toolbar.pack(fill="x", pady=(0, 9))
        ttk.Label(toolbar, text="Escenarios").pack(side="left", padx=(1, 8))
        scenario = ttk.Combobox(toolbar, textvariable=self.preset, values=tuple(PRESETS),
                                state="readonly", width=23)
        scenario.pack(side="left")
        scenario.bind("<<ComboboxSelected>>", lambda event: self._preset())
        ttk.Button(toolbar, text="Restaurar escenario", command=self._preset).pack(side="left", padx=7)
        ttk.Button(toolbar, text="Guardar mapa", command=self._save).pack(side="right")
        ttk.Button(toolbar, text="Abrir mapa", command=self._open).pack(side="right", padx=(0, 7))

        footer = ttk.Frame(workspace)
        footer.pack(side="bottom", fill="x")
        ttk.Separator(footer).pack(fill="x", pady=(7, 5))
        ttk.Label(footer, textvariable=self.status, wraplength=800).pack(fill="x", anchor="w")

        content = ttk.Frame(workspace)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        map_panel = ttk.Frame(content, padding=(0, 4, 13, 0))
        map_panel.grid(row=0, column=0, sticky="nsew")
        sidebar = ttk.Notebook(content, style="Panel.TNotebook")
        sidebar.grid(row=0, column=1, sticky="nsew")
        search_tab = ttk.Frame(sidebar, padding=(12, 8))
        edit_tab = ttk.Frame(sidebar, padding=(12, 8))
        sidebar.add(search_tab, text="Búsqueda")
        sidebar.add(edit_tab, text="Editar mapa")
        self._build_search(search_tab)
        self._build_editor(edit_tab)
        sidebar.bind("<<NotebookTabChanged>>", lambda event: self._sync_tool(sidebar, edit_tab))

        ttk.Label(map_panel, textvariable=self.map_title, style="Heading.TLabel").pack(anchor="w")
        ttk.Label(map_panel, textvariable=self.map_caption, style="Hint.TLabel",
                  wraplength=480).pack(anchor="w")
        self.canvas = MapCanvas(map_panel, self._map_view, self._edit, self._inspect)
        self.canvas.pack(fill="both", expand=True)
        legend = ttk.Frame(map_panel)
        legend.pack(anchor="w", pady=(1, 7))
        for label, color in (("Inicio", ACCENT), ("Alimento", FOOD), ("Meta", GOAL), ("Muro", WALL),
                             ("Explorada", VISITED), ("Frontera", FRONTIER), ("Ruta", PATH)):
            tk.Label(legend, text="●", fg=color, bg=PAPER, font=(FONT, 9)).pack(side="left", padx=(7, 3))
            ttk.Label(legend, text=label, style="Hint.TLabel").pack(side="left")

        player = ttk.Frame(map_panel)
        player.pack(fill="x")
        self.play_button = ttk.Button(player, text="Reproducir", command=self._toggle_play, width=11)
        self.play_button.pack(side="left")
        self.back = ttk.Button(player, text="−1", width=3, command=lambda: self._move(-1))
        self.back.pack(side="left", padx=(5, 2))
        self.forward = ttk.Button(player, text="+1", width=3, command=lambda: self._move(1))
        self.forward.pack(side="left", padx=(0, 5))
        self.timeline = ttk.Scale(player, variable=self.progress, from_=0, to=1, command=self._seek)
        self.timeline.pack(side="left", fill="x", expand=True, padx=7)
        self.play_step = ttk.Label(player, width=12, anchor="e", style="Hint.TLabel")
        self.play_step.pack(side="right")
        layers = ttk.Frame(map_panel)
        layers.pack(fill="x", pady=(4, 0))
        ttk.Label(layers, textvariable=self.inspect, style="Hint.TLabel").pack(side="left")
        for label, variable in (("Ver frontera", self.show_frontier),
                                ("Ver exploradas", self.show_visited)):
            ttk.Checkbutton(layers, text=label, variable=variable, command=self.canvas.render).pack(
                side="right", padx=(4, 0))

    def _build_search(self, parent):
        ttk.Label(parent, text="Método de búsqueda", style="Heading.TLabel").pack(anchor="w")
        picker = self._combo(parent, self.algorithm, ALGORITHMS)
        picker.bind("<<ComboboxSelected>>", self._change_algorithm)
        ttk.Label(parent, textvariable=self.method_hint, wraplength=270,
                  style="Hint.TLabel").pack(anchor="w", pady=(4, 7))
        speed = ttk.Frame(parent)
        speed.pack(fill="x")
        ttk.Label(speed, text="Velocidad").pack(side="left")
        ttk.Combobox(speed, textvariable=self.speed, values=tuple(SPEEDS), width=12,
                     state="readonly").pack(side="right")
        actions = ttk.Frame(parent)
        actions.pack(fill="x", pady=(7, 4))
        self.run_button = ttk.Button(actions, text="Buscar ruta", style="Primary.TButton", command=self._run)
        self.run_button.pack(side="left", fill="x", expand=True)
        self.step_button = ttk.Button(actions, text="+1 expansión", command=self._step)
        self.step_button.pack(side="left", padx=(5, 0))
        ttk.Button(parent, text="Limpiar búsqueda", command=lambda: self._reset(
            "Búsqueda reiniciada.")).pack(fill="x")

        stats = ttk.Frame(parent)
        stats.pack(fill="x", pady=(9, 2))
        for column in range(2):
            stats.columnconfigure(column, weight=1, uniform="metric")
        for i, (name, variable) in enumerate(zip(
            ("Expandidos", "En frontera", "Movimientos", "Alimentos"), self.metrics
        )):
            metric(stats, name, variable).grid(row=i//2, column=i%2, sticky="ew", padx=2, pady=2)

    def _build_editor(self, parent):
        ttk.Label(parent, text="Herramienta", style="Heading.TLabel").pack(anchor="w")
        self.edit_tool = tk.StringVar(value="Obstáculo")
        picker = self._combo(parent, self.edit_tool, ("Obstáculo", "Alimento", "Inicio", "Meta", "Borrar"))
        picker.bind("<<ComboboxSelected>>", lambda event: self.tool.set(self.edit_tool.get()))
        ttk.Label(parent, text="Haz clic para editar. Arrastra para pintar y usa el botón derecho para borrar.",
                  wraplength=278, style="Hint.TLabel").pack(anchor="w", pady=(5, 11))
        ttk.Separator(parent).pack(fill="x")
        ttk.Label(parent, text="Generar con semilla", style="Heading.TLabel").pack(anchor="w", pady=(11, 4))
        fields = ttk.Frame(parent)
        fields.pack(fill="x")
        self.width = self._field(fields, "Columnas", self.board.width, 0, 0)
        self.height = self._field(fields, "Filas", self.board.height, 0, 2)
        self.foods = self._field(fields, "Alimentos", 4, 1, 0)
        self.density = self._field(fields, "Muros %", 22, 1, 2)
        self.seed = self._field(fields, "Semilla", 24, 2, 0)
        ttk.Label(parent, text="Tamaño 6–20 · Alimentos 0–8 · Muros 0–45 %",
                  style="Hint.TLabel", wraplength=270).pack(anchor="w", pady=(6, 7))
        ttk.Button(parent, text="Generar mapa", style="Primary.TButton",
                   command=self._generate).pack(fill="x")

    def _combo(self, parent, variable, choices):
        widget = ttk.Combobox(parent, textvariable=variable, values=choices, state="readonly")
        widget.pack(fill="x", pady=(4, 0))
        return widget

    def _field(self, parent, label, value, row, column):
        variable = tk.StringVar(value=str(value))
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", padx=(0, 6))
        ttk.Entry(parent, textvariable=variable, width=5).grid(
            row=row, column=column+1, padx=(0, 8), pady=2, sticky="w")
        return variable

    def _sync_tool(self, sidebar, tab):
        self.tool.set(self.edit_tool.get() if sidebar.select() == str(tab) else "Inspeccionar")

    def _map_view(self):
        return self.board, self.search, self.route_index, self.show_visited.get(), self.show_frontier.get()

    def _change_algorithm(self, event):
        selected = self.algorithm.get()
        self.method_hint.set(DESCRIPTIONS[selected])
        self._reset(f"{selected} seleccionado.")

    def _inspect(self, cell):
        if cell is None:
            self.inspect.set("Pasa el cursor por el mapa.")
            return
        x, y = cell
        kind = "Casilla libre"
        if cell == self.board.start:
            kind = "Inicio de la hormiga"
        elif cell == self.board.goal:
            kind = "Meta"
        elif cell in self.board.walls:
            kind = "Obstáculo"
        elif cell in self.board.food:
            kind = "Alimento"
        states = self.search.frontier.get(cell, 0) if self.search and not self.search.finished else 0
        extra = f" · {states} estados en frontera" if states else ""
        self.inspect.set(f"{chr(65+x)}{y+1} · {kind}{extra}")

    def _set_map(self, board, name, caption, message):
        self.board, self.name = board, name
        self.map_title.set(name)
        self.map_caption.set(caption)
        self.canvas.hover = None
        self._inspect(None)
        self.comparison.note_map_changed()
        self._reset(message)

    def _preset(self):
        name = self.preset.get()
        caption, board = PRESETS[name]
        self._set_map(board, name, caption, "Escenario cargado.")

    def _generate(self):
        try:
            values = [int(field.get()) for field in (self.width, self.height, self.foods, self.density, self.seed)]
        except ValueError:
            self.status.set("Escribe números enteros en los campos del mapa.")
            return
        try:
            board = generate_board(*values)
        except ValueError as error:
            self.status.set(str(error))
            return
        self._set_map(board, "Mapa generado", f"Semilla {values[-1]} · {board.width} × {board.height} · "
                      f"{len(board.food)} alimentos.", "Mapa generado y listo para explorar.")

    def _open(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=[("Mapa JSON", "*.json")])
        if not path:
            return
        try:
            source = Path(path)
            board = load_board(source)
        except (OSError, ValueError) as error:
            self.status.set(f"No se pudo abrir el mapa. {error}")
            return
        self._set_map(board, source.stem[:48], f"Mapa importado · {board.width} × {board.height}",
                      "Mapa cargado desde el archivo JSON.")

    def _save(self):
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json",
                                            filetypes=[("Mapa JSON", "*.json")], initialfile="mapa_hormiga.json")
        if path:
            try:
                save_board(Path(path), self.board)
            except OSError as error:
                self.status.set(f"No se pudo guardar el mapa. {error}")
                return
            self.status.set("Mapa guardado en JSON.")

    def _edit(self, cell, erase=False, drag=False):
        tool = "Borrar" if erase else self.tool.get()
        if tool == "Inspeccionar":
            return
        try:
            if tool in ("Inicio", "Meta"):
                if drag:
                    return
                field = "start" if tool == "Inicio" else "goal"
                updated = replace(self.board, **{field: cell})
            elif tool == "Borrar":
                updated = replace(self.board, walls=self.board.walls - {cell}, food=self.board.food - {cell})
            elif tool == "Obstáculo":
                walls = self.board.walls | {cell} if drag else self.board.walls ^ {cell}
                updated = replace(self.board, walls=walls)
            else:
                food = self.board.food | {cell} if drag else self.board.food ^ {cell}
                updated = replace(self.board, food=food)
        except ValueError as error:
            self.status.set(str(error))
            return
        if updated != self.board:
            self.board, self.name = updated, "Mapa editado"
            self.map_title.set(self.name)
            self.map_caption.set(f"{updated.width} × {updated.height} · {len(updated.food)} alimentos · "
                                 f"{len(updated.walls)} muros")
            self.comparison.note_map_changed()
            self._reset("Mapa actualizado.")
            self._inspect(cell)

    def _cancel(self, name):
        job = getattr(self, name)
        if job is not None:
            self.root.after_cancel(job)
            setattr(self, name, None)

    def _reset(self, message):
        self._cancel("search_job")
        self._cancel("play_job")
        self.search, self.route_index = None, None
        self.progress.set(0)
        self.status.set(message)
        self._refresh()

    def _run(self):
        if self.search_job is None:
            self._tick_search()
        else:
            self._cancel("search_job")
            self.status.set("Búsqueda en pausa.")
            self._refresh()

    def _tick_search(self):
        self.search_job = None
        steps, delay, _ = SPEEDS[self.speed.get()]
        self._advance(steps)
        if not self.search.finished:
            self.search_job = self.root.after(delay, self._tick_search)
        self._refresh()

    def _step(self):
        self._advance(1)
        self._refresh()

    def _advance(self, steps):
        if self.search is None:
            self.search = Search(self.board, self.algorithm.get())
        for _ in range(steps):
            self.search.step()
            if self.search.finished:
                break
        if self.search.path:
            self.timeline.configure(to=len(self.search.path) - 1)
            self.status.set("Ruta óptima encontrada. Reprodúcela o explórala con el deslizador.")
        elif self.search.finished:
            self.status.set("No hay ruta completa. Edita el mapa para abrir un paso o carga otro escenario.")
        else:
            remaining = self.search.remaining.bit_count()
            self.status.set(f"{self.search.algorithm} · {remaining} alimentos pendientes en el estado actual.")

    def _seek(self, value):
        if self.search and self.search.path:
            self._set_step(round(float(value)))

    def _set_step(self, index):
        self._cancel("play_job")
        end = len(self.search.path) - 1
        self.route_index = max(0, min(index, end))
        if self.route_index == end:
            self.status.set("Recorrido completo. La hormiga llegó a la meta con toda la comida.")
        else:
            self.status.set("Explorando la ruta encontrada.")
        self._refresh()

    def _move(self, increment):
        self._set_step((self.route_index or 0) + increment)

    def _toggle_play(self):
        if self.play_job is not None:
            self._cancel("play_job")
            self.status.set("Recorrido en pausa.")
        else:
            if self.route_index is None or self.route_index == len(self.search.path) - 1:
                self.route_index = 0
            self.play_job = self.root.after(SPEEDS[self.speed.get()][2], self._tick_play)
            self.status.set("Reproduciendo la ruta.")
        self._refresh()

    def _tick_play(self):
        self.play_job = None
        self.route_index += 1
        if self.route_index < len(self.search.path) - 1:
            self.play_job = self.root.after(SPEEDS[self.speed.get()][2], self._tick_play)
            self._refresh()
        else:
            self._set_step(self.route_index)

    def _refresh(self):
        search = self.search
        path = search.path if search else ()
        finished = bool(search and search.finished)
        running = self.search_job is not None
        self.run_button.configure(text="Pausar" if running else "Buscar ruta",
                                  state="disabled" if finished else "normal")
        self.step_button.configure(state="disabled" if running or finished else "normal")
        self.play_button.configure(text="Pausar" if self.play_job is not None else "Reproducir",
                                   state="normal" if path else "disabled")
        self.timeline.state(["!disabled"] if path else ["disabled"])
        step = self.route_index or 0
        self.back.state(["!disabled"] if path and step > 0 else ["disabled"])
        self.forward.state(["!disabled"] if path and step < len(path) - 1 else ["disabled"])
        expanded, queued, moves, gathered = self.metrics
        expanded.set(f"{search.expanded:,}" if search else "0")
        queued.set(f"{len(search.pending):,}" if search and not finished else "—")
        moves.set(str(len(path) - 1) if path else "—")
        self.progress.set(step)
        self.play_step.configure(text=f"Paso {step}/{len(path) - 1}" if path else "Paso —")
        collected = len(self.board.food.intersection(path[:step+1])) if path else 0
        gathered.set(f"{collected}/{len(self.board.food)}")
        self.canvas.render()


if __name__ == "__main__":
    window = tk.Tk()
    AntApp(window)
    window.mainloop()
