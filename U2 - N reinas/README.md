# Las N reinas

El objetivo es colocar N reinas en un tablero de N × N sin que dos se ataquen por fila, columna o diagonal. La aplicación busca una solución con un algoritmo genético y permite inspeccionar la población de cada generación.

![Tablero de N reinas y trazado de una cruza y mutación](docs/vista.png)

## Abrir en Windows

Haz doble clic en `ejecutar.bat` o abre una terminal en la carpeta y ejecuta `python main.py`. Se requiere Python 3.10 o superior con Tkinter. Tkinter forma parte de la instalación estándar de Python para Windows.

## Explorar la evolución

1. Abre **Parámetros** y elige un preajuste o configura el tamaño, la población, la semilla, el límite y los operadores. Pulsa **Aplicar y reiniciar** para crear la población inicial.
2. Pulsa **+1 generación** para avanzar manualmente o **Buscar solución** para correr hasta cero conflictos o hasta el límite configurado. La velocidad **Visual** permite seguir el avance de una generación a la vez. Los tableros de 2 y 3 reinas carecen de solución.
3. En **Población**, elige una generación y un individuo. Haz clic en una reina para enfocar sus líneas de ataque. En **Trazado**, puedes revisar los padres, el cromosoma previo a la mutación y el resultado. Las columnas resaltadas marcan el intercambio.
4. En **Convergencia**, alterna entre la gráfica de conflictos y la de diversidad. La diversidad indica qué porcentaje de los cromosomas son distintos dentro de la población. Puedes explorar una generación desde la gráfica y exportar el historial como CSV.
5. En **Soluciones**, selecciona un tablero válido para verlo. Pulsa **Buscar otra solución** para continuar hasta hallar un cromosoma distinto o alcanzar el límite. El preajuste **Dos soluciones · 4 reinas** encuentra sus dos disposiciones en las generaciones 1 y 2, respectivamente, al usar ambos botones de búsqueda.

Con los parámetros iniciales (8 reinas, población de 60 y semilla 42), la búsqueda alcanza cero conflictos en la generación 2.

## Taller de tablero

Crea un tablero al azar o copia el individuo que estás viendo en **Evolución genética**. Un clic en una casilla mueve ahí la reina de esa columna e intercambia su fila anterior con la otra reina. Así se conserva una reina por fila y por columna. La lista de pares atacantes se actualiza al instante y puedes deshacer cada cambio.

## Cómo funciona el algoritmo

- `genetico.py` representa a cada individuo como una permutación. La posición de cada gen indica la columna y su valor indica la fila de la reina, numerada desde arriba en la interfaz. La aptitud se mide por el número de pares que se atacan por diagonal.
- Los padres se eligen por torneo o por rango. La cruza por orden (OX) y la cruza por ciclos (CX) producen nuevas permutaciones válidas.
- La mutación intercambia dos filas dentro del cromosoma. En el modo guiado se elige una reina en conflicto y se evalúan hasta seis intercambios para escoger el que deja menos ataques.
- Cada generación conserva al mejor individuo e incorpora nuevos cromosomas aleatorios para mantener la diversidad. La semilla fija la secuencia aleatoria para repetir una ejecución con los mismos parámetros.
- `tablero.py` dibuja las reinas y las diagonales. `paneles.py` contiene el trazado, la gráfica y la galería. `taller.py` coordina la edición manual. `tema.py` define la paleta y los estilos, y `main.py` conecta estos módulos con el motor genético.

## Verificar

Ejecuta `python -B -m unittest -v` desde esta carpeta. Las pruebas revisan la diversidad, el registro de soluciones distintas y los límites de la evolución.

Problema y representación genética consultados en la práctica de referencia. [Problema de las N reinas · repositorio de César Euresti](https://github.com/cesar-upv/2430233_FUNDAMENTOS_IA_UNIDAD_2/tree/main/04-n-reinas)
