"""Funciones del Proyecto 1 (pp. 151 y 153), versiones 1.0 y 2.0.

Fuente: Araujo y Cervigón, Algoritmos evolutivos: un enfoque práctico (2009).
Las claves f1/f2 enumeran las dos primeras funciones de MAXIMIZACIÓN.
min1/min2 enumeran las dos primeras funciones de MINIMIZACIÓN.
"""
from dataclasses import dataclass
from typing import Callable
import math


def f1(x: float) -> float:
    # El cociente completo (x - 0.1) / 0.8 va dentro del cuadrado.
    return math.sin(5 * math.pi * x) ** 6 * math.exp(
        -2 * math.log(2) * ((x - 0.1) / 0.8) ** 2
    )


def f2(x: float) -> float:
    return 20 + math.e - 20 * math.exp(-0.2 * abs(x)) - math.exp(math.cos(2 * math.pi * x))


def min1(x: float) -> float:
    return 1 + math.cos(x) / (1 + 0.01 * x * x)


def min2(x: float) -> float:
    return -abs(x * math.sin(math.sqrt(abs(x))))


@dataclass(frozen=True)
class Funcion:
    clave: str
    nombre: str
    formula: str
    inferior: float
    superior: float
    maximizar: bool
    evaluar: Callable[[float], float]
    optimos: tuple[float, ...]
    pagina: str

    @property
    def sentido(self) -> str:
        return "Maximizar" if self.maximizar else "Minimizar"

    @property
    def version(self) -> str:
        return "1.0" if self.maximizar else "2.0"


FUNCIONES = {
    "f1": Funcion("f1", "F1 · Seno amortiguado", "sin⁶(5πx) · exp(-2 ln(2) ((x-0.1)/0.8)²)",
                  0, 1, True, f1, (0.1,), "151"),
    "f2": Funcion("f2", "F2 · Exponencial y coseno", "20 + e - 20 exp(-0.2|x|) - exp(cos(2πx))",
                  0, 32, True, f2, (31.5005,), "151, 297–304 (versión 1.0)"),
    "min1": Funcion("min1", "M1 · Coseno racional", "1 + cos(x) / (1 + 0.01x²)",
                    0, 50, False, min1, (3.08531,), "153"),
    "min2": Funcion("min2", "M2 · Seno de raíz", "-|x sin(√|x|)|",
                    -250, 250, False, min2, (-203.814, 203.814), "153, 305–312 (versión 2.0)"),
}
