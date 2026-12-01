"""Programación genética sobre árboles, con selección, cruce, mutación y élite."""

from dataclasses import dataclass
from functools import lru_cache
import math
import random
from typing import Callable, Sequence

from expresiones import Nodo, generar, validar_altura
from regresion import Metricas, Muestra, calcular_metricas, comparar


LIMITE_EVALUACIONES = 5_000_000


class EvolucionCancelada(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Configuracion:
    altura: int = 6
    poblacion: int = 60
    generaciones: int = 40
    torneo: int = 4
    elite: int = 2
    cruce: float = 0.85
    mutacion: float = 0.35
    semilla: int = 42
    objetivo: str = "mse"

    def validar(self, cantidad):
        validar_altura(self.altura)
        if type(self.poblacion) is not int or not 2 <= self.poblacion <= 300:
            raise ValueError("La población debe ser un entero de 2 a 300.")
        if type(self.generaciones) is not int or not 1 <= self.generaciones <= 300:
            raise ValueError("Las generaciones deben ser un entero de 1 a 300.")
        if type(self.torneo) is not int or not 2 <= self.torneo <= self.poblacion:
            raise ValueError("El tamaño del torneo debe estar entre 2 y el tamaño de la población.")
        if type(self.elite) is not int or not 0 <= self.elite < self.poblacion:
            raise ValueError("La élite debe estar entre 0 y el tamaño de la población menos 1.")
        if not 0 <= self.cruce <= 1 or not 0 <= self.mutacion <= 1:
            raise ValueError("Las probabilidades de cruce y mutación deben estar entre 0 y 1.")
        if type(self.semilla) is not int:
            raise ValueError("La semilla debe ser un número entero.")
        if self.objetivo not in ("mse", "wmse"):
            raise ValueError("El objetivo evolutivo debe ser MSE o WMSE.")
        if self.poblacion * (self.generaciones + 1) * cantidad > LIMITE_EVALUACIONES:
            raise ValueError("La configuración supera 5 millones de evaluaciones de puntos. Reduce las muestras, la población o las generaciones.")


@dataclass(frozen=True, slots=True)
class Individuo:
    arbol: Nodo
    metricas: Metricas
    error_objetivo: float | None
    faltantes: int

    @property
    def orden(self):
        error = self.error_objetivo if self.error_objetivo is not None else math.inf
        return self.faltantes, error, self.arbol.nodos


@dataclass(frozen=True, slots=True)
class Generacion:
    numero: int
    mejor: Individuo
    expresiones_distintas: int


@dataclass(frozen=True, slots=True)
class Resultado:
    mejor: Individuo
    historial: tuple[Generacion, ...]
    total_muestras: int
    cancelado: bool


def _partes(arbol, ruta=()):
    yield ruta, arbol
    for indice, hijo in enumerate(arbol.hijos):
        yield from _partes(hijo, (*ruta, indice))


def _sustituir(arbol, ruta, reemplazo):
    if not ruta:
        return reemplazo
    indice, *resto = ruta
    hijos = list(arbol.hijos)
    hijos[indice] = _sustituir(hijos[indice], resto, reemplazo)
    return Nodo(arbol.tipo, arbol.valor, tuple(hijos))


def cruzar(padre: Nodo, donante: Nodo, altura: int, azar: random.Random) -> Nodo:
    """Produce un hijo con un subárbol compatible del segundo padre."""
    ruta, _ = azar.choice(list(_partes(padre)))
    compatibles = [rama for _, rama in _partes(donante) if len(ruta) + rama.altura <= altura]
    return _sustituir(padre, ruta, azar.choice(compatibles))


def mutar(arbol: Nodo, altura: int, azar: random.Random) -> Nodo:
    """Reemplaza un subárbol por uno nuevo que cabe en la profundidad disponible."""
    ruta, _ = azar.choice(list(_partes(arbol)))
    disponible = min(3, altura - len(ruta))
    rama = generar(azar.randint(0, disponible), azar, exigir_x=False)
    return _sustituir(arbol, ruta, rama)


def evolucionar(
    muestras: Sequence[Muestra],
    config: Configuracion,
    inicial: Nodo | None = None,
    *,
    informar: Callable[[Generacion], None] | None = None,
    cancelar: Callable[[], bool] | None = None,
) -> Resultado:
    """Busca un modelo de regresión mediante programación genética reproducible."""
    validas = tuple(muestra for muestra in muestras if muestra.real is not None)
    if not validas:
        raise ValueError("La evolución requiere al menos un valor de referencia válido.")
    config.validar(len(validas))
    if config.objetivo == "wmse" and not any(muestra.peso > 0 for muestra in validas):
        raise ValueError("Para minimizar WMSE necesitas al menos una referencia con peso positivo.")
    if inicial is not None and inicial.altura > config.altura:
        raise ValueError("La expresión inicial supera la altura máxima del modelo.")

    azar = random.Random(config.semilla)

    @lru_cache(maxsize=1024)
    def calificar(arbol):
        met = calcular_metricas(comparar(arbol, validas))
        return Individuo(arbol, met, getattr(met, config.objetivo), len(validas) - met.cantidad)

    def seleccionar(individuos):
        candidatos = azar.sample(individuos, config.torneo)
        return min(candidatos, key=lambda individuo: individuo.orden).arbol

    def calificar_poblacion(poblacion):
        individuos = []
        for arbol in poblacion:
            if cancelar is not None and cancelar():
                raise EvolucionCancelada
            individuos.append(calificar(arbol))
        return sorted(individuos, key=lambda individuo: individuo.orden)

    poblacion = [inicial] if inicial is not None else []
    poblacion.extend(generar(azar.randint(0, config.altura), azar, exigir_x=False)
                     for _ in range(config.poblacion - len(poblacion)))
    historial = []
    mejor_global = None
    interrumpido = False
    try:
        for numero in range(config.generaciones + 1):
            individuos = calificar_poblacion(poblacion)
            mejor = individuos[0]
            if mejor_global is None or mejor.orden < mejor_global.orden:
                mejor_global = mejor
            avance = Generacion(numero, mejor, len(set(poblacion)))
            historial.append(avance)
            if informar is not None:
                informar(avance)
            if numero == config.generaciones:
                break
            poblacion = [individuo.arbol for individuo in individuos[:config.elite]]
            while len(poblacion) < config.poblacion:
                hijo = seleccionar(individuos)
                if azar.random() < config.cruce:
                    hijo = cruzar(hijo, seleccionar(individuos), config.altura, azar)
                if azar.random() < config.mutacion:
                    hijo = mutar(hijo, config.altura, azar)
                poblacion.append(hijo)
    except EvolucionCancelada:
        if mejor_global is None:
            raise
        interrumpido = True
    return Resultado(mejor_global, tuple(historial), len(validas), interrumpido)
