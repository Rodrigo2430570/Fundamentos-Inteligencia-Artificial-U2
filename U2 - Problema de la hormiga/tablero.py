import tkinter as tk

from tema import ACCENT, DEEP, FOOD, FONT, FRONTIER, GOAL, INK, MUTED, PAPER, PATH, VISITED, WALL


class MapCanvas(tk.Canvas):
    def __init__(self, parent, read_view, edit, inspect):
        super().__init__(parent, bg=PAPER, highlightthickness=0, width=410, height=230)
        self.read_view, self.edit, self.inspect = read_view, edit, inspect
        self.layout = 0, 0, 1
        self.hover = None
        self.stroke = set()
        self.bind("<Configure>", lambda event: self.render())
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", self._leave)
        self.bind("<ButtonPress-1>", self._start)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonPress-3>", self._erase)

    def cell_at(self, event):
        board = self.read_view()[0]
        left, top, tile = self.layout
        x, y = int((event.x - left) // tile), int((event.y - top) // tile)
        if 0 <= x < board.width and 0 <= y < board.height:
            return x, y
        return None

    def _motion(self, event):
        cell = self.cell_at(event)
        if self.hover != cell:
            self.hover = cell
            self.inspect(cell)
            self._outline_hover()

    def _leave(self, event):
        self.hover = None
        self.inspect(None)
        self.delete("hover")

    def _start(self, event):
        self.stroke.clear()
        self._paint(event, drag=False)

    def _drag(self, event):
        self._paint(event, drag=True)

    def _erase(self, event):
        cell = self.cell_at(event)
        if cell is not None:
            self.edit(cell, erase=True)

    def _paint(self, event, drag):
        self._motion(event)
        if self.hover is not None and self.hover not in self.stroke:
            self.stroke.add(self.hover)
            self.edit(self.hover, drag=drag)

    def _center(self, cell):
        left, top, tile = self.layout
        return left + (cell[0] + .5)*tile, top + (cell[1] + .5)*tile

    def _outline_hover(self):
        self.delete("hover")
        if self.hover is not None:
            cx, cy = self._center(self.hover)
            r = self.layout[2] / 2 - 2
            if r > 0:
                self.create_rectangle(cx-r, cy-r, cx+r, cy+r, outline=GOAL, width=2, tags="hover")

    def render(self):
        self.delete("all")
        board, search, step, show_visited, show_frontier = self.read_view()
        width, height = self.winfo_width(), self.winfo_height()
        if width < 40 or height < 40:
            return
        tile = min((width-38) / board.width, (height-35) / board.height)
        left, top = (width-tile*board.width)/2 + 8, (height-tile*board.height)/2 + 8
        self.layout = left, top, tile
        font = (FONT, max(7, min(10, int(tile*.25))))
        for x in range(board.width):
            self.create_text(left + (x+.5)*tile, top-10, text=chr(65+x), fill=MUTED, font=font)
        for y in range(board.height):
            self.create_text(left-12, top+(y+.5)*tile, text=str(y+1), fill=MUTED, font=font)
        path = search.path if search else ()
        for y in range(board.height):
            for x in range(board.width):
                cell = x, y
                cx, cy = self._center(cell)
                r = tile/2
                fill = "#eef1e7" if (x+y)%2 else "#e7eddf"
                if cell in board.walls:
                    fill = WALL
                elif search is not None:
                    if show_visited and cell in search.visited:
                        fill = VISITED
                    if show_frontier and not search.finished and cell in search.frontier:
                        fill = FRONTIER
                self.create_rectangle(cx-r+1, cy-r+1, cx+r-1, cy+r-1, fill=fill, outline="")
                if cell in board.walls and tile >= 20:
                    self.create_line(cx-r*.48, cy-r*.17, cx+r*.48, cy-r*.17, fill="#718379")
                    self.create_line(cx-r*.33, cy+r*.18, cx+r*.31, cy+r*.18, fill="#718379")
        if path:
            self._route(path, "#8aafa2", tile*.15)
            if step is not None and step > 0:
                self._route(path[:step+1], PATH, tile*.18)
        elif search and search.active is not None:
            cx, cy = self._center(search.active)
            r = tile*.33
            self.create_rectangle(cx-r, cy-r, cx+r, cy+r, outline=DEEP, width=2)

        collected = set(path[:step+1]) if step is not None else set()
        for cell in board.food:
            cx, cy = self._center(cell)
            r = tile*.25
            if cell in collected:
                self.create_oval(cx-r*.50, cy-r*.50, cx+r*.50, cy+r*.50, fill=PAPER, outline=FOOD)
            else:
                self.create_polygon(cx, cy-r, cx+r, cy, cx, cy+r, cx-r, cy,
                                    fill=FOOD, outline=PAPER)
                self.create_line(cx-r*.25, cy, cx, cy-r*.27, fill="#ffdcaf", width=1)
        for cell, label, color in ((board.start, "I", ACCENT), (board.goal, "M", GOAL)):
            cx, cy = self._center(cell)
            r = tile*.31
            self.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline=PAPER, width=1)
            self.create_text(cx, cy, text=label, fill=PAPER,
                             font=(FONT, max(7, int(tile*.28)), "bold"))
        if step is not None:
            self._ant(*self._center(path[step]), tile)
        self._outline_hover()

    def _route(self, path, color, width):
        points = [value for cell in path for value in self._center(cell)]
        self.create_line(*points, fill=color, width=max(2, width), joinstyle="round", capstyle="round")

    def _ant(self, x, y, tile):
        r = tile*.37
        self.create_oval(x-r, y-r, x+r, y+r, fill=PAPER, outline=DEEP)
        for offset in (-.12, 0, .11):
            for side in (-1, 1):
                self.create_line(x+tile*offset, y, x+tile*(offset-.04), y+side*tile*.18,
                                 fill=INK, width=max(1, tile*.04))
        for offset, radius in ((-.14, .12), (0, .08), (.13, .09)):
            cx = x + tile*offset
            r = tile*radius
            self.create_oval(cx-r, y-r, cx+r, y+r, fill=INK, outline="")
