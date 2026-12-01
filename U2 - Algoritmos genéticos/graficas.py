"""Gráficas reutilizadas por la ventana y la exportación sin interfaz."""
import numpy as np
from matplotlib.figure import Figure


class Graficas:
    def __init__(self, motor):
        self.motor = motor
        self.figura = Figure(figsize=(10, 6.5), dpi=100, facecolor="#f5f7fb", layout="constrained")
        rejilla = self.figura.add_gridspec(2, 2, height_ratios=[1.5, 1])
        self.curva = self.figura.add_subplot(rejilla[0, :])
        self.distribucion = self.figura.add_subplot(rejilla[1, 0])
        self.convergencia = self.figura.add_subplot(rejilla[1, 1])
        f = motor.funcion
        self.x = np.linspace(f.inferior, f.superior, 4000)
        self.y = [f.evaluar(float(x)) for x in self.x]
        self.actualizar(0)

    def actualizar(self, indice):
        motor, f = self.motor, self.motor.funcion
        registro = motor.historial[indice]
        for ax in (self.curva, self.distribucion, self.convergencia):
            ax.clear()
            ax.set_facecolor("white")
            ax.grid(alpha=0.15)
            ax.tick_params(labelsize=8, colors="#46536b")
            for spine in ax.spines.values():
                spine.set_color("#dce2eb")
        self.curva.plot(self.x, self.y, color="#253858", lw=1.5, label="Función")
        unicos, cuentas = np.unique(registro.posiciones, return_counts=True)
        self.curva.scatter(unicos, [f.evaluar(float(x)) for x in unicos],
                           s=24 + 16 * np.log2(cuentas), c="#168b9c", alpha=0.72,
                           edgecolors="white", linewidths=0.4, label="Población (tamaño = repetición)", zorder=3)
        self.curva.scatter([registro.mejor_x], [registro.mejor], s=150, marker="*",
                           c="#e58b22", edgecolors="#855311", linewidths=0.5,
                           label="Mejor de esta generación", zorder=4)
        for i, x in enumerate(f.optimos):
            self.curva.axvline(x, color="#8b72bd", ls="--", lw=1,
                              label="Óptimo de referencia" if i == 0 else None)
        self.curva.set_xlim(f.inferior, f.superior)
        self.curva.set_xlabel("Posición x en el espacio de búsqueda", fontsize=9)
        self.curva.set_ylabel("f(x)", fontsize=9)
        self.curva.set_title(f"{f.nombre}  |  {f.sentido}  |  Generación {registro.numero}",
                             loc="left", fontsize=12, fontweight="bold", color="#253858")
        self.curva.legend(fontsize=7, loc="lower right" if f.maximizar else "upper right")
        self.distribucion.hist(registro.posiciones, bins=32, range=(f.inferior, f.superior),
                               color="#168b9c", alpha=0.85, edgecolor="white", linewidth=0.5)
        self.distribucion.set_xlim(f.inferior, f.superior)
        self.distribucion.set_ylim(0, motor.config.poblacion)
        self.distribucion.set_title("Dónde se concentra la población", loc="left", fontsize=10)
        self.distribucion.set_xlabel("x", fontsize=9)
        self.distribucion.set_ylabel("Individuos", fontsize=9)
        registros = motor.historial[:indice + 1]
        generacion = [g.numero for g in registros]
        self.convergencia.plot(generacion, [g.mejor_historico for g in registros],
                               color="#e58b22", lw=2, label="Mejor histórico")
        self.convergencia.plot(generacion, [g.media for g in registros],
                               color="#168b9c", lw=1.4, label="Media de población")
        self.convergencia.set_xlim(0, max(1, motor.config.generaciones))
        self.convergencia.set_title("Evolución de la aptitud", loc="left", fontsize=10)
        self.convergencia.set_xlabel("Generación", fontsize=9)
        self.convergencia.set_ylabel("f(x) original", fontsize=9)
        self.convergencia.legend(fontsize=7)

    def guardar(self, ruta):
        self.figura.savefig(ruta, dpi=160, facecolor=self.figura.get_facecolor())
