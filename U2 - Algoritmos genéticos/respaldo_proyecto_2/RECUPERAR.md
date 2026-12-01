# Respaldo del Proyecto 2 — fuera de la entrega activa

Se guardó el 14 de octubre de 2026, antes de retirar el Proyecto 2 de la aplicación principal, a petición del usuario.

`implementacion_completa_original.zip` contiene los 30 archivos de la implementación anterior: el programa con ambos proyectos, operadores reales, interfaz, pruebas, documentación, dependencias y resultados. Se excluyeron archivos temporales y cachés de Python. Todos los archivos comprimidos se compararon byte por byte con los originales y se comprobó la integridad del ZIP. `SHA256.json` conserva sus hashes.

Las carpetas `ejemplo_P2_F1` y `ejemplo_P2_M2` contienen además los resultados del Proyecto 2 sin necesidad de abrir el ZIP.

## Recuperar sin sobrescribir el Proyecto 1

Desde la carpeta principal del proyecto, ejecuta en PowerShell:

```powershell
Expand-Archive -LiteralPath '.\respaldo_proyecto_2\implementacion_completa_original.zip' -DestinationPath '.\Proyecto_2_recuperado'
Set-Location '.\Proyecto_2_recuperado'
python -m pip install -r requirements.txt
python main.py --proyecto 2
```

Usa una carpeta de destino nueva. La copia recuperada conserva el selector original de proyectos 1 y 2. El Proyecto 2 usa genes reales, cruce aritmético y mutación uniforme; sus funciones compartidas, gráficas, exportaciones y pruebas ya están implementadas.

Para reintegrarlo en la aplicación principal, recuperar de esta copia las ramas de `evolucion.py`, el selector en `app.py`, la opción `--proyecto` de `main.py` y sus pruebas. No hace falta reprogramar los operadores ni las funciones. La aplicación activa agregó un selector explícito de versiones 1.0/2.0; conservarlo al combinar ambas interfaces.
