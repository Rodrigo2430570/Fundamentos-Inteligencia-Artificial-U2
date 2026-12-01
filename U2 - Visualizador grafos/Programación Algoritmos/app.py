"""Laboratorio de grafos: interfaz Qt con escalado de alta densidad nativo."""
import math
import sys
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame, QHBoxLayout,
                               QHeaderView, QMainWindow, QMessageBox, QPushButton,
                               QScrollArea, QSlider, QSplitter, QStackedWidget,
                               QTableView, QVBoxLayout, QWidget)

from algorithms import ALGORITHMS, number
from graph_data import load_graph, to_networkx
from graph_view import GraphCanvas
from matrix_view import MatrixPanel, NumericModel, configure_table, state_data
from playback import PlaybackClock
from ui_style import STYLESHEET, button, icon, label


class GraphApp(QMainWindow):
    SPEEDS = (.5, 1, 2, 5, 10, 25, 50, 100, 250, 500)

    def __init__(self):
        super().__init__()
        self.setWindowTitle('Laboratorio de grafos · Fundamentos de IA')
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1480, screen.width()-60), min(960, screen.height()-70))
        self.setMinimumSize(1040, 700)
        self.setStyleSheet(STYLESHEET)
        self.graph = load_graph()
        self.run = None
        self.step_index = 0
        self.visible_steps = []
        self.playing = False
        self.clock = PlaybackClock()
        self.last_tick = time.perf_counter()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)
        self.build_ui()
        self.change_algorithm()
        self.canvas.set_graph()

    def algorithm_name(self):
        return self.algorithm.currentText()

    def build_ui(self):
        root = QWidget()
        root.setObjectName('root')
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(24, 18, 24, 20)
        page.setSpacing(18)
        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        title_col.addWidget(label('Laboratorio de grafos', 'title'))
        title_col.addWidget(label('Fundamentos de IA  /  Explora, compara y comprende las rutas', 'subtitle'))
        header.addLayout(title_col)
        header.addStretch()
        self.graph_badge = label('', 'badge')
        header.addWidget(self.graph_badge)
        page.addLayout(header)
        body = QHBoxLayout()
        body.setSpacing(18)
        page.addLayout(body, 1)
        sidebar = QFrame()
        sidebar.setObjectName('sidebar')
        sidebar.setFixedWidth(250)
        sidebar_outer = QVBoxLayout(sidebar)
        sidebar_outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        sidebar_outer.addWidget(scroll)
        sidebar_content = QWidget()
        sidebar_content.setObjectName('sidebarContent')
        sidebar_content.setStyleSheet('QWidget#sidebarContent { background: transparent; }')
        scroll.setWidget(sidebar_content)
        side = QVBoxLayout(sidebar_content)
        side.setContentsMargins(19, 21, 19, 20)
        side.setSpacing(11)
        side.addWidget(label('CONFIGURACIÓN', 'eyebrow'))
        side.addWidget(label('Tu búsqueda', 'section'))
        side.addWidget(label('Algoritmo', 'muted'))
        self.algorithm = QComboBox()
        self.algorithm.addItems(list(ALGORITHMS))
        self.algorithm.currentTextChanged.connect(self.change_algorithm)
        side.addWidget(self.algorithm)
        self.description = label('', 'muted', True)
        self.description.setMinimumHeight(58)
        side.addWidget(self.description)
        endpoints = QHBoxLayout()
        self.source, self.target = QComboBox(), QComboBox()
        for title, combo, initial in [('Origen', self.source, '29'), ('Destino', self.target, '70')]:
            column = QVBoxLayout()
            column.setSpacing(5)
            column.addWidget(label(title, 'muted'))
            combo.addItems([str(x) for x in self.graph.labels])
            combo.setCurrentText(initial)
            combo.currentTextChanged.connect(self.invalidate)
            column.addWidget(combo)
            endpoints.addLayout(column)
        side.addLayout(endpoints)
        side.addWidget(button('Intercambiar', self.swap, symbol='swap'))
        side.addWidget(button('Preparar búsqueda', self.prepare, 'primary'))
        side.addSpacing(13)
        side.addWidget(label('VISUALIZACIÓN', 'eyebrow'))
        self.show_weights = QCheckBox('Mostrar pesos')
        self.show_weights.setChecked(True)
        self.show_weights.toggled.connect(lambda _: self.canvas.update())
        self.show_ids = QCheckBox('Identificar aristas')
        self.show_ids.toggled.connect(lambda _: self.canvas.update())
        side.addWidget(self.show_weights)
        side.addWidget(self.show_ids)
        self.only_changes = QCheckBox('Omitir pasos sin mejora')
        self.only_changes.setChecked(True)
        self.only_changes.toggled.connect(self.filter_steps)
        side.addWidget(self.only_changes)
        side.addWidget(label('Rueda para acercar. Arrastra el fondo o los nodos para acomodar la vista.', 'muted', True))
        side.addSpacing(14)
        side.addWidget(label('RESULTADO', 'eyebrow'))
        self.result_cost = label('—', 'result')
        side.addWidget(self.result_cost)
        self.result_text = label('Prepara una búsqueda para comenzar.', 'muted', True)
        self.result_text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        side.addWidget(self.result_text)
        side.addStretch(1)
        side.addSpacing(12)
        side.addWidget(button('Guía de uso', self.help))
        body.addWidget(sidebar)
        workspace = QVBoxLayout()
        workspace.setSpacing(12)
        body.addLayout(workspace, 1)
        top_card = QFrame()
        top_card.setObjectName('card')
        top_layout = QVBoxLayout(top_card)
        top_layout.setContentsMargins(1, 1, 1, 1)
        top_layout.setSpacing(0)
        nav = QHBoxLayout()
        nav.setContentsMargins(13, 10, 14, 8)
        self.graph_tab = button('Grafo', lambda: self.set_page(0), 'nav')
        self.matrix_tab = button('Matrices', self.open_matrices, 'nav')
        for tab in (self.graph_tab, self.matrix_tab):
            tab.setCheckable(True)
            nav.addWidget(tab)
        nav.addStretch()
        self.graph_caption = label('', 'muted')
        nav.addWidget(self.graph_caption)
        top_layout.addLayout(nav)
        self.pages = QStackedWidget()
        top_layout.addWidget(self.pages, 1)
        graph_page = QWidget()
        graph_layout = QVBoxLayout(graph_page)
        graph_layout.setContentsMargins(12, 0, 12, 8)
        graph_layout.setSpacing(4)
        toolbar = QHBoxLayout()
        self.layout_name = QComboBox()
        self.layout_name.addItems(['Original', 'Circular', 'Automática (NetworkX)'])
        self.layout_name.setFixedWidth(205)
        self.layout_name.currentTextChanged.connect(self.change_layout)
        toolbar.addWidget(self.layout_name)
        toolbar.addStretch()
        for symbol, callback, tooltip in [('minus', lambda: self.canvas.zoom(1/1.2), 'Alejar'),
                                           ('fit', lambda: self.canvas.fit(), 'Ajustar al espacio'),
                                           ('plus', lambda: self.canvas.zoom(1.2), 'Acercar')]:
            control = button('', callback, symbol=symbol, tooltip=tooltip)
            control.setFixedWidth(38)
            toolbar.addWidget(control)
        graph_layout.addLayout(toolbar)
        self.canvas = GraphCanvas(self)
        graph_layout.addWidget(self.canvas, 1)
        legend = label('<span style="color:#296bc6">● Origen / frontera</span>&nbsp;&nbsp;&nbsp;'
                       '<span style="color:#8b63b8">● Destino</span>&nbsp;&nbsp;&nbsp;'
                       '<span style="color:#d98a13">● Paso actual</span>&nbsp;&nbsp;&nbsp;'
                       '<span style="color:#07816d">● Ruta óptima</span>', 'muted')
        legend.setAlignment(Qt.AlignmentFlag.AlignCenter)
        graph_layout.addWidget(legend)
        self.pages.addWidget(graph_page)
        self.matrix_panel = MatrixPanel(self)
        self.pages.addWidget(self.matrix_panel)
        self.split = QSplitter(Qt.Orientation.Vertical)
        self.split.setChildrenCollapsible(False)
        self.split.addWidget(top_card)
        details = QFrame()
        details.setObjectName('card')
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(17, 12, 17, 12)
        details_layout.setSpacing(7)
        detail_top = QHBoxLayout()
        self.phase = label('Listo para explorar', 'section')
        self.counter = label('Sin iniciar', 'muted')
        detail_top.addWidget(self.phase)
        detail_top.addStretch()
        detail_top.addWidget(self.counter)
        details_layout.addLayout(detail_top)
        self.status = label('', 'muted', True)
        self.status.setMinimumHeight(34)
        details_layout.addWidget(self.status)
        self.distance_table = QTableView()
        configure_table(self.distance_table)
        self.distance_table.setMinimumHeight(95)
        self.distance_table.setMaximumHeight(190)
        self.distance_model = NumericModel(self)
        self.distance_table.setModel(self.distance_model)
        self.distance_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        details_layout.addWidget(self.distance_table)
        self.split.addWidget(details)
        self.split.setStretchFactor(0, 5)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes([550, 205])
        workspace.addWidget(self.split, 1)
        player = QFrame()
        player.setObjectName('card')
        player_layout = QVBoxLayout(player)
        player_layout.setContentsMargins(14, 10, 14, 10)
        player_layout.setSpacing(8)
        row = QHBoxLayout()
        self.play_button = button('Reproducir', self.toggle_play, 'primary', 'play')
        self.play_button.setMinimumWidth(132)
        row.addWidget(self.play_button)
        for symbol, callback, tooltip in [('restart', self.restart, 'Volver al inicio'),
                                           ('back', lambda: self.move(-1), 'Paso anterior'),
                                           ('next', lambda: self.move(1), 'Paso siguiente'),
                                           ('end', self.to_end, 'Ver resultado final')]:
            control = button('', callback, symbol=symbol, tooltip=tooltip)
            control.setFixedWidth(38)
            row.addWidget(control)
        row.addStretch()
        row.addWidget(label('Velocidad', 'muted'))
        self.speed = QComboBox()
        for speed in self.SPEEDS:
            self.speed.addItem(f'{number(speed)} pasos/s', speed)
        self.speed.setCurrentIndex(self.SPEEDS.index(5))
        self.speed.setMinimumWidth(125)
        self.speed.currentIndexChanged.connect(self.speed_changed)
        row.addWidget(self.speed)
        player_layout.addLayout(row)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.valueChanged.connect(self.seek)
        self.slider.setToolTip('Avanzar o retroceder a cualquier paso registrado')
        player_layout.addWidget(self.slider)
        workspace.addWidget(player)
        self.set_page(0)

    def selected_nodes(self):
        return self.graph.index(int(self.source.currentText())), self.graph.index(int(self.target.currentText()))

    def current_step(self):
        return self.run.steps[self.step_index] if self.run else None

    def is_final(self):
        return self.run is not None and self.step_index == len(self.run.steps)-1

    def change_algorithm(self, *_):
        directed = self.algorithm_name() == 'Bellman-Ford'
        self.graph = load_graph(directed)
        self.graph_badge.setText('Dirigido · 8 pesos negativos' if directed else 'No dirigido · pesos positivos')
        self.graph_caption.setText(f'{self.graph.n} nodos  ·  {self.graph.m} aristas')
        descriptions = {
            'Dijkstra': 'Explora primero la menor distancia. Usa la matriz de adyacencia ponderada.',
            'Bellman-Ford': 'Relaja aristas dirigidas desde incidencia, incluidos los ocho pesos negativos.',
            'Warshall-Floyd': 'Calcula todos los pares. Observa las matrices D y de siguiente salto.',
            'A* (A estrella)': 'Prioriza f = g + h para orientar la búsqueda hacia el destino.',
        }
        self.description.setText(descriptions[self.algorithm_name()])
        self.invalidate()
        self.matrix_panel.configure_algorithm()
        self.canvas.update()

    def invalidate(self, *_):
        self.pause()
        self.run = None
        self.step_index = 0
        self.visible_steps = []
        self.clock.reset()
        self.slider.blockSignals(True)
        self.slider.setRange(0, 0)
        self.slider.setValue(0)
        self.slider.blockSignals(False)
        self.phase.setText('Listo para explorar')
        self.status.setText('Elige los extremos y pulsa Reproducir. Abre Matrices para inspeccionar la representación del algoritmo.')
        self.counter.setText('Sin iniciar')
        self.result_cost.setText('—')
        self.result_text.setText('La ruta y su costo aparecerán al terminar.')
        self.render_tables()
        self.canvas.update()

    def swap(self):
        source, target = self.source.currentText(), self.target.currentText()
        self.source.blockSignals(True)
        self.target.blockSignals(True)
        self.source.setCurrentText(target)
        self.target.setCurrentText(source)
        self.source.blockSignals(False)
        self.target.blockSignals(False)
        self.invalidate()

    def prepare(self):
        self.pause()
        source, target = self.selected_nodes()
        self.run = ALGORITHMS[self.algorithm_name()](self.graph, source, target)
        self.step_index = 0
        self.filter_steps()

    def filter_steps(self, *_):
        self.pause()
        if not self.run:
            return
        self.visible_steps = [i for i, step in enumerate(self.run.steps)
                              if not self.only_changes.isChecked() or step.changed]
        self.step_index = min(self.visible_steps, key=lambda i: abs(i-self.step_index))
        self.slider.blockSignals(True)
        self.slider.setRange(0, len(self.visible_steps)-1)
        self.slider.blockSignals(False)
        self.render_step()

    def render_tables(self):
        self.distance_model.replace(*state_data(self))
        if self.pages.currentIndex() == 1:
            self.matrix_panel.refresh()

    def render_step(self):
        step = self.current_step()
        if not step:
            return
        self.phase.setText(step.phase)
        self.status.setText(step.message)
        self.counter.setText(f'Paso {self.visible_steps.index(self.step_index)+1} de {len(self.visible_steps)}')
        self.slider.blockSignals(True)
        self.slider.setValue(self.visible_steps.index(self.step_index))
        self.slider.blockSignals(False)
        if self.is_final():
            if self.run.cost == -math.inf:
                self.result_cost.setText('−∞')
                self.result_text.setText('Un ciclo negativo alcanzable afecta al destino. No existe mínimo finito.')
            elif not self.run.path:
                self.result_cost.setText('Sin ruta')
                self.result_text.setText('El destino es inalcanzable desde este origen.')
            else:
                self.result_cost.setText(number(self.run.cost))
                self.result_text.setText('Costo mínimo\n\n'+' → '.join(str(self.graph.labels[u]) for u in self.run.path))
        else:
            self.result_cost.setText('En curso')
            self.result_text.setText('Las distancias son provisionales hasta fijarse o terminar el algoritmo.')
        self.render_tables()
        self.canvas.update()

    def move(self, delta):
        self.pause()
        if not self.run:
            self.prepare()
        index = max(0, min(len(self.visible_steps)-1, self.visible_steps.index(self.step_index)+delta))
        self.step_index = self.visible_steps[index]
        self.clock.reset()
        self.render_step()

    def seek(self, value):
        if not self.run:
            return
        self.pause()
        self.step_index = self.visible_steps[max(0, min(len(self.visible_steps)-1, int(value)))]
        self.clock.reset()
        self.render_step()

    def restart(self):
        self.pause()
        if not self.run:
            self.prepare()
        self.step_index = 0
        self.clock.reset()
        self.render_step()

    def to_end(self):
        self.pause()
        if not self.run:
            self.prepare()
        self.step_index = len(self.run.steps)-1
        self.clock.reset()
        self.render_step()

    def pause(self):
        self.playing = False
        self.timer.stop()
        if hasattr(self, 'play_button'):
            self.play_button.setText('Reproducir')
            self.play_button.setIcon(icon('play', '#ffffff'))

    def toggle_play(self):
        if self.playing:
            self.pause()
            return
        if not self.run:
            self.prepare()
        if self.is_final():
            self.restart()
        self.playing = True
        self.last_tick = time.perf_counter()
        self.play_button.setText('Pausar')
        self.play_button.setIcon(icon('pause', '#ffffff'))
        self.timer.start()

    def speed_changed(self, *_):
        self.last_tick = time.perf_counter()

    def advance_playback(self, seconds):
        if not self.playing:
            return
        index = self.visible_steps.index(self.step_index)
        count = self.clock.advance(seconds, self.speed.currentData(), len(self.visible_steps)-1-index)
        if count:
            self.step_index = self.visible_steps[index+count]
            self.render_step()
        self.canvas.animate(self.clock.fraction)
        if self.is_final():
            self.pause()

    def tick(self):
        now = time.perf_counter()
        elapsed, self.last_tick = now-self.last_tick, now
        self.advance_playback(elapsed)

    def set_page(self, index):
        self.pages.setCurrentIndex(index)
        self.graph_tab.setChecked(index == 0)
        self.matrix_tab.setChecked(index == 1)
        if index == 1:
            self.matrix_panel.refresh()

    def open_matrices(self):
        self.set_page(1)

    def change_layout(self, *_):
        name = self.layout_name.currentText()
        if name == 'Original':
            self.canvas.positions = list(self.graph.positions)
        else:
            import networkx as nx
            graph = to_networkx(self.graph)
            coordinates = (nx.circular_layout(graph) if name == 'Circular' else
                           nx.spring_layout(graph, seed=42, weight=None, iterations=150))
            self.canvas.positions = [(520+430*float(coordinates[i][0]), 300+220*float(coordinates[i][1]))
                                     for i in range(self.graph.n)]
        self.canvas.fit()

    def keyPressEvent(self, event):
        if isinstance(QApplication.focusWidget(), (QComboBox, QSlider, QTableView, QPushButton)):
            super().keyPressEvent(event)
            return
        if event.key() == Qt.Key.Key_Space:
            self.toggle_play()
        elif event.key() == Qt.Key.Key_Right:
            self.move(1)
        elif event.key() == Qt.Key.Key_Left:
            self.move(-1)
        else:
            super().keyPressEvent(event)

    def help(self):
        QMessageBox.information(self, 'Guía del laboratorio',
            'Selecciona algoritmo, origen y destino. Reproducir prepara y anima la búsqueda.\n\n'
            'Controles: inicio, paso anterior, paso siguiente y resultado final. La barra permite ir a cualquier paso. '
            'Velocidad: de 0.5 a 500 pasos/s. A altas velocidades se muestran varios pasos por fotograma; '
            'todos permanecen disponibles al pausar y retroceder.\n\n'
            'MATRICES\nDijkstra y A*: adyacencia ponderada. Bellman-Ford: incidencia dirigida, '
            'pesos en el catálogo y distancias por pasada. Warshall-Floyd: distancias D y siguiente salto. '
            'Todos permiten consultar adyacencia, incidencia y estado actual.\n\n'
            'GRAFO\nRueda: zoom. Arrastra nodos o el fondo. Doble clic: ajustar. '
            'El cambio de distribución solo afecta el dibujo.\n\n'
            'Los algoritmos se implementan sobre matrices en algorithms.py. NetworkX se usa '
            'para las distribuciones alternativas y como referencia en las pruebas.')

    def closeEvent(self, event):
        self.pause()
        super().closeEvent(event)


def main():
    application = QApplication.instance() or QApplication(sys.argv)
    application.setStyle('Fusion')
    application.setFont(QFont('Segoe UI', 10))
    window = GraphApp()
    window.show()
    sys.exit(application.exec())


if __name__ == '__main__':
    main()
