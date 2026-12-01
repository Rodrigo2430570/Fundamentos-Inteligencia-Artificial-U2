"""Comprobación real de Tkinter. Ejecutar desde la carpeta del proyecto.

python tests/comprobar_interfaz.py
Abre temporalmente una ventana propia, comprueba los controles y la cierra.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import Aplicacion
from evolucion import Configuracion


app = Aplicacion(Configuracion(generaciones=4, poblacion=20))
try:
    app.update()
    assert len(app.tabla.get_children()) == 20
    assert app.boton_play.winfo_ismapped()
    assert (app.boton_play.winfo_rooty() + app.boton_play.winfo_height()
            <= app.winfo_rooty() + app.winfo_height())
    app.siguiente_manual()
    app.update()
    assert app.indice == 1
    app.ir(0)
    app.update()
    assert app.indice == 0 and len(app.motor.historial) == 2
    app.siguiente_manual()
    assert len(app.motor.historial) == 2  # Reutiliza el historial, no recalcula.
    app.velocidad.set("1000")
    app.alternar()
    assert app.en_marcha
    app.pausar()
    assert not app.en_marcha and app.temporizador is None
    app.cargar_campos(Configuracion(funcion="min2", generaciones=4, poblacion=20))
    assert app.version.get().startswith("2.0")
    assert len(app.selector_funcion["values"]) == 2
    app.nueva()
    assert app.motor.funcion.version == "2.0"
    assert all(set(ind) <= {0, 1} for ind in app.motor.poblacion)
    for _ in range(4):
        app.siguiente_manual()
        app.update()
    assert app.motor.terminada and app.indice == 4
    app.deslizar("1")
    app.update()
    assert app.indice == 1
    app.version.set("1.0 · Maximización")
    app.cambiar_version()
    app.nueva()
    assert app.motor.funcion.version == "1.0"
    print("OK: inicio, avance, historial, reproducción, pausa, cambio de versión y fin.")
finally:
    app.cerrar()
