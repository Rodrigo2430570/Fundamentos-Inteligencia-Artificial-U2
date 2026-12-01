"""Ejecuta la ventana o un experimento reproducible por consola."""
import argparse
from pathlib import Path

from evolucion import Configuracion, Evolucion
from funciones import FUNCIONES


def main():
    parser = argparse.ArgumentParser(description="Proyecto 1: versiones 1.0 y 2.0, con Python y DEAP.")
    parser.add_argument("--sin-interfaz", action="store_true", help="Calcula y exporta sin abrir ventanas.")
    parser.add_argument("--version", choices=("1.0", "2.0"),
                        help="1.0: maximización; 2.0: minimización. Ambas usan bits.")
    parser.add_argument("--funcion", choices=FUNCIONES)
    parser.add_argument("--poblacion", type=int, default=100)
    parser.add_argument("--generaciones", type=int, default=100)
    parser.add_argument("--tolerancia", type=float, default=0.0001)
    parser.add_argument("--cruce", type=float, default=0.6)
    parser.add_argument("--mutacion", type=float, default=0.01)
    parser.add_argument("--elite", type=float, default=0.02)
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--salida", type=Path, help="Directorio para CSV, JSON y PNG (con --sin-interfaz).")
    args = parser.parse_args()
    if args.funcion is None:
        args.funcion = "min2" if args.version == "2.0" else "f2" if args.version == "1.0" else "f1"
    if args.version and FUNCIONES[args.funcion].version != args.version:
        parser.error("La función no corresponde a la versión elegida: 1.0 usa f1/f2; 2.0 usa min1/min2.")
    config = Configuracion(**{k: getattr(args, k) for k in Configuracion.__dataclass_fields__})
    try:
        config.validar()
    except ValueError as error:
        parser.error(str(error))
    if args.sin_interfaz:
        import matplotlib
        matplotlib.use("Agg")
        from exportar import exportar
        motor = Evolucion(config)
        motor.ejecutar()
        ruta = args.salida or Path(__file__).resolve().parent / "resultados" / f"P1_v{motor.funcion.version}_{config.funcion}"
        exportar(motor, ruta)
        final = motor.historial[-1]
        print(f"Proyecto 1 | Versión {motor.funcion.version} | {config.funcion} | {motor.funcion.sentido}")
        print(f"Mejor encontrado: x={final.historico_x:.10f}, f(x)={final.mejor_historico:.10f}")
        print(f"Generaciones: {config.generaciones} + población inicial. Semilla: {config.semilla}")
        print(f"Resultados: {ruta.resolve()}")
    else:
        from app import Aplicacion
        Aplicacion(config).mainloop()


if __name__ == "__main__":
    main()
