from tkinter import ttk

BG = "#e9e8ef"
PAPER = "#fffefa"
INK = "#24243c"
MUTED = "#595771"
DEEP = "#201f38"
ACCENT = "#554790"
SECOND = "#307878"
LINE = "#d9d3e4"
SOFT = "#efebf5"
GOLD = "#925c25"
ALERT = "#ac3957"
FONT = "Segoe UI"


def apply_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=PAPER, foreground=INK, font=(FONT, 10),
                    bordercolor=LINE, lightcolor=PAPER, darkcolor=PAPER)
    style.configure("TFrame", background=PAPER)
    style.configure("TLabel", background=PAPER)
    style.configure("Heading.TLabel", font=(FONT, 14, "bold"))
    style.configure("Subheading.TLabel", font=(FONT, 11, "bold"))
    style.configure("Hint.TLabel", font=(FONT, 9), foreground=MUTED)
    style.configure("TButton", background=SOFT, padding=(10, 6), relief="flat")
    style.map("TButton", background=[("disabled", "#f3f0f6"), ("active", "#e7dff0")],
              foreground=[("disabled", "#797488")])
    style.configure("Primary.TButton", background=ACCENT, foreground="white")
    style.map("Primary.TButton", background=[("disabled", SOFT), ("active", "#41346f")])
    style.configure("TEntry", fieldbackground=PAPER, padding=(5, 3))
    style.configure("TCombobox", fieldbackground=PAPER, arrowcolor=ACCENT, padding=(5, 3))
    style.map("TCombobox", fieldbackground=[("readonly", PAPER)],
              selectbackground=[("readonly", PAPER)], selectforeground=[("readonly", INK)])
    style.configure("TCheckbutton", padding=(0, 3), font=(FONT, 9))
    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", padding=(15, 8), background="#ded8ea",
                    foreground=MUTED, font=(FONT, 10, "bold"))
    style.map("TNotebook.Tab", background=[("selected", PAPER)], foreground=[("selected", ACCENT)])
    style.configure("Detail.TNotebook", background=PAPER)
    style.configure("Detail.TNotebook.Tab", padding=(9, 7), font=(FONT, 9, "bold"))
    style.configure("Treeview", rowheight=29, background=PAPER, fieldbackground=PAPER)
    style.configure("Treeview.Heading", background=SOFT, padding=(6, 6), font=(FONT, 9, "bold"))
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
    style.configure("Horizontal.TScale", troughcolor=SOFT, background="#c4b7dc")
    style.configure("Metric.TFrame", background=SOFT)
    style.configure("Metric.TLabel", background=SOFT, font=(FONT, 17, "bold"), foreground=DEEP)
    style.configure("MetricName.TLabel", background=SOFT, font=(FONT, 9), foreground=MUTED)


def metric(parent, name, variable):
    card = ttk.Frame(parent, style="Metric.TFrame", padding=(10, 5))
    ttk.Label(card, textvariable=variable, style="Metric.TLabel").pack(anchor="w")
    ttk.Label(card, text=name, style="MetricName.TLabel").pack(anchor="w")
    return card
