from pathlib import Path
from PIL import Image, ImageStat
import numpy as np
import time
from .rutas import MODELOS

class ClasificadorPota:
    def __init__(self):
        self.nombre_modelo = "Clasificador visual base"
        self.modelo_cargado = False
        self.detalle = "Usa rasgos de color, brillo y variación visual cuando no existe un modelo entrenado."
        self.ruta_modelo = MODELOS / "modelo_pota_efficientnet_b0.pth"
        self.modelo = None
        self.clases = ["buen_estado", "mal_estado"]
        self.dispositivo = "cpu"
        self._intentar_cargar_modelo_entrenado()

    def _intentar_cargar_modelo_entrenado(self):
        if not self.ruta_modelo.exists():
            return
        try:
            import torch
            from torchvision import models
            self.dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
            paquete = torch.load(self.ruta_modelo, map_location=self.dispositivo)
            clases = paquete.get("clases", ["buen_estado", "mal_estado"])
            modelo = models.efficientnet_b0(weights=None)
            entradas = modelo.classifier[1].in_features
            modelo.classifier[1] = torch.nn.Linear(entradas, len(clases))
            modelo.load_state_dict(paquete["estado_modelo"])
            modelo.to(self.dispositivo)
            modelo.eval()
            self.modelo = modelo
            self.clases = clases
            self.modelo_cargado = True
            self.nombre_modelo = paquete.get("nombre_modelo", "EfficientNet-B0 entrenado")
            self.detalle = "Modelo de deep learning entrenado con imágenes organizadas en buen_estado y mal_estado."
        except Exception:
            self.modelo = None
            self.modelo_cargado = False
            self.nombre_modelo = "Clasificador visual base"
            self.detalle = "Usa rasgos de color, brillo y variación visual cuando no existe un modelo entrenado."

    def _predecir_modelo_entrenado(self, ruta_imagen):
        import torch
        from torchvision import transforms
        transformacion = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])
        imagen = Image.open(ruta_imagen).convert("RGB")
        tensor = transformacion(imagen).unsqueeze(0).to(self.dispositivo)
        with torch.no_grad():
            salida = self.modelo(tensor)
            probabilidades = torch.softmax(salida, dim=1)[0]
            indice = int(torch.argmax(probabilidades).item())
            confianza = float(probabilidades[indice].item())
        return self.clases[indice], confianza

    def _predecir_visual_base(self, ruta_imagen):
        imagen = Image.open(ruta_imagen).convert("RGB").resize((224, 224))
        estadistica = ImageStat.Stat(imagen)
        promedio = estadistica.mean
        matriz = np.asarray(imagen).astype(np.float32)
        rojo = float(matriz[:, :, 0].mean())
        verde = float(matriz[:, :, 1].mean())
        azul = float(matriz[:, :, 2].mean())
        brillo = float(np.mean(matriz))
        contraste = float(np.std(matriz))
        dominante_roja = rojo - ((verde + azul) / 2)
        penalizacion = 0
        if brillo < 80:
            penalizacion += 0.25
        if dominante_roja > 8:
            penalizacion += 0.35
        if contraste > 72:
            penalizacion += 0.15
        if promedio[1] < 85 and promedio[2] < 85:
            penalizacion += 0.20
        prob_mal = min(max(0.18 + penalizacion, 0.04), 0.96)
        clase = "mal_estado" if prob_mal >= 0.50 else "buen_estado"
        confianza = prob_mal if clase == "mal_estado" else 1 - prob_mal
        return clase, confianza

    def predecir(self, ruta_imagen):
        inicio = time.perf_counter()
        if self.modelo_cargado and self.modelo is not None:
            clase, confianza = self._predecir_modelo_entrenado(ruta_imagen)
        else:
            clase, confianza = self._predecir_visual_base(ruta_imagen)
        duracion = time.perf_counter() - inicio
        return {
            "clase": clase,
            "confianza": round(float(confianza), 4),
            "duracion_segundos": round(float(duracion), 4),
            "modelo": self.nombre_modelo,
            "detalle": self.detalle
        }

clasificador = ClasificadorPota()
