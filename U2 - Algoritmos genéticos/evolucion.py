"""Adaptación didáctica del algoritmo del libro a Python y DEAP.

Proyecto 1: bits, decodificación, ruleta, cruce monopunto, inversión de bits.
Versión 1.0: maximización. Versión 2.0: minimización. Ambas usan bits.
El ciclo se escribe explícitamente para guardar y visualizar cada generación.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import math
import random
from statistics import fmean, pstdev

from deap import base, creator, tools
from funciones import FUNCIONES


# Nombres propios para evitar colisiones con otros ejemplos DEAP del intérprete.
if not hasattr(creator, "LibroFitnessMax"):
    creator.create("LibroFitnessMax", base.Fitness, weights=(1.0,))
    creator.create("LibroFitnessMin", base.Fitness, weights=(-1.0,))
    creator.create("LibroIndMax", list, fitness=creator.LibroFitnessMax,
                   seleccion=creator.LibroFitnessMax)
    creator.create("LibroIndMin", list, fitness=creator.LibroFitnessMin,
                   seleccion=creator.LibroFitnessMax)


@dataclass(frozen=True)
class Configuracion:
    funcion: str = "f1"
    poblacion: int = 100
    generaciones: int = 100
    tolerancia: float = 0.0001
    cruce: float = 0.6
    mutacion: float = 0.01  # Probabilidad independiente por bit.
    elite: float = 0.02
    semilla: int = 42

    def validar(self):
        if self.funcion not in FUNCIONES:
            raise ValueError("Selecciona una función válida.")
        if type(self.poblacion) is not int or not 2 <= self.poblacion <= 2000:
            raise ValueError("La población debe ser un entero entre 2 y 2000.")
        if type(self.generaciones) is not int or not 1 <= self.generaciones <= 5000:
            raise ValueError("Las generaciones deben ser un entero entre 1 y 5000.")
        if self.poblacion * (self.generaciones + 1) > 2_000_000:
            raise ValueError("Reduce población o generaciones: máximo 2 millones de registros.")
        if not math.isfinite(self.tolerancia) or not 1e-12 <= self.tolerancia <= 1:
            raise ValueError("La tolerancia debe estar entre 1e-12 y 1.")
        for nombre in ("cruce", "mutacion", "elite"):
            valor = getattr(self, nombre)
            if not math.isfinite(valor) or not 0 <= valor <= 1:
                raise ValueError(f"{nombre}: usa una probabilidad entre 0 y 1.")
        if self.elite >= 1:
            raise ValueError("La élite debe ser menor que 1 para permitir evolución.")
        if type(self.semilla) is not int:
            raise ValueError("La semilla debe ser un entero.")


def longitud_cromosoma(inferior, superior, tolerancia):
    """Fórmula de la p. 298; al menos dos bits para el cruce monopunto."""
    return max(2, math.ceil(math.log2(1 + (superior - inferior) / tolerancia)))


def decodificar(genes, inferior, superior):
    """LSB primero: genes[0] vale 2**0, igual que bin_dec (p. 301)."""
    decimal = sum(int(bit) << i for i, bit in enumerate(genes))
    return inferior + (superior - inferior) * decimal / ((1 << len(genes)) - 1)


def pesos_ruleta(valores, maximizar):
    """Adaptación positiva, independiente de la aptitud bruta de DEAP.

    cmax + |cmax|/100 - f(x) corrige el margen negativo del C++ (p. 307).
    Para maximizar se conserva f(x) cuando es positiva. Si todos los pesos
    son cero o iguales, la selección es uniforme. Nunca se pasa una aptitud
    negativa a tools.selRoulette.
    """
    if maximizar:
        minimo = min(valores)
        pesos = [v - min(0.0, minimo) for v in valores]
    else:
        cmax = max(valores)
        margen = max(abs(cmax) * 0.01, 1e-12)
        pesos = [cmax + margen - v for v in valores]
    if sum(pesos) <= 0:
        return [1.0] * len(valores)
    return pesos


@dataclass(frozen=True)
class Generacion:
    numero: int
    posiciones: tuple[float, ...]
    aptitudes: tuple[float, ...]
    cromosomas: tuple[str, ...]
    mejor_indice: int
    mejor_x: float
    mejor: float
    media: float
    desviacion: float
    diversidad: float
    mejor_historico: float
    historico_x: float


class Evolucion:
    def __init__(self, config: Configuracion):
        config.validar()
        self.config = config
        self.funcion = FUNCIONES[config.funcion]
        self.bits = longitud_cromosoma(self.funcion.inferior, self.funcion.superior, config.tolerancia)
        self.n_elite = 0 if config.elite == 0 else max(1, int(config.poblacion * config.elite))
        self.historial = []
        self._estado_azar = random.Random(config.semilla).getstate()
        self.toolbox = base.Toolbox()
        tipo = creator.LibroIndMax if self.funcion.maximizar else creator.LibroIndMin
        self.toolbox.register("gen", random.randint, 0, 1)
        self.toolbox.register("mate", tools.cxOnePoint)
        self.toolbox.register("mutate", tools.mutFlipBit, indpb=config.mutacion)
        self.toolbox.register("individual", tools.initRepeat, tipo, self.toolbox.gen, n=self.bits)
        self.toolbox.register("population", tools.initRepeat, list, self.toolbox.individual)
        self.toolbox.register("evaluate", self.adaptacion)
        self.toolbox.register("select", tools.selRoulette, fit_attr="seleccion")
        self.salon_fama = tools.HallOfFame(1)
        self.estadisticas = tools.Statistics(lambda ind: ind.fitness.values[0])
        self.estadisticas.register("media", fmean)
        self.estadisticas.register("desviacion", pstdev)
        self.bitacora = tools.Logbook()
        with self.azar():
            self.poblacion = self.toolbox.population(n=config.poblacion)
        self.evaluar(self.poblacion)
        self.guardar_generacion()

    @contextmanager
    def azar(self):
        # Los operadores DEAP usan random global: aislamos su estado por ejecución.
        previo = random.getstate()
        random.setstate(self._estado_azar)
        try:
            yield
        finally:
            self._estado_azar = random.getstate()
            random.setstate(previo)

    def fenotipo(self, individuo):
        return decodificar(individuo, self.funcion.inferior, self.funcion.superior)

    def adaptacion(self, individuo):
        return self.funcion.evaluar(self.fenotipo(individuo)),

    def evaluar(self, poblacion):
        for individuo in poblacion:
            if not individuo.fitness.valid:
                individuo.fitness.values = self.toolbox.evaluate(individuo)

    @property
    def terminada(self):
        return len(self.historial) - 1 >= self.config.generaciones

    def paso(self):
        """Una transición completa: selección → cruce → mutación → evaluación."""
        if self.terminada:
            return self.historial[-1]
        with self.azar():
            valores = [ind.fitness.values[0] for ind in self.poblacion]
            for ind, peso in zip(self.poblacion, pesos_ruleta(valores, self.funcion.maximizar)):
                ind.seleccion.values = (peso,)
            elite = [self.toolbox.clone(ind) for ind in tools.selBest(self.poblacion, self.n_elite)]
            hijos = [self.toolbox.clone(ind) for ind in
                     self.toolbox.select(self.poblacion, self.config.poblacion - self.n_elite)]
            # Como en reproduccion del libro, la probabilidad se aplica POR INDIVIDUO.
            elegidos = [i for i in range(len(hijos)) if random.random() < self.config.cruce]
            for i, j in zip(elegidos[::2], elegidos[1::2]):
                self.toolbox.mate(hijos[i], hijos[j])
                del hijos[i].fitness.values, hijos[j].fitness.values
            for ind in hijos:
                self.toolbox.mutate(ind)
                del ind.fitness.values
            self.evaluar(hijos)
            self.poblacion = elite + hijos
        return self.guardar_generacion()

    def guardar_generacion(self):
        self.salon_fama.update(self.poblacion)
        posiciones = tuple(self.fenotipo(ind) for ind in self.poblacion)
        aptitudes = tuple(ind.fitness.values[0] for ind in self.poblacion)
        mejor = (max if self.funcion.maximizar else min)(range(len(aptitudes)), key=aptitudes.__getitem__)
        stats = self.estadisticas.compile(self.poblacion)
        campeon = self.salon_fama[0]
        cromosomas = tuple("".join(str(int(b)) for b in ind) for ind in self.poblacion)
        registro = Generacion(len(self.historial), posiciones, aptitudes, cromosomas, mejor,
                              posiciones[mejor], aptitudes[mejor], stats["media"], stats["desviacion"],
                              len(set(tuple(ind) for ind in self.poblacion)) / len(self.poblacion),
                              campeon.fitness.values[0], self.fenotipo(campeon))
        self.historial.append(registro)
        self.bitacora.record(generacion=registro.numero, mejor=registro.mejor,
                             mejor_historico=registro.mejor_historico, **stats)
        return registro

    def ejecutar(self):
        while not self.terminada:
            self.paso()
        return self.historial

    def metadatos(self):
        return {"proyecto": 1, "version": self.funcion.version,
                "configuracion": asdict(self.config), "formula": self.funcion.formula,
                "sentido": self.funcion.sentido, "paginas": self.funcion.pagina,
                "intervalo": [self.funcion.inferior, self.funcion.superior],
                "bits": self.bits,
                "resolucion": (self.funcion.superior - self.funcion.inferior) / (2**self.bits - 1),
                "elite_individuos": self.n_elite,
                "generaciones_completadas": len(self.historial) - 1}
