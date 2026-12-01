import tkinter as tk
from random import Random
from tkinter import ttk

from genetico import attacking_pairs, swap
from tablero import ChessBoard
from tema import ACCENT, FONT, INK, LINE, PAPER, metric


class Workshop(ttk.Frame):
    def __init__(self, parent, read_individual):
        super().__init__(parent, padding=(15, 13))
        self.read_individual = read_individual
        self.rng = Random()
        self.genes = read_individual()
        self.undo_stack = []
        self.marked = None
        self.size = tk.StringVar(value=str(len(self.genes)))
        self.show_attacks = tk.BooleanVar(value=True)
        self.stats = [tk.StringVar() for _ in range(3)]
        self.message = tk.StringVar(value="Elige una casilla para mover la reina de esa columna.")
        self.columnconfigure(0, weight=4)
        self.columnconfigure(1, weight=3, minsize=295)
        self.rowconfigure(1, weight=1)

        ttk.Label(self, text="Taller de tablero", style="Heading.TLabel").grid(row=0, column=0, sticky="w")
        self.board = ChessBoard(self, self.move)
        self.board.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        ttk.Checkbutton(self, text="Mostrar diagonales en conflicto", variable=self.show_attacks,
                        command=self._draw_board).grid(row=2, column=0, sticky="w")
        panel = ttk.Frame(self, padding=(11, 0, 0, 0))
        panel.grid(row=0, column=1, rowspan=3, sticky="nsew")
        ttk.Label(panel, text="Prueba una permutación", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Cada clic intercambia filas entre dos columnas. Así se conserva una reina "
                  "por fila y por columna.", wraplength=370, style="Hint.TLabel").pack(anchor="w", pady=(3, 9))

        controls = ttk.Frame(panel)
        controls.pack(fill="x")
        ttk.Label(controls, text="Reinas").pack(side="left")
        ttk.Entry(controls, textvariable=self.size, width=4).pack(side="left", padx=5)
        ttk.Button(controls, text="Crear tablero al azar", command=self.randomize).pack(side="left")
        actions = ttk.Frame(panel)
        actions.pack(fill="x", pady=(6, 8))
        ttk.Button(actions, text="Copiar de la evolución", style="Primary.TButton",
                   command=self.copy).pack(side="left")
        self.undo_button = ttk.Button(actions, text="Deshacer", command=self.undo)
        self.undo_button.pack(side="left", padx=6)
        form = ttk.Frame(panel)
        form.pack(fill="x", pady=(0, 8))
        self.column = tk.StringVar(value="A")
        self.row = tk.StringVar(value="1")
        ttk.Label(form, text="Col.").pack(side="left")
        self.column_box = ttk.Combobox(form, textvariable=self.column, state="readonly", width=3)
        self.column_box.pack(side="left", padx=(4, 6))
        ttk.Label(form, text="Fila").pack(side="left")
        self.row_box = ttk.Combobox(form, textvariable=self.row, state="readonly", width=3)
        self.row_box.pack(side="left", padx=(4, 6))
        ttk.Button(form, text="Mover", command=self.move_by_field).pack(side="left")

        metrics = ttk.Frame(panel)
        metrics.pack(fill="x", pady=(0, 8))
        for index, (name, variable) in enumerate(zip(("Reinas", "Conflictos", "Sin ataques"), self.stats)):
            metrics.columnconfigure(index, weight=1, uniform="stats")
            metric(metrics, name, variable).grid(row=0, column=index, sticky="ew", padx=(0, 3))

        ttk.Label(panel, text="Pares en conflicto", style="Subheading.TLabel").pack(anchor="w", pady=(1, 4))
        list_frame = ttk.Frame(panel)
        list_frame.pack(fill="both", expand=True)
        self.attack_list = tk.Listbox(list_frame, bg=PAPER, fg=INK, selectbackground=ACCENT,
                                      selectforeground="white", highlightthickness=1, highlightbackground=LINE,
                                      relief="flat", height=4, exportselection=False, font=(FONT, 10))
        self.attack_list.pack(side="left", fill="both", expand=True)
        bar = ttk.Scrollbar(list_frame, orient="vertical", command=self.attack_list.yview)
        bar.pack(side="right", fill="y")
        self.attack_list.configure(yscrollcommand=bar.set)
        ttk.Label(panel, textvariable=self.message, wraplength=370,
                  style="Hint.TLabel").pack(anchor="w", pady=(7, 0))
        self.refresh()

    def move(self, cell):
        if cell is None:
            return
        column, row = cell
        other = self.genes.index(row)
        if column == other:
            self.marked = column
            self._draw_board()
            self.message.set(f"La reina ya ocupa {chr(65+column)}{row+1}.")
            return
        self._set(swap(self.genes, column, other), column,
                  f"Se intercambiaron las filas de {chr(65+column)} y {chr(65+other)}.")

    def move_by_field(self):
        self.move((ord(self.column.get())-65, int(self.row.get())-1))

    def _set(self, genes, marked, message):
        if genes != self.genes:
            self.undo_stack.append(self.genes)
            self.genes = genes
        self.marked = marked
        self.size.set(str(len(self.genes)))
        self.message.set(message)
        self.refresh()

    def randomize(self):
        try:
            size = int(self.size.get())
            if not 1 <= size <= 24:
                raise ValueError
        except ValueError:
            self.message.set("Escribe un tamaño de 1 a 24 reinas.")
            return
        self._set(tuple(self.rng.sample(range(size), size)), None, "Tablero aleatorio creado.")

    def copy(self):
        self._set(self.read_individual(), None, "Se copió el tablero visible en Evolución.")

    def undo(self):
        if self.undo_stack:
            self.genes = self.undo_stack.pop()
            self.marked = None
            self.size.set(str(len(self.genes)))
            self.message.set("Se recuperó la distribución anterior.")
            self.refresh()

    def _draw_board(self):
        self.board.show(self.genes, self.show_attacks.get(), self.marked)

    def refresh(self):
        count = len(self.genes)
        pairs = attacking_pairs(self.genes)
        under_attack = {column for pair in pairs for column in pair}
        for variable, value in zip(self.stats, (count, len(pairs), count-len(under_attack))):
            variable.set(str(value))
        letters = tuple(chr(65+col) for col in range(count))
        rows = tuple(str(row+1) for row in range(count))
        self.column_box.configure(values=letters)
        self.row_box.configure(values=rows)
        if self.column.get() not in letters:
            self.column.set(letters[0])
        if self.row.get() not in rows:
            self.row.set(rows[0])
        self.attack_list.delete(0, "end")
        for first, second in pairs:
            self.attack_list.insert("end", f"  {letters[first]}{rows[self.genes[first]]} ↔ "
                                    f"{letters[second]}{rows[self.genes[second]]}")
        if not pairs:
            self.attack_list.insert("end", "  Ningún par se ataca.")
        self.undo_button.state(["!disabled"] if self.undo_stack else ["disabled"])
        self._draw_board()
