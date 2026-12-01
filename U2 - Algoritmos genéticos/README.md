# Proyecto 1: versiones 1.0 y 2.0 con Python y DEAP

Adaptación didáctica de *Algoritmos evolutivos: un enfoque práctico*, de Lourdes Araujo y Carlos Cervigón, edición Alfaomega, 2009. El PDF original está un nivel arriba de esta carpeta.

## Alcance de la entrega activa

Solo se incluye el **Proyecto 1**, con cromosomas binarios y sus dos versiones:

- **1.0: maximización**, con F1 y F2. F2 es el ejemplo C++ de las páginas 297–304.
- **2.0: minimización**, con M1 y M2. M2 es el ejemplo C++ de las páginas 305–312.

Se mantienen las dos primeras funciones de cada apartado del Proyecto 1 (páginas 151 y 153). Las funciones multivariables y las demás funciones del catálogo no forman parte de esta entrega. La visualización por generación, las gráficas, los parámetros y la exportación están disponibles en ambas versiones.

El Proyecto 2 fue retirado del programa activo. Su implementación completa anterior se conserva en `respaldo_proyecto_2/implementacion_completa_original.zip`, con código, pruebas, documentación y ejemplos. Para recuperarla sin rehacerla, consulta `respaldo_proyecto_2/RECUPERAR.md`. Esa carpeta de respaldo no forma parte de la entrega del Proyecto 1. Se conserva el nombre de la carpeta principal para no cambiar su ubicación.

| Opción | Función | Intervalo | Objetivo | Referencia aproximada |
|---|---|---|---|---|
| F1 | `sin(5*pi*x)**6 * exp(-2*ln(2)*((x-0.1)/0.8)**2)` | [0, 1] | Máximo | x = 0.1, f = 1 |
| F2 | `20 + e - 20*exp(-0.2*abs(x)) - exp(cos(2*pi*x))` | [0, 32] | Máximo | x ≈ 31.5005, f ≈ 22.313678 |
| M1 (`min1`) | `1 + cos(x)/(1+0.01*x*x)` | [0, 50] | Mínimo | x ≈ 3.08531, f ≈ 0.0883634 |
| M2 (`min2`) | `-abs(x*sin(sqrt(abs(x))))` | [-250, 250] | Mínimo | x ≈ ±203.814, f ≈ -201.843218 |

**F2 es la versión 1.0 del apéndice; M2 es la versión 2.0.** La numeración F1/F2 de esta aplicación corresponde al orden de las funciones de maximización en la página 151. M2 tiene dos mínimos simétricos; el texto del libro menciona el positivo, pero la fórmula da también el negativo.

## Iniciar

Requiere Python 3.10 o posterior con Tkinter. Se comprobó con Python 3.14 en Windows y DEAP 1.4.4.

Abre una terminal **en esta carpeta** y ejecuta:

```powershell
python -m pip install -r requirements.txt
python main.py
```

También puedes hacer doble clic en `ejecutar.bat` después de instalar las dependencias. No se necesita servidor, navegador ni conexión a Internet durante la ejecución.

## Usar la visualización

1. Elige la versión (1.0 o 2.0) y una de sus funciones. Ajusta población, generaciones, cruce, mutación, élite y semilla.
2. Pulsa **Aplicar / nueva ejecución**. Se genera y muestra la población inicial, **generación 0**.
3. Pulsa **Siguiente** para calcular una generación o **Reproducir** para avanzar automáticamente. **Pausar** detiene la reproducción.
4. Usa **Anterior**, **Inicio** o el deslizador para revisar generaciones ya calculadas. Volver a avanzar reproduce ese historial antes de calcular nuevas generaciones.
5. Selecciona una fila para ver el cromosoma, su valor x y su aptitud. El índice identifica la posición en esa generación, no una identidad persistente ni una genealogía.
6. **Exportar CSV + PNG** crea una subcarpeta con todos los datos calculados y la gráfica de la generación visible.

En la curva, los puntos turquesa representan individuos y la estrella al mejor de la generación. Los individuos con el mismo valor se superponen: el tamaño del punto indica su multiplicidad y el histograma permite ver las cantidades. Las líneas discontinuas son referencias del libro; **no se usan para generar ni dirigir la población**.

El panel inferior muestra la concentración de individuos y las curvas de mejor aptitud histórica y aptitud media. Los valores siempre corresponden a la función original, incluso cuando la ruleta usa una transformación para minimizar. Diversidad significa proporción de cromosomas diferentes.

El intervalo de reproducción es una espera entre cuadros, no una garantía de velocidad; dibujar y calcular también toma tiempo. La aplicación admite hasta dos millones de registros para limitar el consumo de memoria del historial.

### Parámetros

| Parámetro | Significado |
|---|---|
| Población | Número constante de individuos en cada generación |
| Generaciones | Transiciones evolutivas; con la población inicial hay G+1 estados |
| Tolerancia P1 | Resolución máxima de la discretización binaria; no garantiza error respecto al óptimo |
| P. cruce | Probabilidad de seleccionar cada individuo no reservado para cruzarse; los seleccionados se emparejan |
| P. mutación | Probabilidad **por bit**; no es por individuo completo |
| Fracción élite | 0.02 significa 2%; 0 desactiva elitismo |
| Semilla | Repite el mismo experimento con la misma configuración y versión del software |

No hay detención anticipada por tolerancia: se realizan las generaciones configuradas.

**Ejemplo del apéndice** carga F2, Proyecto 1, intervalo [0,32], tolerancia 0.0001, población 500, generaciones 1000, cruce 0.4, mutación 0.001 y élite 2% (p. 296). La semilla 42 se añade para reproducibilidad. La configuración inicial de la ventana (100 individuos, 100 generaciones) es más ligera para explorar.

## Ejecutar sin ventana

```powershell
# Versión 1.0: el ejemplo del apéndice (F2)
python main.py --sin-interfaz --version 1.0 --salida resultados/P1_v1_F2

# La primera función de maximización también está disponible
python main.py --sin-interfaz --version 1.0 --funcion f1 --salida resultados/P1_v1_F1

# Versión 2.0: el ejemplo del apéndice (M2)
python main.py --sin-interfaz --version 2.0 --salida resultados/P1_v2_M2

# Primera función de minimización
python main.py --sin-interfaz --version 2.0 --funcion min1 --salida resultados/P1_v2_M1

# Parámetros del ejemplo C++ de la página 296
python main.py --sin-interfaz --version 1.0 --poblacion 500 --generaciones 1000 --cruce 0.4 --mutacion 0.001 --tolerancia 0.0001 --salida resultados/ejemplo_libro
```

`--version 1.0` elige F2 por defecto; `--version 2.0` elige M2. Si se indica una función incompatible con la versión, el programa muestra un error. También se puede indicar solo `--funcion`; el objetivo se deduce de ella. Sin argumentos se abre la ventana en F1. Ya no existe la opción `--proyecto`.

En consola, volver a utilizar el mismo directorio de salida reemplaza sus cuatro archivos de resultados. La ventana crea una carpeta distinta en cada exportación.

Cada exportación contiene:

- `generaciones.csv`: mejor individuo, media, desviación, diversidad y mejor histórico por generación.
- `individuos.csv`: cromosoma, x y f(x) de todos los individuos de todas las generaciones calculadas, incluida la 0. En hojas de cálculo importa la columna de bits como **texto** para conservar los ceros iniciales.
- `resumen.json`: configuración, fórmula, intervalo, versión de DEAP y mejor solución encontrada.
- `grafica.png`: curva con población, histograma y convergencia. Si se exporta desde la ventana, corresponde a la generación que se está viendo.

## Cómo se adaptó C++ a Python

| Concepto del libro | Implementación |
|---|---|
| `TIndividuo`, `TGenes`, `TPoblacion` | Individuos creados con `deap.creator`, listas de bits y lista de población |
| `poblacion_inicial`, `genera_indiv` | `tools.initRepeat`, generadores aleatorios y `Toolbox` |
| `bin_dec`, `decod` | `decodificar`, primer bit de menor peso (LSB), como en p. 301 |
| Longitud binaria | `ceil(log2(1+(max-min)/TOL))`, p. 298; mínimo 2 bits |
| `adaptacion` | Evaluación de la función; devuelve la tupla que requiere DEAP |
| `seleccion` | `tools.selRoulette` con pesos positivos separados de la aptitud original |
| `reproduccion`, `cruce` de P1 | Selección de candidatos por probabilidad y `tools.cxOnePoint` |
| `mutacion` de P1 | `tools.mutFlipBit`, probabilidad independiente por bit |
| Elitismo | `tools.selBest` y copias protegidas de los mejores |
| Estadísticas y mejor solución | `tools.Statistics`, `tools.Logbook`, `tools.HallOfFame` |

El uso de DEAP es parte del algoritmo: crea los individuos, administra aptitudes, registra operadores, selecciona y produce variación binaria. El ciclo generacional explícito permite inspeccionar cada estado. Véase la [documentación oficial de operadores y algoritmos](https://deap.readthedocs.io/en/master/tutorials/basic/part2.html).

### Correcciones y decisiones documentadas

- **Maximizar/minimizar:** `Fitness` usa peso +1 o -1 según corresponda. El listado de maximización compara algunas aptitudes de hijos con `<` (p. 302); no se copia esa inconsistencia. La reserva explícita de élites conserva siempre los mejores según el objetivo.
- **Ruleta en minimización:** no basta con poner peso -1 en DEAP. Se usa una aptitud de selección distinta: `cmax + max(abs(cmax)*0.01, 1e-12) - f(x)`. La expresión del C++ `cmax + cmax/100` (p. 307) puede producir pesos negativos cuando cmax es negativo. Se calcula cmax a partir de aptitudes originales. La variante de la p. 154 usa margen 5%; aquí se toma el 1% del apéndice corregido.
- **Poblaciones iguales o con suma cero:** la selección queda uniforme; no se divide entre cero ni se pierde tamaño de población.
- **Cruce válido:** DEAP elige un corte interno entre 1 y L-1, en vez del rango del listado que puede exceder el cromosoma. Cada pareja obtiene su corte. Si sobra un candidato impar, no se cruza.
- **Élite:** se reservan `max(1, int(N*fracción))` individuos cuando la fracción es positiva. En el C++ un N pequeño podría dar cero; aquí se mantiene al menos uno. Las copias seleccionadas por ruleta sí pueden variar; solo las copias reservadas están protegidas. Es una adaptación explícita, no una reproducción idéntica de las banderas del C++.
- **Copias independientes:** se clonan los padres antes de modificarlos. Los estados guardados usan tuplas y no cambian al evolucionar.
- **F1:** la expresión correcta es `((x-0.1)/0.8)**2`. Es distinta de `(x-0.1/0.8)**2`. Se respetó la fórmula del libro; no se modificó el archivo preexistente de la otra carpeta.

Los algoritmos son estocásticos: no garantizan llegar al óptimo global en cada ejecución. Una meseta puede indicar convergencia prematura. Las referencias dibujadas son aproximadas y no intervienen en la búsqueda.

## Archivos y verificación

- `main.py`: entrada gráfica o por consola.
- `funciones.py`: fórmulas y referencias del libro.
- `evolucion.py`: algoritmo y configuración DEAP.
- `app.py`: ventana y controles.
- `graficas.py`: visualización de cada generación.
- `exportar.py`: resultados CSV, JSON y PNG.
- `tests/`: comprobaciones del algoritmo y de los controles de la ventana.
- `resultados/`: ejemplos calculados, conservados para revisión.

```powershell
python -m unittest discover -s tests -v
python tests/comprobar_interfaz.py
```

Las pruebas comprueban fórmulas, decodificación, resolución, ruleta con negativos, límites, tamaño de población, elitismo, reproducibilidad, independencia de copias, parámetros inválidos y exportación. Hay un caso de convergencia con semilla fija para cada una de las cuatro funciones; eso no constituye una garantía para otras semillas.

Referencias de lectura: páginas impresas 151–154 y 295–312. El PDF contiene dos páginas impresas por imagen: la página impresa 296 aparece en la **página 148 del visor**, y la 305 en la **152 del visor**.
