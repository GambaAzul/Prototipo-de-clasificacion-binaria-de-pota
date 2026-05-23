from argparse import ArgumentParser
from pathlib import Path
import shutil

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
PALABRAS_POTA = ["pusit", "squid", "pota", "calamar"]
PALABRAS_BUEN = ["fresh", "bueno", "buena", "buen"]
PALABRAS_MAL = ["spoiled", "non-fresh", "non_fresh", "mal", "deteriorado", "deteriorada"]


def crear_argumentos():
    parser = ArgumentParser()
    parser.add_argument("--origen", type=Path, required=True)
    parser.add_argument("--destino", type=Path, default=Path("datos/dataset"))
    parser.add_argument("--limpiar", action="store_true")
    return parser.parse_args()


def obtener_clase(nombre):
    texto = nombre.lower()
    es_pota = any(palabra in texto for palabra in PALABRAS_POTA)
    if not es_pota:
        return None
    if any(palabra in texto for palabra in PALABRAS_MAL):
        return "mal_estado"
    if any(palabra in texto for palabra in PALABRAS_BUEN):
        return "buen_estado"
    return None


def copiar_imagenes(origen, destino, limpiar):
    if limpiar and destino.exists():
        shutil.rmtree(destino)
    (destino / "buen_estado").mkdir(parents=True, exist_ok=True)
    (destino / "mal_estado").mkdir(parents=True, exist_ok=True)
    contadores = {"buen_estado": 0, "mal_estado": 0, "ignoradas": 0}
    imagenes = [ruta for ruta in origen.rglob("*") if ruta.suffix.lower() in EXTENSIONES]
    for ruta in imagenes:
        clase = obtener_clase(ruta.name)
        if clase is None:
            contadores["ignoradas"] += 1
            continue
        nombre_destino = f"{ruta.stem}{ruta.suffix.lower()}"
        salida = destino / clase / nombre_destino
        if salida.exists():
            salida = destino / clase / f"{ruta.stem}_{contadores[clase]}{ruta.suffix.lower()}"
        shutil.copy2(ruta, salida)
        contadores[clase] += 1
    return contadores


if __name__ == "__main__":
    argumentos = crear_argumentos()
    if not argumentos.origen.exists():
        raise SystemExit("La carpeta de origen no existe.")
    resultado = copiar_imagenes(argumentos.origen, argumentos.destino, argumentos.limpiar)
    print("Dataset preparado.")
    print("Buen estado:", resultado["buen_estado"])
    print("Mal estado:", resultado["mal_estado"])
    print("Ignoradas:", resultado["ignoradas"])
