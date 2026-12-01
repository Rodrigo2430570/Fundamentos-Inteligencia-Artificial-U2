# Laboratorio de grafos · Fundamentos de IA

Aplicación de escritorio en **Python y Qt (PySide6)**, con NetworkX para las distribuciones
alternativas del dibujo y para verificar las soluciones. Interfaz y explicaciones en español.

## Ejecutar

Requiere Python 3.10 o posterior y las dependencias de `requirements.txt`.
Qt ofrece escalado de alta densidad, gráficos vectoriales con antialiasing,
tipografía nítida, controles de teclado y tablas con encabezados fijos al desplazarse.

Desde esta carpeta:

```powershell
python -m pip install -r requirements.txt
python main.py
```

También puedes abrir **iniciar.bat** con doble clic. No hace falta conexión a Internet
para utilizar el programa después de instalar las dependencias. Si vienes de la
versión anterior de Tkinter, instala nuevamente `requirements.txt` para incluir Qt.

## Uso

1. Selecciona Dijkstra, Bellman-Ford, Warshall-Floyd o A*.
2. Elige origen y destino. Cambiar de algoritmo selecciona automáticamente el grafo correspondiente.
3. Pulsa **Preparar búsqueda**, después **Reproducir**, o directamente **Reproducir**.
4. Los botones del reproductor permiten volver al inicio, retroceder, avanzar y ver el resultado final.
   Al pasar el cursor se muestra el nombre del control. La barra inferior permite buscar cualquier paso.
5. Abre **Matrices** junto a **Grafo**. El selector permite consultar y exportar a CSV cada matriz.

La velocidad se puede elegir entre **0.5 y 500 pasos por segundo**. El reloj usa
tiempo real y avanza varios estados por fotograma cuando es necesario. El historial
completo se conserva: puedes pausar y retroceder a los pasos que no se alcanzaron
a dibujar individualmente. La velocidad efectiva depende del equipo y del tamaño de ventana.

La opción **Omitir pasos sin mejora** simplifica la animación de Dijkstra,
Bellman-Ford y A*. Si la desactivas puedes inspeccionar también las comparaciones
fallidas registradas. Warshall-Floyd siempre calcula los 30³ pares/intermediarios,
pero su animación guarda las mejoras y los resúmenes por intermediario.

Controles de visualización:

- Rueda del ratón o botones +/−: zoom.
- Arrastrar el fondo: desplazar el dibujo.
- Arrastrar un nodo: modificar su posición visual.
- Doble clic o **Ajustar**: encuadrar todos los nodos.
- Distribuciones original, circular y automática reproducible.
- Mostrar/ocultar pesos e identificadores de aristas.
- Arrastrar el separador horizontal: ajustar el espacio del grafo y la tabla de distancias.
- Espacio: reproducir/pausar; flechas izquierda/derecha: pasos, cuando el foco no está en otro control.

Los nodos mantienen el aspecto circular azul de la primera imagen. Bellman-Ford
utiliza las mismas posiciones y estilo, añadiendo las flechas y los pesos negativos
de la segunda imagen. Verde intenso indica la ruta final; naranja, el paso actual.

## Datos transcritos

Ambos grafos contienen **30 nodos y 63 aristas**. Las etiquetas se conservan,
incluyendo `0`, `44`, `69`, `70` y `666`; no se confunden con los índices de las matrices.

- Dijkstra, Warshall-Floyd y A*: grafo no dirigido, con los pesos positivos de la primera imagen.
- Bellman-Ford: grafo dirigido de la segunda imagen. Tiene ocho aristas negativas:
  `11→21: −2`, `11→24: −7`, `6→9: −7`, `9→10: −3`, `5→20: −2`,
  `3→69: −6`, `23→16: −11` y **`666→13: −777`**. Esta última conserva peso **+777**
  en el grafo no dirigido. El signo se comprueba explícitamente en las pruebas.
- Entre **12 y 16 hay dos aristas**, de pesos **16 y 3**. En el grafo dirigido
  ambas van de **12 a 16**. Se preservan individualmente, sin descartar ninguna.
- El grafo dirigido proporcionado no contiene ciclos negativos. La implementación
  de Bellman-Ford también detecta esos ciclos si se cambian los datos.

Los datos están en `graph_data.py`, en `POSITIONS` y `DIRECTED_EDGES`. Se usan
solamente para construir la representación matricial.

## Representación por matrices

Los algoritmos propios no llaman a las funciones de rutas de NetworkX ni recorren
objetos de nodos conectados mediante punteros. Usan arreglos y matrices de Python.
La lista de aristas es una transcripción de entrada, no una lista de adyacencia.

| Matriz | Tamaño | Convención |
|---|---|---|
| Adyacencia ponderada | 30 × 30 | Peso mínimo entre extremos; ∞ si no hay conexión; diagonal 0 |
| Adyacencia de cantidad | 30 × 30 | Cantidad de aristas; registra 2 entre 12 y 16 |
| Incidencia | 30 × 63 | No dirigido: +1 en ambos extremos. Dirigido: −1 en origen y +1 en destino |
| Mejor arista | 30 × 30 | Columna de incidencia correspondiente al peso mínimo, para resaltar la ruta |
| Distancias D | 30 × 30 | Distancias de todos los pares durante Warshall-Floyd |
| Siguiente salto | 30 × 30 | Reconstrucción de rutas de Warshall-Floyd |

Los pesos de las 63 columnas de incidencia se guardan en un vector y se muestran en
la opción **Catálogo de aristas**. La matriz de incidencia es estructural: sus signos indican
dirección, no el signo del peso. Una arista de peso cero sigue siendo una conexión;
por eso la ausencia de arista se representa con infinito.

En el visor, filas y columnas llevan las etiquetas originales. Hay desplazamiento
horizontal y vertical con encabezados visibles. **Distancias · D** se actualiza al cambiar de
paso y destaca las celdas implicadas; el texto del paso identifica la celda que mejora.
El CSV exporta la matriz del paso actual con encabezados y codificación UTF-8 BOM.

El selector abre automáticamente la representación utilizada por cada algoritmo:

| Algoritmo | Matriz que abre | Otras vistas de cálculo |
|---|---|---|
| Dijkstra | Adyacencia ponderada W | Distancia, predecesor y estado de cada nodo |
| Bellman-Ford | Incidencia dirigida B | Catálogo de pesos con signo y distancias por pasada |
| Warshall-Floyd | Distancias D del paso actual | Matriz de siguiente salto para reconstruir rutas |
| A* | Adyacencia ponderada W | Valores g, h, f y predecesor ya usados por el algoritmo |

Todos conservan acceso a adyacencia ponderada, incidencia, adyacencia de cantidad y
catálogo de aristas. En Bellman-Ford los signos −1/+1 de incidencia representan
orientación; los pesos negativos reales aparecen en W y en el catálogo.

## Implementación de cada algoritmo

**Dijkstra.** Selecciona mediante un barrido el nodo no fijado con menor distancia.
Explora la fila correspondiente de la matriz de adyacencia y relaja sus vecinos.
Termina al fijar el destino o agotar los alcanzables. Tiempo O(V²).

**Bellman-Ford.** Realiza hasta V−1 pasadas por las columnas de la incidencia y
termina antes si no hay mejoras. La comprobación adicional encuentra ciclos negativos
alcanzables y propaga −∞ a sus descendientes. Un ciclo desconectado del origen no
invalida la consulta. El algoritmo habitual es O(VE); esta implementación didáctica
lee los extremos escaneando cada columna de incidencia, por lo que cuesta O(V²E).

**Warshall-Floyd (Floyd-Warshall).** Actualiza
`D[i][j] = min(D[i][j], D[i][k] + D[k][j])` para cada intermediario k y todos los
pares i, j. Calcula todos los pares aunque se elijan origen y destino para mostrar
una ruta concreta. La matriz de siguiente salto permite reconstruirla. Tiempo O(V³)
para el cálculo; la creación de estados visuales añade trabajo y memoria.

**A*.** Selecciona la menor `f(v) = g(v) + h(v)` mediante barrido matricial. Usa
`h(v) = α · distancia_euclidiana(v, destino)`, donde
`α = min(peso(u,v) / distancia_euclidiana(u,v))` para aristas de longitud no nula.
La desigualdad triangular garantiza `h(u) ≤ peso(u,v) + h(v)` y `h(destino)=0`;
por tanto la heurística es consistente y admisible. No se utilizan los resultados
de otro algoritmo para construirla. Por las aristas largas y baratas de este grafo,
la escala es pequeña: A* puede explorar casi tantos nodos como Dijkstra, lo cual
es correcto. Se conservan las coordenadas originales para calcular h aunque se
reacomode el dibujo. Tiempo O(V²).

Las distancias son provisionales durante la búsqueda. Dijkstra y A* se detienen
al fijar el destino: otros nodos todavía pueden tener distancias provisionales.
Bellman-Ford calcula desde un origen a todos los nodos, y Warshall-Floyd, todos los pares.

Los estados se guardan como instantáneas independientes para permitir retroceder
sin alterar el cálculo. La memoria del historial es adicional a la del algoritmo.

## Ejemplo comprobado

Con origen **29** y destino **70**:

| Algoritmo | Costo | Ruta |
|---|---:|---|
| Dijkstra, Warshall-Floyd y A* | 31 | 29 → 21 → 11 → 10 → 1 → 2 → 17 → 70 |
| Bellman-Ford | −734 | 29 → 7 → 14 → 4 → 18 → 666 → 13 → 16 → 17 → 70 |

Los resultados difieren porque Bellman-Ford utiliza direcciones y pesos distintos.
Puede haber empates: cualquiera de las rutas con el mismo costo mínimo es válida.

## Archivos

- `main.py`: punto de entrada.
- `app.py`: ventana Qt y coordinación de controles.
- `graph_view.py`: dibujo vectorial, zoom, desplazamiento y arrastre de nodos.
- `matrix_view.py`: modelos de tablas, matrices por algoritmo y exportación CSV.
- `playback.py`: reloj de animación con velocidades superiores a la tasa de dibujo.
- `ui_style.py` y `assets/`: estilo visual e iconos vectoriales.
- `graph_data.py`: transcripción, matrices y conversión auxiliar a NetworkX.
- `algorithms.py`: cuatro algoritmos y sus estados de animación.
- `tests/test_algorithms.py`: comparación independiente con NetworkX y casos límite.
- `tests/test_app.py`: integración de controles Qt, matrices, exportación y velocidad.
- `tests/render_previews.py`: renderizado de la interfaz en modo offscreen para revisión visual.
- `requirements.txt`: dependencias de la interfaz, distribuciones alternativas y pruebas.
- `iniciar.bat`: inicio mediante doble clic en Windows.

## Verificación

```powershell
python -m unittest discover -s tests -v
```

Las pruebas comprueban dimensiones, incidencia, paralelas, los 900 pares de Dijkstra
y A*, los 30 orígenes de Bellman-Ford, todos los valores de la matriz de Warshall-Floyd,
la consistencia/admisibilidad de h, pesos cero, origen igual al destino, destinos
inalcanzables y ciclos negativos alcanzables y desconectados. También se comprueban
el peso −777, la nueva ruta de Bellman-Ford, las matrices predeterminadas por algoritmo,
la exportación con signo y el reloj a 500 pasos/s. Las pruebas de interfaz usan Qt
en modo offscreen y no controlan ni capturan el escritorio del usuario.
