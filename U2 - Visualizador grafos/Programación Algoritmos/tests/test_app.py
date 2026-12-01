"""Integración real de widgets Qt en modo offscreen, sin controlar el escritorio."""
import csv
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app import GraphApp
from algorithms import ALGORITHMS
from matrix_view import MatrixPanel
from playback import PlaybackClock


class PlaybackTests(unittest.TestCase):
    def test_rates_above_frame_rate_preserve_all_steps(self):
        clock = PlaybackClock()
        count = sum(clock.advance(.016, 500, 10000) for _ in range(125))
        self.assertEqual(count, 1000)
        self.assertEqual(clock.fraction, 0)
        clock.reset()
        self.assertEqual(clock.advance(10, 500, 17), 17)
        self.assertEqual(clock.fraction, 0)

    def test_slow_playback_accumulates_fraction(self):
        clock = PlaybackClock()
        self.assertEqual(clock.advance(1, .5, 10), 0)
        self.assertEqual(clock.advance(1, .5, 10), 1)


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])
        cls.qt.setStyle('Fusion')
        for filename in ('segoeui.ttf', 'seguisb.ttf', 'segoeuib.ttf'):
            path = Path('C:/Windows/Fonts')/filename
            if path.exists():
                QFontDatabase.addApplicationFont(str(path))

    def setUp(self):
        self.dialog_patch = patch('matrix_view.QMessageBox.critical', side_effect=RuntimeError('Falló la exportación CSV'))
        self.dialog_patch.start()
        self.app = GraphApp()
        self.app.resize(1480, 960)
        self.app.show()
        self.qt.processEvents()

    def tearDown(self):
        self.app.close()
        self.qt.processEvents()
        self.dialog_patch.stop()

    def test_controls_and_correct_matrix_for_each_algorithm(self):
        app = self.app
        for name in ALGORITHMS:
            app.algorithm.setCurrentText(name)
            self.assertEqual(app.matrix_panel.selector.currentData(), MatrixPanel.DEFAULTS[name])
            app.prepare()
            app.move(1)
            self.assertGreater(app.step_index, 0)
            app.move(-1)
            self.assertEqual(app.step_index, 0)
            app.to_end()
            self.assertEqual(app.run.cost, -734 if name == 'Bellman-Ford' else 31)
            app.open_matrices()
            self.assertEqual(app.matrix_panel.model.rowCount(), 30)
            self.assertEqual(app.matrix_panel.model.columnCount(), 63 if name == 'Bellman-Ford' else 30)
            app.restart()
            app.only_changes.setChecked(False)
            self.assertEqual(len(app.visible_steps), len(app.run.steps))
            app.only_changes.setChecked(True)
            app.slider.setValue(2)
            self.assertEqual(app.step_index, app.visible_steps[2])
            QTest.mouseClick(app.play_button, Qt.MouseButton.LeftButton)
            self.assertTrue(app.playing)
            app.speed.setCurrentIndex(app.speed.findData(500))
            app.advance_playback(20)
            self.assertTrue(app.is_final())
            self.assertFalse(app.playing)
            self.assertFalse(app.timer.isActive())
            app.move(-1)
            self.assertEqual(app.step_index, app.visible_steps[-2])
            self.qt.processEvents()

    def test_all_matrices_and_negative_weight_export(self):
        app = self.app
        app.algorithm.setCurrentText('Bellman-Ford')
        app.to_end()
        panel = app.matrix_panel
        app.open_matrices()
        panel.selector.setCurrentIndex(panel.selector.findData('passes'))
        self.assertGreater(panel.model.rowCount(), 2)
        self.assertEqual(panel.model.rows[-1][app.graph.index(70)], -734)
        panel.selector.setCurrentIndex(panel.selector.findData('edges'))
        row = next(row for row in panel.model.rows if row[:2] == [666, 13])
        self.assertEqual(row[2], -777)
        output = Path(__file__).resolve().parents[1]/'output'
        output.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output) as directory:
            filename = Path(directory)/'aristas.csv'
            panel.write_csv(str(filename))
            with filename.open(encoding='utf-8-sig', newline='') as file:
                rows = list(csv.reader(file))
            self.assertEqual(len(rows), 64)
            self.assertIn(['e25', '666', '13', '-777'], rows)
        app.algorithm.setCurrentText('Warshall-Floyd')
        app.to_end()
        panel.selector.setCurrentIndex(panel.selector.findData('next'))
        self.assertEqual(panel.model.rows[app.graph.index(29)][app.graph.index(70)], 21)
        app.move(-1)
        self.assertIsNotNone(app.current_step().next_matrix)

    def test_layout_resize_zoom_and_endpoint_reset(self):
        app = self.app
        for layout in ['Circular', 'Automática (NetworkX)', 'Original']:
            app.layout_name.setCurrentText(layout)
            self.qt.processEvents()
            self.assertEqual(len(app.canvas.positions), 30)
        app.canvas.zoom(1.2)
        app.canvas.fit()
        app.resize(1100, 760)
        self.qt.processEvents()
        self.assertEqual(len(app.canvas.paths), 63)
        self.assertGreater(app.canvas.height(), 250)
        app.to_end()
        app.swap()
        self.assertIsNone(app.run)
        self.assertEqual((app.source.currentText(), app.target.currentText()), ('70', '29'))


if __name__ == '__main__':
    unittest.main()
