"""Tablas numéricas reutilizables y matrices pertinentes a cada algoritmo."""
import csv
import math

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QMessageBox, QPushButton, QTableView, QVBoxLayout, QWidget)

from algorithms import number


class NumericModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.headers, self.labels, self.rows, self.cells = [], [], [], set()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        value = self.rows[index.row()][index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            return number(value) if isinstance(value, (int, float)) else str(value)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return Qt.AlignmentFlag.AlignCenter
        if role == Qt.ItemDataRole.BackgroundRole and (index.row(), index.column()) in self.cells:
            return QColor('#ffedbd')
        if role == Qt.ItemDataRole.ForegroundRole:
            if isinstance(value, (int, float)) and value < 0:
                return QColor('#b5284c')
            if value == math.inf or value == '—':
                return QColor('#98a5b5')
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            return str(self.headers[section] if orientation == Qt.Orientation.Horizontal else self.labels[section])
        return None

    def replace(self, headers, labels, rows, cells=()):
        structure_changed = list(headers) != self.headers or list(labels) != self.labels
        if structure_changed:
            self.beginResetModel()
        self.headers, self.labels = list(headers), list(labels)
        self.rows, self.cells = [list(row) for row in rows], set(cells)
        if structure_changed:
            self.endResetModel()
        elif self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows)-1, len(self.headers)-1))


def configure_table(table):
    table.setAlternatingRowColors(True)
    table.setShowGrid(True)
    table.setWordWrap(False)
    table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
    table.setSelectionBehavior(QTableView.SelectionBehavior.SelectItems)
    table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
    table.setFont(QFont('Segoe UI', 10))
    table.verticalHeader().setDefaultSectionSize(31)
    table.verticalHeader().setMinimumWidth(52)
    table.horizontalHeader().setDefaultSectionSize(68)
    table.horizontalHeader().setMinimumSectionSize(48)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    table.setCornerButtonEnabled(False)


def state_data(app):
    graph, step = app.graph, app.current_step()
    source, target = app.selected_nodes()
    distances = step.distances if step else tuple(0 if i == source else math.inf for i in range(graph.n))
    parents = step.parents if step else (-1,)*graph.n
    astar = app.algorithm_name() == 'A* (A estrella)'
    headers = ['Distancia g', 'Predecesor', 'h', 'f = g + h', 'Estado'] if astar else ['Distancia', 'Predecesor', 'Estado']
    rows, cells = [], []
    for i in range(graph.n):
        parent = graph.labels[parents[i]] if parents[i] != -1 else '—'
        final = app.is_final()
        state = ('Ciclo negativo' if distances[i] == -math.inf else 'Sin alcanzar' if distances[i] == math.inf
                 else 'En ruta óptima' if final and i in app.run.path
                 else 'Fijado' if step and i in step.settled
                 else 'Actual' if step and i in step.active
                 else 'Frontera' if step and i in step.frontier
                 else 'Calculado' if final and app.algorithm_name() in ('Bellman-Ford', 'Warshall-Floyd') else 'Provisional')
        values = [distances[i], parent]
        if astar:
            h = app.run.heuristic[i] if app.run else None
            values += [h if h is not None else '—', distances[i]+h if h is not None else '—']
        rows.append(values+[state])
        if step and i in step.active:
            cells.extend((i, j) for j in range(len(headers)))
    return headers, graph.labels, rows, cells


class MatrixPanel(QWidget):
    DEFAULTS = {'Dijkstra': 'weights', 'Bellman-Ford': 'incidence',
                'Warshall-Floyd': 'floyd', 'A* (A estrella)': 'weights'}

    def __init__(self, app):
        super().__init__()
        self.app = app
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        top = QHBoxLayout()
        self.selector = QComboBox()
        self.selector.setMinimumWidth(290)
        self.selector.currentIndexChanged.connect(self.refresh)
        top.addWidget(self.selector)
        top.addStretch()
        self.dimensions = QLabel()
        self.dimensions.setObjectName('muted')
        top.addWidget(self.dimensions)
        export = QPushButton('Exportar CSV')
        export.clicked.connect(self.export)
        top.addWidget(export)
        layout.addLayout(top)
        self.explanation = QLabel()
        self.explanation.setWordWrap(True)
        self.explanation.setObjectName('muted')
        layout.addWidget(self.explanation)
        self.model = NumericModel(self)
        self.table = QTableView()
        configure_table(self.table)
        self.table.setModel(self.model)
        layout.addWidget(self.table, 1)
        self.note = QLabel('Filas y columnas identificadas por nodo. Los valores negativos aparecen en rojo.')
        self.note.setObjectName('muted')
        layout.addWidget(self.note)

    def configure_algorithm(self):
        self.selector.blockSignals(True)
        self.selector.clear()
        entries = [('Adyacencia ponderada · W', 'weights'), ('Incidencia · B', 'incidence'),
                   ('Estado del algoritmo', 'state'), ('Adyacencia de cantidad', 'count'), ('Catálogo de aristas', 'edges')]
        if self.app.algorithm_name() == 'Warshall-Floyd':
            entries = [('Distancias · D', 'floyd'), ('Siguiente salto', 'next')]+entries
        if self.app.algorithm_name() == 'Bellman-Ford':
            entries.insert(2, ('Distancias por pasada', 'passes'))
        for title, key in entries:
            self.selector.addItem(title, key)
        self.selector.setCurrentIndex(self.selector.findData(self.DEFAULTS[self.app.algorithm_name()]))
        self.selector.blockSignals(False)
        self.refresh()

    def refresh(self, *_):
        g, step = self.app.graph, self.app.current_step()
        key = self.selector.currentData()
        if not key:
            return
        headers, labels, rows, cells = g.labels, g.labels, g.adjacency, ()
        explanation = 'W[i,j] es el peso mínimo de i a j. ∞ indica ausencia de arista; la diagonal es 0. Las dos paralelas se conservan en incidencia.'
        if key == 'incidence':
            headers, rows = [f'e{i+1}' for i in range(g.m)], g.incidence
            explanation = ('Incidencia dirigida: −1 en el origen, +1 en el destino; 0 en los demás nodos. '
                           if g.directed else 'Incidencia no dirigida: +1 en ambos extremos; 0 en los demás nodos. ')
            explanation += 'Estos signos representan orientación, no pesos. Los pesos están en Catálogo de aristas.'
            cells = tuple((i, e) for e in step.edges for i in range(g.n) if g.incidence[i][e]) if step else ()
        elif key == 'count':
            rows = g.multiplicity()
            explanation = 'Cantidad de aristas entre nodos. El valor 2 entre 12 y 16 representa las dos aristas paralelas.'
        elif key == 'edges':
            headers, labels = ['Origen / extremo A', 'Destino / extremo B', 'Peso'], [f'e{i+1}' for i in range(g.m)]
            rows = [[g.labels[u], g.labels[v], w] for u, v, w in (g.edge(e) for e in range(g.m))]
            explanation = 'Cada fila corresponde a una columna de incidencia. Los pesos negativos se conservan con su signo.'
            cells = tuple((e, j) for e in step.edges for j in range(3)) if step else ()
        elif key == 'state':
            headers, labels, rows, cells = state_data(self.app)
            explanation = 'Valores del paso seleccionado. Retroceder restaura la misma instantánea; las distancias pueden ser provisionales.'
        elif key == 'floyd':
            rows = step.matrix if step else g.adjacency
            cells = step.cells if step else ()
            explanation = 'D[i,j] es el costo de i a j con los intermediarios permitidos hasta este paso. Ámbar: celda actualizada y celdas comparadas.'
        elif key == 'next':
            matrix = step.next_matrix if step else [[j if math.isfinite(g.adjacency[i][j]) else -1 for j in range(g.n)] for i in range(g.n)]
            rows = [[g.labels[value] if value != -1 else '—' for value in row] for row in matrix]
            cells = step.cells[:1] if step else ()
            explanation = 'Siguiente nodo de la ruta de la fila i hacia la columna j. «—» indica que aún no hay ruta.'
        elif key == 'passes':
            headers, labels, rows = g.labels, ['Inicial'], [[0 if i == self.app.selected_nodes()[0] else math.inf for i in range(g.n)]]
            if self.app.run:
                for snapshot in self.app.run.steps[:self.app.step_index+1]:
                    if snapshot.phase.startswith('Fin de pasada'):
                        labels.append(snapshot.phase.replace('Fin de ', '').capitalize())
                        rows.append(snapshot.distances)
                if step and tuple(rows[-1]) != step.distances:
                    labels.append('Actual')
                    rows.append(step.distances)
            explanation = 'Cada fila conserva las distancias al cerrar una pasada de Bellman-Ford. «Actual» muestra las relajaciones de la pasada en curso.'
        self.model.replace(headers, labels, rows, cells)
        self.explanation.setText(explanation)
        self.dimensions.setText(f'{len(rows)} × {len(headers)}')
        small = key in ('state', 'edges')
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch if small else QHeaderView.ResizeMode.Interactive)
        if not small:
            for i in range(len(headers)):
                self.table.setColumnWidth(i, 68)

    def export(self):
        filename, _ = QFileDialog.getSaveFileName(self, 'Exportar matriz actual',
                                                 f'{self.app.algorithm_name()}_{self.selector.currentData()}.csv', 'CSV (*.csv)')
        if filename:
            self.write_csv(filename)

    def write_csv(self, filename):
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as file:
                writer = csv.writer(file)
                writer.writerow(['Nodo / arista / pasada', *self.model.headers])
                for label, row in zip(self.model.labels, self.model.rows):
                    writer.writerow([label, *[number(v) if isinstance(v, (int, float)) else v for v in row]])
        except OSError as error:
            QMessageBox.critical(self, 'No se pudo exportar', str(error))
