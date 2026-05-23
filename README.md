# Pota Vision - Taller Integrador I v15 limpio

Software web para clasificación binaria de pota en buen estado o mal estado. Esta versión está preparada para repositorio público y trabajo con registros reales. Mantiene operación por cámara/webcam, carga de imagen por unidad, carga de lote de imágenes, supervisión post análisis, dashboard, exportación y pestaña de resultados para las tablas del informe de Tesis I.

## Flujo recomendado

1. Entrar a Operación.
2. Registrar obligatoriamente: nombre de embarcación, tonelaje máximo, toneladas efectivas y fecha.
3. Usar cámara/webcam, analizar imagen por unidad o analizar lote de imágenes.
4. El sistema clasifica automáticamente cada captura.
5. Entrar a **Supervisión** para completar método manual y Gold Standard.
6. Entrar a **Dashboard** para ver métricas operativas.
7. Entrar a **Resultados** para copiar las Tablas 3, 4, 5, 6 y 7 o exportarlas a Excel.

## Instalación normal

```powershell
cd C:\pota_taller_integrador_supervision_v15_limpio
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts\inicializar_bd.py
uvicorn src.pota_api.main:app --reload --host 127.0.0.1 --port 8000
```

Abrir:

```text
http://127.0.0.1:8000
```

## Preparar dataset descargado de Roboflow

Si descargaste el dataset en formato YOLOv8 y las imágenes están en `train/images`, puedes preparar las carpetas de clasificación así:

```powershell
python scripts\preparar_dataset_roboflow_yolo.py --origen "C:\RUTA\Freshness Detection.v4i.yolov8	rain\images" --limpiar
```


## Entrenar modelo EfficientNet-B0

Instalar dependencias del modelo:

## Entrenar modelo EfficientNet-B3

Está siendo implementado de forma exitosa

```powershell
python -m pip install -r requirements_modelo.txt
```

Verificar GPU:

```powershell
python scriptserificar_gpu.py
```

Entrenar:

```powershell
python scripts\entrenar_modelo.py --epocas 10 --lote 16
```

El modelo se guardará en:

```text
datos/modelos/modelo_pota_efficientnet_b0.pth
```

Después de entrenar, reinicia Uvicorn para que el software cargue el modelo entrenado.

## Acceso desde otra red

Ejecutar el servidor y usar un túnel seguro como Cloudflare Tunnel o ngrok. Cerrar el túnel después de la presentación.

Ejemplo local:

```powershell
uvicorn src.pota_api.main:app --host 127.0.0.1 --port 8000
cloudflared tunnel --url http://127.0.0.1:8000
```

## Resultados incluidos

La pestaña **Resultados** muestra en tiempo real:

- Tabla 3: matriz de confusión del sistema frente al Gold Standard.
- Tabla 4: matriz de confusión del método manual frente al Gold Standard.
- Tabla 5: Accuracy, precisión, recall, F1-Score y tasa de error.
- Tabla 6: eficiencia operativa por lote o volumen evaluado.
- Tabla 7: variabilidad del error.
- Textos descriptivos debajo de cada tabla.
- Texto general para pegar en resultados.
- Exportación Excel de resultados.

## Modelo actual

Si existe `datos/modelos/modelo_pota_efficientnet_b0.pth`, el sistema usa EfficientNet-B0 entrenado. 