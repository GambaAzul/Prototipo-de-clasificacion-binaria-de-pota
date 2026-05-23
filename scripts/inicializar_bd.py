from pathlib import Path
import sys

raiz = Path(__file__).resolve().parents[1]
if str(raiz) not in sys.path:
    sys.path.insert(0, str(raiz))

from src.pota_core.base_datos import inicializar_base_datos

if __name__ == "__main__":
    inicializar_base_datos()
    print("Base de datos inicializada correctamente.")
