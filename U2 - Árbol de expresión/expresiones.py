"""Árboles de expresión inmutables, analizador e intérprete de una variable."""

from dataclasses import dataclass, field
import math
import operator
import random
import re
from types import MappingProxyType
from typing import Callable, Literal


ALTURA_MAXIMA = 8
LONGITUD_MAXIMA = 75_000
PATRON_NUMERO = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"


class ErrorExpresion(ValueError):
    pass


def _divisor(valor):
    if valor == 0:
        raise ErrorExpresion("División o módulo entre cero.")
    return valor


@dataclass(frozen=True, slots=True)
class Operacion:
    aridad: int
    calcular: Callable[..., float]
    descripcion: str = ""
    alias: tuple[str, ...] = ()


OPERACIONES = MappingProxyType({
    "+": Operacion(2, operator.add),
    "-": Operacion(2, operator.sub),
    "*": Operacion(2, operator.mul),
    "/": Operacion(2, lambda a, b: a / _divisor(b)),
    "%": Operacion(2, lambda a, b: math.fmod(a, _divisor(b))),
    "^": Operacion(2, math.pow),
    "positivo": Operacion(1, operator.pos),
    "negativo": Operacion(1, operator.neg),
    "sin": Operacion(1, math.sin, "Seno en radianes", ("sen",)),
    "cos": Operacion(1, math.cos, "Coseno en radianes"),
    "tan": Operacion(1, math.tan, "Tangente en radianes"),
    "sqrt": Operacion(1, lambda a: math.sqrt(abs(a)), "Raíz cuadrada del valor absoluto", ("raiz", "raíz", "√")),
    "abs": Operacion(1, abs, "Valor absoluto"),
    "exp": Operacion(1, math.exp, "Exponencial de base e"),
    "ln": Operacion(1, math.log, "Logaritmo natural, argumento positivo", ("log",)),
    "log10": Operacion(1, math.log10, "Logaritmo de base 10, argumento positivo"),
    "mod": Operacion(2, lambda a, b: math.fmod(a, _divisor(b)), "Resto con el signo del dividendo"),
    "min": Operacion(2, min, "Menor de dos valores"),
    "max": Operacion(2, max, "Mayor de dos valores"),
})
CONSTANTES = MappingProxyType({"pi": math.pi, "e": math.e})
FUNCIONES = {alias: nombre for nombre, op in OPERACIONES.items() if op.descripcion for alias in (nombre, *op.alias)}
PRECEDENCIA = {"+": 1, "-": 1, "*": 2, "/": 2, "%": 2, "^": 4}
_TOKEN = re.compile(rf"\s+|{PATRON_NUMERO}|[^\W\d_][\w]*|\*\*|[+\-−*×/÷%^(),·√]")
_PREFIJO = re.compile(r"^\s*(?:[fy]\s*\(\s*x\s*\)|y)\s*=\s*", re.IGNORECASE)
_EQUIVALENCIAS = {"**": "^", "−": "-", "×": "*", "·": "*", "÷": "/", "π": "pi"}


@dataclass(frozen=True, slots=True)
class Nodo:
    tipo: Literal["operacion", "variable", "numero", "constante"]
    valor: str | float
    hijos: tuple["Nodo", ...] = ()
    altura: int = field(init=False, compare=False)
    nodos: int = field(init=False, compare=False)

    def __post_init__(self):
        object.__setattr__(self, "altura", 1 + max((nodo.altura for nodo in self.hijos), default=-1))
        object.__setattr__(self, "nodos", 1 + sum(nodo.nodos for nodo in self.hijos))


def validar_altura(altura):
    if type(altura) is not int or not 0 <= altura <= ALTURA_MAXIMA:
        raise ErrorExpresion(f"La altura máxima debe ser un entero de 0 a {ALTURA_MAXIMA}.")
    return altura


class _Analizador:
    def __init__(self, texto, altura_maxima):
        self.altura_maxima = altura_maxima
        self.tokens = []
        self.indice = 0
        cursor = 0
        while cursor < len(texto):
            coincidencia = _TOKEN.match(texto, cursor)
            if coincidencia is None:
                raise ErrorExpresion(f"Símbolo «{texto[cursor]}» en la posición {cursor + 1}.")
            token = coincidencia[0].lower()
            if not token.isspace():
                self.tokens.append((_EQUIVALENCIAS.get(token, token), cursor))
            cursor = coincidencia.end()
        self.tokens.append(("", cursor))

    @property
    def actual(self):
        return self.tokens[self.indice][0]

    def error(self, mensaje):
        raise ErrorExpresion(f"{mensaje} (posición {self.tokens[self.indice][1] + 1}).")

    def consumir(self, valor):
        if self.actual != valor:
            return False
        self.indice += 1
        return True

    def exigir(self, valor):
        if not self.consumir(valor):
            self.error(f"Se esperaba «{valor}»")

    def operacion(self, nombre, *hijos):
        nodo = Nodo("operacion", nombre, hijos)
        if nodo.altura > self.altura_maxima:
            raise ErrorExpresion(f"La expresión supera la altura máxima de {self.altura_maxima}. Aumenta el límite o simplifica la fórmula.")
        return nodo

    def primario(self, profundidad):
        token = self.actual
        if self.consumir("+"):
            return self.operacion("positivo", self.expresion(3, profundidad + 1))
        if self.consumir("-"):
            return self.operacion("negativo", self.expresion(3, profundidad + 1))
        if self.consumir("("):
            nodo = self.expresion(1, profundidad + 1)
            self.exigir(")")
            return nodo
        if token.startswith(tuple("0123456789.")):
            valor = float(token)
            if not math.isfinite(valor):
                self.error("El número está fuera del rango representable")
            self.indice += 1
            return Nodo("numero", valor)
        if self.consumir("x"):
            return Nodo("variable", "x")
        if token in CONSTANTES:
            self.indice += 1
            return Nodo("constante", token)
        if token in FUNCIONES:
            nombre = FUNCIONES[token]
            self.indice += 1
            self.exigir("(")
            argumentos = [self.expresion(1, profundidad + 1)]
            if OPERACIONES[nombre].aridad == 2:
                self.exigir(",")
                argumentos.append(self.expresion(1, profundidad + 1))
            self.exigir(")")
            return self.operacion(nombre, *argumentos)
        if token[:1].isalpha():
            self.error(f"Nombre desconocido «{token}»")
        self.error("Se esperaba un número, x, una función o un paréntesis")

    def expresion(self, minima, profundidad):
        if profundidad > 100:
            self.error("La expresión tiene demasiados niveles de anidación")
        izquierda = self.primario(profundidad)
        while True:
            token = self.actual
            implicita = token in {"(", "x"} or token in CONSTANTES or token in FUNCIONES
            nombre = "*" if implicita else token
            prioridad = PRECEDENCIA.get(nombre, 0)
            if prioridad < minima:
                return izquierda
            if not implicita:
                self.indice += 1
            derecha = self.expresion(prioridad + (nombre != "^"), profundidad + 1)
            izquierda = self.operacion(nombre, izquierda, derecha)


def analizar(texto: str, altura_maxima: int = ALTURA_MAXIMA) -> Nodo:
    validar_altura(altura_maxima)
    if len(texto) > LONGITUD_MAXIMA:
        raise ErrorExpresion(f"La expresión supera los {LONGITUD_MAXIMA} caracteres.")
    analizador = _Analizador(_PREFIJO.sub("", texto), altura_maxima)
    if not analizador.actual:
        raise ErrorExpresion("Escribe una expresión, por ejemplo sin(x) + x^2.")
    arbol = analizador.expresion(1, 0)
    if analizador.actual:
        analizador.error(f"Elemento inesperado «{analizador.actual}»")
    return arbol


def compilar(arbol: Nodo) -> Callable[[float], float]:
    """Prepara las operaciones del árbol para evaluar muchos valores de x."""
    def preparar(nodo):
        if nodo.tipo == "variable":
            return lambda x: x
        if nodo.tipo != "operacion":
            valor = CONSTANTES[nodo.valor] if nodo.tipo == "constante" else nodo.valor
            return lambda x: valor
        nombre = nodo.valor
        operacion = OPERACIONES[nombre]
        izquierda = preparar(nodo.hijos[0])
        if operacion.aridad == 1:
            calcular = lambda x: operacion.calcular(izquierda(x))
        else:
            derecha = preparar(nodo.hijos[1])
            calcular = lambda x: operacion.calcular(izquierda(x), derecha(x))

        def ejecutar(x):
            try:
                valor = calcular(x)
            except ErrorExpresion:
                raise
            except (ValueError, OverflowError):
                valor = math.nan
            if not math.isfinite(valor):
                raise ErrorExpresion(f"«{nombre}» salió de su dominio real o del rango numérico.")
            return valor

        return ejecutar

    ejecutar = preparar(arbol)

    def funcion(x):
        if not math.isfinite(x):
            raise ErrorExpresion("x debe ser un número finito.")
        return ejecutar(x)

    return funcion


def evaluar(arbol: Nodo, x: float) -> float:
    return compilar(arbol)(x)


def a_texto(nodo: Nodo) -> str:
    if nodo.tipo == "numero":
        return repr(nodo.valor).removesuffix(".0")
    if nodo.tipo != "operacion":
        return str(nodo.valor)
    argumentos = tuple(a_texto(hijo) for hijo in nodo.hijos)
    if nodo.valor in ("positivo", "negativo"):
        signo = "+" if nodo.valor == "positivo" else "-"
        return f"{signo}({argumentos[0]})"
    if nodo.valor in PRECEDENCIA:
        return f"({argumentos[0]} {nodo.valor} {argumentos[1]})"
    return f"{nodo.valor}({', '.join(argumentos)})"


def generar(altura_maxima: int, azar: random.Random | None = None, *, exigir_x: bool = True) -> Nodo:
    validar_altura(altura_maxima)
    azar = azar if azar is not None else random.Random()
    operaciones = ("+", "-", "*", "/", "%", "^", "sin", "cos", "tan", "sqrt", "abs")
    constantes = (0.0, 0.1, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)

    def crear(restante, variable, permitir_terminal):
        if restante == 0 or (permitir_terminal and azar.random() < 0.40):
            return Nodo("variable", "x") if variable or azar.random() < 0.55 else Nodo("numero", azar.choice(constantes))
        nombre = azar.choice(operaciones)
        if OPERACIONES[nombre].aridad == 1:
            return Nodo("operacion", nombre, (crear(restante - 1, variable, True),))
        if nombre == "^":
            return Nodo("operacion", nombre, (crear(restante - 1, variable, True), Nodo("numero", azar.choice((2.0, 3.0)))))
        variable_izquierda = variable and (nombre in ("/", "%") or azar.random() < 0.5)
        hijos = (crear(restante - 1, variable_izquierda, True), crear(restante - 1, variable and not variable_izquierda, True))
        return Nodo("operacion", nombre, hijos)

    return crear(altura_maxima, exigir_x, False)
