from tkinter import ttk

BG = "#edece5"
PAPER = "#fffdf7"
INK = "#1e362e"
MUTED = "#53665b"
ACCENT = "#21614e"
DEEP = "#173e33"
LINE = "#d4ded1"
SOFT = "#e8eee2"
FOOD = "#b15821"
GOAL = "#526b88"
WALL = "#4f655c"
VISITED = "#c4ded0"
FRONTIER = "#e9c886"
PATH = "#2b7962"
FONT = "Segoe UI"


def apply_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), foreground=INK, background=PAPER,
                    bordercolor=LINE, lightcolor=PAPER, darkcolor=PAPER)
    style.configure("TFrame", background=PAPER)
    style.configure("TLabel", background=PAPER)
    style.configure("Heading.TLabel", font=(FONT, 14, "bold"))
    style.configure("Hint.TLabel", font=(FONT, 9), foreground=MUTED)
    style.configure("Metric.TFrame", background=SOFT)
    style.configure("Metric.TLabel", font=(FONT, 18, "bold"), background=SOFT)
    style.configure("MetricName.TLabel", font=(FONT, 9), foreground=MUTED, background=SOFT)
    style.configure("TButton", background=SOFT, padding=(10, 6), relief="flat")
    style.map("TButton", background=[("active", "#dbe7d9"), ("disabled", "#eff1e9")],
              foreground=[("disabled", "#727d73")])
    style.configure("Primary.TButton", background=ACCENT, foreground="white")
    style.map("Primary.TButton", background=[("active", DEEP), ("disabled", SOFT)])
    style.configure("TCombobox", fieldbackground=PAPER, arrowcolor=ACCENT, padding=(5, 3))
    style.map("TCombobox", fieldbackground=[("readonly", PAPER)],
              selectbackground=[("readonly", PAPER)], selectforeground=[("readonly", INK)])
    style.configure("TEntry", fieldbackground=PAPER, padding=(4, 3))
    style.configure("TCheckbutton", font=(FONT, 9), padding=(0, 2))
    style.configure("TNotebook", borderwidth=0, background=BG, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", padding=(17, 8), background="#dfe8da",
                    foreground=MUTED, font=(FONT, 10, "bold"))
    style.map("TNotebook.Tab", background=[("selected", PAPER)],
              foreground=[("selected", ACCENT)])
    style.configure("Panel.TNotebook", background=PAPER)
    style.configure("Horizontal.TScale", troughcolor=SOFT, background="#b9d3c6")
    style.configure("Treeview", rowheight=35, fieldbackground=PAPER, background=PAPER)
    style.configure("Treeview.Heading", background=SOFT, padding=(6, 7), font=(FONT, 9, "bold"))
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])


def metric(parent, name, variable):
    card = ttk.Frame(parent, style="Metric.TFrame", padding=(9, 4))
    ttk.Label(card, textvariable=variable, style="Metric.TLabel").pack(anchor="w")
    ttk.Label(card, text=name, style="MetricName.TLabel").pack(anchor="w")
    return card
