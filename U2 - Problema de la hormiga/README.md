# Problema de la hormiga

La hormiga se desplaza una casilla por movimiento en las cuatro direcciones. Recoge todos los alimentos y termina en la meta usando el menor número de movimientos. Puedes seguir la búsqueda y comparar cómo se comportan BFS, Dijkstra y A* sobre el mismo mapa.

![Ruta y controles de búsqueda del problema de la hormiga](docs/vista.png)

## Abrir en Windows

Haz doble clic en `ejecutar.bat` o abre una terminal en la carpeta y ejecuta `python main.py`. Se requiere Python 3.10 o superior con Tkinter. Tkinter forma parte de la instalación estándar de Python para Windows.

## Explorar y editar

1. Selecciona un escenario. **Sendero del bosque** tiene cuatro alimentos y una ruta óptima de 35 movimientos. **Ruta de iniciación** sirve para explorar en pocos pasos. **Paso por la meta** obliga a regresar a la meta después de recoger el último alimento. **Alimento aislado** permite ver cómo termina una búsqueda sin solución.
2. En **Búsqueda**, elige el algoritmo y pulsa **Buscar ruta** o **+1 expansión**. Usa la velocidad **Visual** para observar cómo aparecen las casillas exploradas y las que quedan en la frontera. Puedes activar o quitar cualquiera de las dos capas.
3. Cuando se encuentre una ruta, pulsa **Reproducir**, usa **−1** y **+1** o arrastra el deslizador. La línea más oscura marca el trayecto recorrido y el contador se actualiza cada vez que se recoge un alimento.
4. En **Editar mapa**, coloca muros y alimentos o mueve el inicio y la meta. Puedes arrastrar el cursor para pintar y usar el clic derecho para borrar. El generador admite de 6 a 20 filas y columnas, hasta 8 alimentos y entre 0 y 45 % de muros. La semilla reproduce el mismo mapa y el generador sitúa los objetivos en la misma región transitable.
5. Usa **Guardar mapa** y **Abrir mapa** para reutilizar un escenario en formato JSON.

## Comparar algoritmos

En **Comparar algoritmos**, pulsa **Comparar mapa actual**. La tabla mide movimientos, estados expandidos, tamaño máximo de la frontera y tiempo de cálculo. Puedes guardar los resultados como CSV. En **Sendero del bosque**, BFS y Dijkstra expanden 1,447 estados y A* expande 68. Los tres encuentran una ruta de 35 movimientos.

## Cómo se calcula la ruta

- `rutas.py` contiene el mapa, la generación con semilla y la búsqueda incremental. Cada estado incluye una casilla y una máscara de alimentos pendientes. Visitar la misma casilla con otro conjunto de alimentos cuenta como un estado distinto.
- BFS usa una cola FIFO. Dijkstra ordena los estados por costo acumulado. Como cada paso cuesta uno, ambos encuentran la misma longitud óptima.
- A* usa la distancia real por el mapa al alimento pendiente más cercano y el costo de un árbol de expansión mínima que une los alimentos restantes y la meta. Su suma es una cota inferior. Cuando se acaba la comida, usa la distancia directa por el mapa hasta la meta.
- `escenarios.py` define los escenarios y valida el formato JSON. `tablero.py` dibuja la cuadrícula e interpreta los clics. `comparacion.py` ejecuta y presenta la comparativa. `tema.py` contiene la paleta y los estilos, y `main.py` coordina la aplicación.

## Verificar

Ejecuta `python -B -m unittest -v` desde esta carpeta. Las pruebas revisan los escenarios, la frontera de búsqueda y la importación y exportación de mapas.

Problema y métodos de búsqueda consultados en la práctica de referencia. [Problema de la hormiga · repositorio de César Euresti](https://github.com/cesar-upv/2430233_FUNDAMENTOS_IA_UNIDAD_2/tree/main/01-problema-hormiga)
