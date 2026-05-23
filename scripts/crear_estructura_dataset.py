from pathlib import Path

rutas = [
    Path("datos/dataset/buen_estado"),
    Path("datos/dataset/mal_estado"),
    Path("datos/modelos"),
    Path("datos/uploads"),
    Path("datos/resultados"),
    Path("datos/base_datos")
]

for ruta in rutas:
    ruta.mkdir(parents=True, exist_ok=True)

print("Estructura creada correctamente.")
