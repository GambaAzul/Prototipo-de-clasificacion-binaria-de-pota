from pathlib import Path
import sys

raiz = Path(__file__).resolve().parents[1]
if str(raiz) not in sys.path:
    sys.path.insert(0, str(raiz))

from argparse import ArgumentParser
from pathlib import Path
import copy
import time
import torch
from torch import nn, optim
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms, models
from src.pota_core.rutas import DATASET, MODELOS


def crear_argumentos():
    parser = ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--salida", type=Path, default=MODELOS / "modelo_pota_efficientnet_b0.pth")
    parser.add_argument("--epocas", type=int, default=10)
    parser.add_argument("--lote", type=int, default=16)
    parser.add_argument("--aprendizaje", type=float, default=0.0003)
    parser.add_argument("--validacion", type=float, default=0.2)
    parser.add_argument("--sin_preentrenado", action="store_true")
    return parser.parse_args()


def crear_modelo(cantidad_clases, sin_preentrenado):
    pesos = None
    if not sin_preentrenado:
        try:
            pesos = models.EfficientNet_B0_Weights.DEFAULT
        except Exception:
            pesos = None
    modelo = models.efficientnet_b0(weights=pesos)
    entradas = modelo.classifier[1].in_features
    modelo.classifier[1] = nn.Linear(entradas, cantidad_clases)
    return modelo


def exactitud(modelo, cargador, dispositivo):
    modelo.eval()
    correctas = 0
    total = 0
    perdida_total = 0
    criterio = nn.CrossEntropyLoss()
    with torch.no_grad():
        for imagenes, etiquetas in cargador:
            imagenes = imagenes.to(dispositivo)
            etiquetas = etiquetas.to(dispositivo)
            salida = modelo(imagenes)
            perdida = criterio(salida, etiquetas)
            predicciones = torch.argmax(salida, dim=1)
            correctas += int((predicciones == etiquetas).sum().item())
            total += int(etiquetas.size(0))
            perdida_total += float(perdida.item()) * int(etiquetas.size(0))
    return perdida_total / total if total else 0, correctas / total if total else 0


def entrenar(argumentos):
    transformacion_entrenamiento = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomResizedCrop(224, scale=(0.75, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(12),
        transforms.ColorJitter(brightness=0.18, contrast=0.18, saturation=0.12),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    dataset = datasets.ImageFolder(argumentos.dataset, transform=transformacion_entrenamiento)
    if len(dataset.classes) != 2:
        raise SystemExit(f"Se esperaban 2 clases y se encontraron {len(dataset.classes)}: {dataset.classes}")
    cantidad_validacion = max(1, int(len(dataset) * argumentos.validacion))
    cantidad_entrenamiento = len(dataset) - cantidad_validacion
    generador = torch.Generator().manual_seed(42)
    datos_entrenamiento, datos_validacion = random_split(dataset, [cantidad_entrenamiento, cantidad_validacion], generator=generador)
    cargador_entrenamiento = DataLoader(datos_entrenamiento, batch_size=argumentos.lote, shuffle=True, num_workers=0)
    cargador_validacion = DataLoader(datos_validacion, batch_size=argumentos.lote, shuffle=False, num_workers=0)
    dispositivo = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    modelo = crear_modelo(len(dataset.classes), argumentos.sin_preentrenado).to(dispositivo)
    criterio = nn.CrossEntropyLoss()
    optimizador = optim.AdamW(modelo.parameters(), lr=argumentos.aprendizaje)
    mejor_estado = copy.deepcopy(modelo.state_dict())
    mejor_exactitud = 0
    inicio = time.time()
    print("Clases:", dataset.classes)
    print("Dispositivo:", dispositivo)
    for epoca in range(1, argumentos.epocas + 1):
        modelo.train()
        perdida_entrenamiento = 0
        total_entrenamiento = 0
        for imagenes, etiquetas in cargador_entrenamiento:
            imagenes = imagenes.to(dispositivo)
            etiquetas = etiquetas.to(dispositivo)
            optimizador.zero_grad()
            salida = modelo(imagenes)
            perdida = criterio(salida, etiquetas)
            perdida.backward()
            optimizador.step()
            perdida_entrenamiento += float(perdida.item()) * int(etiquetas.size(0))
            total_entrenamiento += int(etiquetas.size(0))
        perdida_validacion, exactitud_validacion = exactitud(modelo, cargador_validacion, dispositivo)
        perdida_media = perdida_entrenamiento / total_entrenamiento if total_entrenamiento else 0
        print(f"Época {epoca}/{argumentos.epocas} | pérdida entrenamiento {perdida_media:.4f} | pérdida validación {perdida_validacion:.4f} | exactitud validación {exactitud_validacion:.4f}")
        if exactitud_validacion >= mejor_exactitud:
            mejor_exactitud = exactitud_validacion
            mejor_estado = copy.deepcopy(modelo.state_dict())
    modelo.load_state_dict(mejor_estado)
    argumentos.salida.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "estado_modelo": modelo.state_dict(),
        "clases": dataset.classes,
        "exactitud_validacion": mejor_exactitud,
        "nombre_modelo": "EfficientNet-B0 entrenado"
    }, argumentos.salida)
    print("Modelo guardado en:", argumentos.salida)
    print("Mejor exactitud de validación:", round(mejor_exactitud, 4))
    print("Tiempo total minutos:", round((time.time() - inicio) / 60, 2))


if __name__ == "__main__":
    entrenar(crear_argumentos())
