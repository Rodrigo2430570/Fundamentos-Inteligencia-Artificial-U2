"""Renderiza nuestros propios widgets sin abrir ni capturar el escritorio."""
import os
import sys
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication
from app import GraphApp


def register_test_fonts():
    # El plugin offscreen de Qt no enumera las fuentes del sistema en Windows.
    for filename in ('segoeui.ttf', 'seguisb.ttf', 'segoeuib.ttf'):
        path = Path('C:/Windows/Fonts') / filename
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))


if __name__ == '__main__':
    qapp = QApplication([])
    qapp.setStyle('Fusion')
    register_test_fonts()
    app = GraphApp()
    app.resize(1480, 960)
    app.show()
    qapp.processEvents()
    output = Path('output/previews')
    output.mkdir(parents=True, exist_ok=True)
    app.grab().save(str(output / 'dijkstra.png'))
    app.algorithm.setCurrentText('Bellman-Ford')
    qapp.processEvents()
    app.grab().save(str(output / 'bellman_ford.png'))
    app.to_end()
    qapp.processEvents()
    app.grab().save(str(output / 'resultado_bellman.png'))
    app.algorithm.setCurrentText('Warshall-Floyd')
    app.prepare()
    app.step_index = next(i for i, s in enumerate(app.run.steps) if s.cells)
    app.render_step()
    app.open_matrices()
    qapp.processEvents()
    app.grab().save(str(output / 'matriz_floyd.png'))
    app.resize(1100, 760)
    app.set_page(0)
    qapp.processEvents()
    app.grab().save(str(output / 'compacta.png'))
    app.close()
    print('Previsualizaciones guardadas en', output.resolve())
