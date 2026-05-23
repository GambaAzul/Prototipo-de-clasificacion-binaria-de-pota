from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "datos"
BASE_DATOS = DATOS / "base_datos" / "pota_vision.db"
UPLOADS = DATOS / "uploads"
RESULTADOS = DATOS / "resultados"
MODELOS = DATOS / "modelos"
DATASET = DATOS / "dataset"

for ruta in [DATOS, BASE_DATOS.parent, UPLOADS, RESULTADOS, MODELOS, DATASET / "buen_estado", DATASET / "mal_estado"]:
    ruta.mkdir(parents=True, exist_ok=True)
