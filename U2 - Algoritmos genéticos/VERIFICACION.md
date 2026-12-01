# Verificación de la entrega activa: Proyecto 1

Entorno comprobado: Windows, Python 3.14.0, DEAP 1.4.4, NumPy 2.3.5 y Matplotlib 3.10.7.

- `python -m unittest discover -s tests -v`: **9 pruebas aprobadas**. Incluye las cuatro funciones de las versiones 1.0 y 2.0.
- `python tests/comprobar_interfaz.py`: **aprobado**. Verifica población inicial, visibilidad del control de reproducción, avance, revisión sin recalcular, reproducción, pausa, cambio entre versiones 1.0 y 2.0, cromosomas binarios en minimización, finalización y deslizador.
- Revisión visual de la ventana a 1400 × 820 y de los PNG exportados: gráficos y controles legibles. Captura en `resultados/vista_interfaz.png`.
- Verificación previa del mismo algoritmo binario, conservada como referencia (antes de reorganizar la interfaz). Ejemplo del libro, p. 296: **500 individuos, 1000 generaciones**, cruce 0.4, mutación 0.001, tolerancia 0.0001, élite 2% y semilla añadida 42. Se completaron 1001 estados con población de tamaño constante. Mejor resultado: **x = 31.5004873285, f(x) = 22.3136781465**. Tiempo medido del cálculo y almacenamiento del historial: aproximadamente 86 segundos en este equipo; no incluye reproducción gráfica.

Resultados de las configuraciones iniciales, con 100 individuos, 100 generaciones, cruce 0.6, mutación 0.01, élite 2% y semilla 42:

| Proyecto | Función | Mejor x encontrado | f(x) |
|---|---|---:|---:|
| 1, binario | F1 | 0.0999816883 | 0.9999997511 |
| 1, binario | F2 | 31.5005483638 | 22.3136781358 |
| 1, binario | M1 | 3.0853330332 | 0.0883633954 |
| 1, binario | M2 | 203.1249944121 | -201.7827114794 |

Estos son resultados observados, no óptimos impuestos al algoritmo. Por ejemplo, M2 binaria aún tiene error apreciable con esos parámetros. Es parte del comportamiento estocástico que se puede estudiar cambiando generaciones, tamaño de población, mutación y semilla. El elitismo evita perder la mejor solución encontrada, pero no garantiza encontrar el óptimo global.

Se conservaron exportaciones completas de ejemplo para P1-F1, P1-F2, P1-M1 y P1-M2 en `resultados/`. Cada una incluye población inicial y las 100 generaciones siguientes.

El respaldo original del Proyecto 2 se verificó antes de los cambios: 30 archivos comparados byte por byte dentro del ZIP, con integridad de compresión comprobada y manifiesto SHA-256. Se mantiene fuera del programa activo en `respaldo_proyecto_2/`.
