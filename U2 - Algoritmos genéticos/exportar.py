"""Exportación legible de una ejecución, completa o parcial."""
import csv
import json
from pathlib import Path
from importlib.metadata import version

from graficas import Graficas


def exportar(motor, directorio, indice=None):
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    if indice is None:
        indice = len(motor.historial) - 1
    with (directorio / "generaciones.csv").open("w", newline="", encoding="utf-8-sig") as archivo:
        salida = csv.writer(archivo)
        salida.writerow(["generacion", "mejor_x", "mejor_f", "media_f", "desviacion_f",
                         "diversidad", "mejor_historico", "historico_x"])
        for g in motor.historial:
            salida.writerow([g.numero, g.mejor_x, g.mejor, g.media, g.desviacion,
                             g.diversidad, g.mejor_historico, g.historico_x])
    with (directorio / "individuos.csv").open("w", newline="", encoding="utf-8-sig") as archivo:
        salida = csv.writer(archivo)
        salida.writerow(["generacion", "indice_en_generacion", "cromosoma_LSB_primero", "x", "f_x"])
        for g in motor.historial:
            for i, (genes, x, aptitud) in enumerate(zip(g.cromosomas, g.posiciones, g.aptitudes)):
                salida.writerow([g.numero, i, genes, x, aptitud])
    info = motor.metadatos()
    info.update({"deap": version("deap"), "generacion_grafica": indice,
                 "mejor_x": motor.historial[-1].historico_x,
                 "mejor_f": motor.historial[-1].mejor_historico,
                 "fuente": "Araujo y Cervigón (2009), Algoritmos evolutivos: un enfoque práctico"})
    (directorio / "resumen.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    grafica = Graficas(motor)
    grafica.actualizar(indice)
    grafica.guardar(directorio / "grafica.png")
    return directorio
