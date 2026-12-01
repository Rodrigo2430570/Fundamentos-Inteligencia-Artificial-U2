"""Muestreo, datos de referencia y métricas para regresión simbólica."""

import csv
from dataclasses import dataclass, field
from fractions import Fraction
import math
import re
import sys
from typing import Iterable, Sequence

from expresiones import ErrorExpresion, Nodo, PATRON_NUMERO, compilar


LIMITE_MUESTRAS = 10_001
_NUMERO = re.compile(rf"[+-]?{PATRON_NUMERO}\Z")


@dataclass(frozen=True, slots=True)
class Muestra:
    x: float
    real: float | None
    peso: float = 1.0
    error: str = ""


@dataclass(frozen=True, slots=True)
class Fila:
    muestra: Muestra
    prediccion: float | None
    error: str = ""

    @property
    def residuo(self):
        if self.prediccion is None or self.muestra.real is None:
            return None
        return self.muestra.real - self.prediccion


@dataclass(frozen=True, slots=True)
class Metricas:
    cantidad: int
    mse: float | None = None
    wmse: float | None = None
    rmse: float | None = None
    r2: float | None = None
    razones: dict[str, str] = field(default_factory=dict)


def leer_numero(texto: str, *, coma_decimal: bool = False) -> float:
    limpio = texto.strip()
    if coma_decimal:
        limpio = limpio.replace(",", ".")
    if _NUMERO.fullmatch(limpio):
        valor = float(limpio)
        if math.isfinite(valor):
            return valor
    raise ValueError("Escribe un número finito.")


def muestrear(inicio: float, fin: float, paso: float) -> tuple[float, ...]:
    if not all(math.isfinite(valor) for valor in (inicio, fin, paso)):
        raise ValueError("Usa números finitos en el intervalo y el paso.")
    if inicio > fin:
        raise ValueError("El inicio del intervalo debe ser menor o igual al final.")
    if paso <= 0:
        raise ValueError("El tamaño del paso debe ser mayor que cero.")
    desde, hasta, incremento = (Fraction(str(valor)) for valor in (inicio, fin, paso))
    ultimo = (hasta - desde) // incremento
    if ultimo >= LIMITE_MUESTRAS:
        raise ValueError(f"El intervalo supera las {LIMITE_MUESTRAS} muestras. Aumenta el paso.")
    valores = [inicio]
    for indice in range(1, ultimo + 1):
        x = float(desde + indice * incremento)
        if x <= valores[-1]:
            raise ValueError("El paso es demasiado pequeño para distinguir valores de x en este intervalo.")
        valores.append(x)
    return tuple(valores)


def leer_observaciones(texto: str) -> tuple[Muestra, ...]:
    lineas = [(indice, linea) for indice, linea in enumerate(texto.lstrip("\ufeff").splitlines(), 1) if linea.strip()]
    if not lineas:
        raise ValueError("Agrega al menos una observación con x e y.")
    primera = lineas[0][1]
    separador = "\t" if "\t" in primera else ";" if ";" in primera else ","
    datos = []
    for posicion, (linea, texto_fila) in enumerate(lineas):
        try:
            campos = [campo.strip() for campo in next(csv.reader([texto_fila], delimiter=separador, skipinitialspace=True, strict=True))]
        except csv.Error as error:
            raise ValueError(f"Línea {linea}. Formato de columnas inválido.") from error
        if posicion == 0 and [campo.lower() for campo in campos[:2]] == ["x", "y"]:
            if len(campos) > 3 or (len(campos) == 3 and campos[2].lower() not in ("peso", "w", "weight")):
                raise ValueError(f"Línea {linea}. El encabezado debe incluir x, y y un peso opcional.")
            continue
        if not 2 <= len(campos) <= 3:
            raise ValueError(f"Línea {linea}. Usa dos o tres columnas, con x, y y peso opcional.")
        try:
            x, y = (leer_numero(campo, coma_decimal=separador != ",") for campo in campos[:2])
        except ValueError as error:
            raise ValueError(f"Línea {linea}. x e y deben ser números finitos.") from error
        try:
            peso = leer_numero(campos[2], coma_decimal=separador != ",") if len(campos) == 3 and campos[2] else 1.0
            if peso < 0:
                raise ValueError
        except ValueError as error:
            raise ValueError(f"Línea {linea}. El peso debe ser un número finito mayor o igual a cero.") from error
        datos.append(Muestra(x, y, peso))
        if len(datos) > LIMITE_MUESTRAS:
            raise ValueError(f"Usa hasta {LIMITE_MUESTRAS} observaciones.")
    if not datos:
        raise ValueError("Agrega observaciones debajo del encabezado.")
    return tuple(datos)


def referencia_en(arbol: Nodo, valores: Iterable[float]) -> tuple[Muestra, ...]:
    funcion = compilar(arbol)
    muestras = []
    for x in valores:
        try:
            muestras.append(Muestra(x, funcion(x)))
        except ErrorExpresion as error:
            muestras.append(Muestra(x, None, error=str(error)))
    return tuple(muestras)


def comparar(arbol: Nodo, muestras: Iterable[Muestra]) -> list[Fila]:
    funcion = compilar(arbol)
    filas = []
    for muestra in muestras:
        try:
            filas.append(Fila(muestra, funcion(muestra.x)))
        except ErrorExpresion as error:
            filas.append(Fila(muestra, None, str(error)))
    return filas


def _diferencia_escalada(a, b, factor):
    diferencia = a - b
    return diferencia * factor if math.isfinite(diferencia) else a * factor - b * factor


def _diferencia_relativa(a, b, escala):
    diferencia = a - b
    return diferencia / escala if math.isfinite(diferencia) else a / escala - b / escala


def calcular_metricas(filas: Sequence[Fila]) -> Metricas:
    pares = [(fila.muestra.real, fila.prediccion, fila.muestra.peso) for fila in filas
             if fila.muestra.real is not None and fila.prediccion is not None]
    cantidad = len(pares)
    if not cantidad:
        return Metricas(0, razones=dict.fromkeys(("mse", "wmse", "rmse", "r2"), "Se necesita al menos un par válido."))

    razones = {}
    divisor = 1 / math.sqrt(cantidad)
    rmse = math.hypot(*(_diferencia_escalada(pred, real, divisor) for real, pred, _ in pares))
    mse = rmse * rmse

    wmse = None
    peso_maximo = max(peso for _, _, peso in pares)
    if peso_maximo:
        suma_pesos = math.fsum(peso / peso_maximo for _, _, peso in pares)
        divisor_pesos = math.sqrt(peso_maximo) * math.sqrt(suma_pesos)
        raiz_ponderada = math.hypot(*(_diferencia_escalada(pred, real, math.sqrt(peso) / divisor_pesos)
                                      for real, pred, peso in pares if peso > 0))
        wmse = raiz_ponderada * raiz_ponderada
    else:
        razones["wmse"] = "Los pares válidos requieren al menos un peso positivo."

    r2 = None
    origen = pares[0][0]
    escala = min(sys.float_info.max, max(abs(real - origen) for real, _, _ in pares))
    if cantidad < 2:
        razones["r2"] = "Se necesitan al menos dos pares válidos."
    elif escala == 0:
        razones["r2"] = "La referencia tiene varianza cero."
    else:
        centrados = [_diferencia_relativa(real, origen, escala) for real, _, _ in pares]
        media = math.fsum(centrados) / cantidad
        desviacion_escalada = math.hypot(*(valor - media for valor in centrados)) * divisor
        desviacion = desviacion_escalada * escala
        if math.isfinite(rmse) and 0 < desviacion < math.inf:
            proporcion = rmse / desviacion
        else:
            rmse_escalado = math.hypot(*(_diferencia_relativa(pred, real, escala) * divisor for real, pred, _ in pares))
            proporcion = rmse_escalado / desviacion_escalada
        r2 = 1 - proporcion * proporcion

    valores = {"mse": mse, "wmse": wmse, "rmse": rmse, "r2": r2}
    for clave, valor in valores.items():
        if valor is not None and not math.isfinite(valor):
            valores[clave] = None
            razones[clave] = "El resultado supera el rango numérico."
    return Metricas(cantidad, **valores, razones=razones)
