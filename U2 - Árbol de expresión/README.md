# Algoritmos evolutivos en Python

El laboratorio construye árboles de expresión, mide el ajuste de una función y usa esos mismos árboles como individuos de un algoritmo de programación genética para regresión simbólica. Usa Python 3.10 o superior y Tkinter. La interfaz y el algoritmo usan únicamente la biblioteca estándar de Python.

## Abrir en Windows

Haz doble clic en `ejecutar.bat`. También puedes abrir una terminal en la carpeta del proyecto y ejecutar:

```powershell
python main.py
```

## Construcción por etapas

1. **Interpretar y dibujar.** Escribe una expresión con una variable `x`. El analizador la transforma en un árbol de operadores y terminales, y respeta el límite de altura. La raíz está en el nivel 0. Consulta **Biblioteca de operaciones** para ver la sintaxis.
2. **Muestrear y evaluar.** Introduce una fórmula de referencia y configura **Desde**, **Hasta** y **Paso**. El extremo final se incluye si el paso llega a él. También puedes elegir **Observaciones (CSV o TSV)** y pegar tus valores de `x` e `y` con peso opcional. Pulsa **Evaluar función** para ver el árbol, la gráfica y los residuos.
3. **Medir el ajuste.** Las cuatro métricas usan los pares de referencia y predicción válidos. La pestaña **Valores** indica por qué se excluyó un punto. En las observaciones, el peso omitido vale 1. Se pueden separar las columnas con comas, tabuladores o punto y coma. Los dos últimos permiten usar coma decimal.
4. **Generar candidatos.** **Generar función aleatoria** crea otro árbol que cabe en la altura indicada. Este generador también crea la población inicial y los subárboles usados en las mutaciones.
5. **Evolucionar.** En **Evolución genética**, ajusta la población, generaciones, tamaño del torneo, élite, probabilidades, semilla y error objetivo. Pulsa **Iniciar evolución**. El programa toma la altura y los datos vigentes de **Expresiones** al inicio. Puedes incluir la fórmula del editor en la población inicial o empezar con toda la población aleatoria. La mejor expresión se puede llevar al editor con **Evaluar la mejor función**.

### Cómo evoluciona la población

- **Generación 0.** Se generan árboles de diferentes alturas y se evalúan en los puntos de referencia. La aptitud prioriza los candidatos que predicen más puntos, luego compara MSE o WMSE y, en caso de empate, favorece el árbol con menos nodos.
- **Selección por torneo.** Se eligen participantes al azar y se usa como padre el mejor de ese grupo.
- **Cruce y mutación.** El cruce sustituye una rama del padre por una del donante. La mutación sustituye una rama por un subárbol aleatorio. Ambos pueden actuar sobre el mismo descendiente con sus probabilidades respectivas y respetan la altura máxima.
- **Élite y registro.** Una cantidad configurable de los mejores individuos pasa directamente a la generación siguiente. Se registra el mejor candidato de cada generación y se conserva el mejor de toda la búsqueda. La semilla permite reproducir una ejecución con los mismos datos y parámetros. Una búsqueda detenida conserva las generaciones ya completadas.

Con el ejemplo inicial, la semilla `42`, una población de `60` y `40` generaciones, la búsqueda baja el MSE de `0.125` en la generación 0 a `0` y obtiene `sin(x) + 0.4*x` en los puntos del intervalo. Es un ejemplo reproducible de ajuste en esos puntos. La curva de convergencia muestra generaciones cuyo mejor candidato cubre todos los puntos válidos de referencia y tiene error finito.

## Operaciones y métricas

- Se admiten `+`, `-`, `*`, `/`, `%`, `^` o `**`, las funciones `sin`, `cos`, `tan`, `sqrt`, `abs`, `exp`, `ln`, `log10`, `mod`, `min` y `max`, y las constantes `pi` y `e`. También se acepta multiplicación implícita como `2x` y `2(x + 1)`. La trigonometría usa radianes.
- `/` y `%` solo señalan división entre cero cuando el denominador calculado vale exactamente cero. `1/1e-20` es válido. `sqrt(-9)` devuelve `3` porque la raíz se aplica al valor absoluto. Las operaciones emplean números `float` de Python. Un resultado fuera del dominio real o del rango numérico tiene un diagnóstico por punto.
- Se admiten alturas de 0 a 8 y hasta 10 001 muestras. En ambas fuentes, los errores ignoran los puntos sin un par válido. En la búsqueda, los candidatos que omiten puntos válidos de la referencia quedan por debajo de los que cubren más puntos.

| Métrica | Cálculo |
| --- | --- |
| MSE | `Σ(residuo²) / n` |
| WMSE | `Σ(peso × residuo²) / Σ(peso)` |
| RMSE | `sqrt(MSE)` |
| R² | `1 − Σ(residuo²) / Σ((y − media(y))²)` |

El residuo es `y observado − y predicho`. Un error menor indica un mejor ajuste sobre esos puntos. R² vale 1 para un ajuste perfecto con referencia variable y puede ser negativo. R² queda sin valor con referencia constante o menos de dos pares. WMSE queda sin valor cuando todos los pesos válidos son cero. El muestreo por intervalo asigna peso 1 a cada punto.

Para el modelo `x`, el siguiente ejemplo da MSE `2.5`, WMSE `3.25`, RMSE `1.581139` y R² `−1.5`.

```csv
x,y,peso
0,1,1
1,3,3
```

## Archivos

| Archivo | Responsabilidad |
| --- | --- |
| `main.py` | Inicia la aplicación. |
| `expresiones.py` | Catálogo, analizador, árbol inmutable, intérprete y generador. |
| `regresion.py` | Muestreo, observaciones, comparación y métricas. |
| `evolucion.py` | Aptitud, torneo, cruce, mutación, élite y ciclo generacional. |
| `app.py` | Controles, evaluación interactiva y ejecución de la búsqueda en segundo plano. |
| `graficas.py` | Árbol, gráfica de regresión y convergencia. |
