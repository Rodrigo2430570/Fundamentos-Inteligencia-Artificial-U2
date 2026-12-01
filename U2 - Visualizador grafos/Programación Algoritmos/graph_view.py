"""Dibujo vectorial con antialiasing y soporte nativo de alta densidad de Qt."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QSize
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from algorithms import number


class GraphCanvas(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.positions = []
        self.paths = {}
        self.scale = 1.0
        self.offset = QPointF()
        self.drag_node = None
        self.dragging = False
        self.last_mouse = QPointF()
        self.pulse = 0.0
        self.auto_fit = True
        self.setMinimumSize(400, 260)
        self.setMouseTracking(True)
        self.setAccessibleName('Grafo interactivo: rueda para zoom, arrastrar para mover')

    def sizeHint(self):
        return QSize(1000, 560)

    def set_graph(self):
        self.positions = list(self.app.graph.positions)
        self.fit()

    def fit(self):
        if not self.positions:
            return
        xs, ys = zip(*self.positions)
        left, right, top, bottom = min(xs)-42, max(xs)+42, min(ys)-50, max(ys)+40
        self.scale = min((self.width()-36)/(right-left), (self.height()-36)/(bottom-top))
        self.offset = QPointF((self.width()-(left+right)*self.scale)/2,
                              (self.height()-(top+bottom)*self.scale)/2)
        self.auto_fit = True
        self.update()

    def resizeEvent(self, event):
        if self.auto_fit:
            self.fit()
        super().resizeEvent(event)

    def point(self, i):
        x, y = self.positions[i]
        return QPointF(x*self.scale, y*self.scale) + self.offset

    def zoom(self, factor, center=None):
        center = center or QPointF(self.width()/2, self.height()/2)
        new_scale = max(.25, min(5.0, self.scale*factor))
        self.offset = center - (center-self.offset)*(new_scale/self.scale)
        self.scale = new_scale
        self.auto_fit = False
        self.update()

    def wheelEvent(self, event):
        self.zoom(1.13 if event.angleDelta().y() > 0 else 1/1.13, event.position())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self.last_mouse = event.position()
        self.drag_node = None
        radius = self.radius()
        for i in range(len(self.positions)):
            delta = self.point(i) - event.position()
            if math.hypot(delta.x(), delta.y()) < radius+5:
                self.drag_node = i
                break
        self.dragging = True
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if not self.dragging:
            return
        delta = event.position() - self.last_mouse
        if self.drag_node is None:
            self.offset += delta
        else:
            x, y = self.positions[self.drag_node]
            self.positions[self.drag_node] = (x+delta.x()/self.scale, y+delta.y()/self.scale)
        self.last_mouse = event.position()
        self.auto_fit = False
        self.update()

    def mouseReleaseEvent(self, event):
        self.dragging = False
        self.drag_node = None
        self.unsetCursor()

    def mouseDoubleClickEvent(self, event):
        self.fit()

    def radius(self):
        return max(16, min(24, 18*self.scale))

    def draw(self):
        self.update()

    def animate(self, progress):
        self.pulse = progress
        self.update()

    @staticmethod
    def bezier(start, control, end, t):
        return start*((1-t)**2) + control*(2*(1-t)*t) + end*(t*t)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        painter.fillRect(self.rect(), QColor('#ffffff'))
        if not self.positions:
            return
        graph, step = self.app.graph, self.app.current_step()
        final = self.app.is_final()
        route_edges = set(self.app.run.path_edges) if final else set()
        route_nodes = set(self.app.run.path) if final else set()
        active_edges = set(step.edges) if step and not final else set()
        active_nodes = set(step.active) if step and not final else set()
        settled, frontier = (set(step.settled), set(step.frontier)) if step else (set(), set())
        radius = self.radius()
        self.paths = {}
        label_data = []
        # Pintar primero las aristas de fondo y después las resaltadas.
        edge_order = sorted(range(graph.m), key=lambda e: e in active_edges or e in route_edges)
        for e in edge_order:
            u, v, weight = graph.edge(e)
            start, end = self.point(u), self.point(v)
            delta = end-start
            curve = 0
            pair = {graph.labels[u], graph.labels[v]}
            if pair == {1, 7}:
                curve = .32 if graph.labels[u] == 1 else -.32
            elif pair == {12, 16} and weight == 16:
                curve = -.43 if graph.labels[u] == 12 else .43
            control = (start+end)/2 + QPointF(-delta.y(), delta.x())*curve

            def trim(point):
                vector = control-point
                length = max(1, math.hypot(vector.x(), vector.y()))
                return point+vector*((radius+3)/length)

            start, end = trim(start), trim(end)
            self.paths[e] = (start, control, end)
            path = QPainterPath(start)
            path.quadTo(control, end)
            color = '#07816d' if e in route_edges else '#d98a13' if e in active_edges else '#8a9baf'
            width = 3.2 if e in route_edges or e in active_edges else 1.25
            painter.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            if graph.directed:
                direction = end-control
                length = max(1, math.hypot(direction.x(), direction.y()))
                unit = direction/length
                perpendicular = QPointF(-unit.y(), unit.x())
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(color))
                painter.drawPolygon(QPolygonF([end, end-unit*9+perpendicular*3.8,
                                               end-unit*9-perpendicular*3.8]))
            if self.app.show_weights.isChecked():
                center = self.bezier(start, control, end, .49)
                text = f'e{e+1} · {number(weight)}' if self.app.show_ids.isChecked() else number(weight)
                label_data.append((center, text, weight < 0, color if e in route_edges or e in active_edges else None))
        font = QFont('Segoe UI', 9)
        for center, text, negative, highlight in label_data:
            font.setWeight(QFont.Weight.DemiBold if negative else QFont.Weight.Normal)
            painter.setFont(font)
            bounds = painter.fontMetrics().boundingRect(text).adjusted(-4, -2, 4, 2)
            rect = QRectF(bounds)
            rect.moveCenter(center)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor('#fff0f2' if negative else '#ffffff'))
            painter.drawRoundedRect(rect, 4, 4)
            painter.setPen(QColor(highlight or ('#bc274b' if negative else '#53677d')))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        source, target = self.app.selected_nodes()
        for i, label in enumerate(graph.labels):
            point = self.point(i)
            fill, outline, foreground = '#dcecf8', '#85a8c7', '#234762'
            if i in settled:
                fill, outline = '#ddf1eb', '#6fae9e'
            if i in frontier:
                fill, outline = '#e6f0ff', '#487cce'
            if i in active_nodes:
                fill, outline = '#fff0cf', '#d98a13'
            if i in route_nodes:
                fill, outline, foreground = '#07816d', '#07816d', '#ffffff'
            if i == source or i == target:
                painter.setPen(QPen(QColor('#296bc6' if i == source else '#8b63b8'), 1.7,
                                    Qt.PenStyle.SolidLine if i == source else Qt.PenStyle.DashLine))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(point, radius+4, radius+4)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor('#e8edf3'))
            painter.drawEllipse(point+QPointF(0, 2), radius+1, radius+1)
            painter.setPen(QPen(QColor(outline), 1.3))
            painter.setBrush(QColor(fill))
            painter.drawEllipse(point, radius, radius)
            painter.setFont(QFont('Segoe UI', 10, QFont.Weight.DemiBold))
            painter.setPen(QColor(foreground))
            painter.drawText(QRectF(point.x()-radius, point.y()-radius, radius*2, radius*2),
                             Qt.AlignmentFlag.AlignCenter, str(label))
        if self.app.playing and step and step.edges and not final:
            e = step.edges[0]
            progress = self.pulse
            u, _, _ = graph.edge(e)
            if not graph.directed and step.active and step.active[0] != u:
                progress = 1-progress
            point = self.bezier(*self.paths[e], progress)
            painter.setPen(QPen(QColor('#ffffff'), 2))
            painter.setBrush(QColor('#d98a13'))
            painter.drawEllipse(point, 4.5, 4.5)
