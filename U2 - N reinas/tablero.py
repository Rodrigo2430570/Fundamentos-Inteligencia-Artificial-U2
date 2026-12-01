import tkinter as tk

from genetico import attacking_pairs
from tema import ACCENT, ALERT, FONT, GOLD, INK, MUTED, PAPER


class ChessBoard(tk.Canvas):
    def __init__(self, parent, select_cell=None):
        super().__init__(parent, bg=PAPER, highlightthickness=0, width=285, height=275)
        self.genes = ()
        self.layout = 0, 0, 1
        self.focus_column = None
        self.attacks = True
        self.hover = None
        self.bind("<Configure>", lambda event: self._draw())
        if select_cell:
            self.bind("<Motion>", self._motion)
            self.bind("<Leave>", lambda event: self._hover(None))
            self.bind("<Button-1>", lambda event: select_cell(self._cell_at(event)))

    def show(self, genes, attacks=True, focus=None):
        if len(self.genes) != len(genes):
            self.hover = None
        self.genes = genes
        self.attacks = attacks
        self.focus_column = focus
        self._draw()

    def _cell_at(self, event):
        left, top, size = self.layout
        col, row = int((event.x-left)//size), int((event.y-top)//size)
        if 0 <= col < len(self.genes) and 0 <= row < len(self.genes):
            return col, row
        return None

    def _motion(self, event):
        self._hover(self._cell_at(event))

    def _hover(self, cell):
        self.hover = cell
        self._hover_box()

    def _hover_box(self):
        self.delete("hover")
        if self.hover is not None:
            left, top, size = self.layout
            x, y = left + self.hover[0]*size, top + self.hover[1]*size
            self.create_rectangle(x+1, y+1, x+size-1, y+size-1, outline=ACCENT, width=2, tags="hover")

    def _draw(self):
        self.delete("all")
        n = len(self.genes)
        width, height = self.winfo_width(), self.winfo_height()
        if not n or width < 50 or height < 50:
            return
        tile = min((width-42)/n, (height-35)/n)
        left = (width - tile*n)/2 + 6
        top = (height - tile*n)/2 - 4
        self.layout = left, top, tile
        self.create_rectangle(left-3, top-3, left+n*tile+3, top+n*tile+3, fill="#524863", outline="")
        focus = self.focus_column
        for row in range(n):
            for col in range(n):
                x, y = left + col*tile, top + row*tile
                shades = ("#f4ecdc", "#b5a6ba") if focus != col else ("#f1d7a8", "#cea979")
                self.create_rectangle(x, y, x+tile, y+tile, fill=shades[(row+col)%2], outline="")
        font = (FONT, max(6, min(10, int(tile*.38))))
        for index in range(n):
            offset = (index+.5)*tile
            self.create_text(left+offset, top+n*tile+12, text=chr(65+index), fill=MUTED, font=font)
            self.create_text(left-12, top+offset, text=str(index+1), fill=MUTED, font=font)
        centers = [(left+(column+.5)*tile, top+(row+.5)*tile)
                   for column, row in enumerate(self.genes)]
        pairs = attacking_pairs(self.genes)
        in_conflict = {index for pair in pairs for index in pair}
        if self.attacks:
            for a, b in pairs:
                if focus is None or focus in (a, b):
                    self.create_line(*centers[a], *centers[b], fill="#fff0eb",
                                     width=max(2, min(5, tile*.11)))
                    self.create_line(*centers[a], *centers[b], fill=ALERT, dash=(4, 3),
                                     width=max(1, min(2, tile*.06)))
        for col, (x, y) in enumerate(centers):
            color = ALERT if col in in_conflict else INK
            if col == focus:
                r = tile*.44
                self.create_oval(x-r, y-r, x+r, y+r, outline=GOLD, width=2)
            self._queen(x, y, min(tile, 68), color)
        self._hover_box()

    def _queen(self, x, y, tile, color):
        points = ((-.32, -.17), (-.17, -.05), (0, -.29), (.17, -.05), (.32, -.17),
                  (.23, .17), (-.23, .17))
        coords = [v for dx, dy in points for v in (x+dx*tile, y+dy*tile)]
        self.create_polygon(*coords, fill=color, outline=PAPER)
        self.create_rectangle(x-.23*tile, y+.18*tile, x+.23*tile, y+.29*tile,
                              fill=color, outline=PAPER)
        if tile >= 26:
            for dx, dy in ((-.32, -.17), (0, -.29), (.32, -.17)):
                cx, cy = x+dx*tile, y+dy*tile
                r = tile*.035
                self.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline=PAPER)
