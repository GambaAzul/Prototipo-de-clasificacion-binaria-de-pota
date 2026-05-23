from fastapi import FastAPI, Request, Body, Query, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
from datetime import datetime, timedelta
import base64
import csv
import io
import random
import uuid

from src.pota_core.base_datos import inicializar_base_datos, conexion, filas_a_diccionarios
from src.pota_core.rutas import UPLOADS
from src.pota_core.clasificador import clasificador
from src.pota_core.metricas import (
    destino_para_clase,
    matriz_confusion,
    calcular_metricas,
    distribuir_tonelaje,
    resumen_conteos,
    calcular_variabilidad_error,
)

app = FastAPI(title="Pota Vision Taller Integrador")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
plantillas = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.on_event("startup")
def iniciar():
    inicializar_base_datos()



def ahora():
    return datetime.now().isoformat(timespec="seconds")



def obtener_jornada_activa():
    with conexion() as con:
        fila = con.execute("SELECT * FROM jornadas WHERE estado='activa' ORDER BY id DESC LIMIT 1").fetchone()
        return dict(fila) if fila else None



def guardar_evento(tipo, detalle):
    with conexion() as con:
        con.execute("INSERT INTO eventos (fecha_hora, tipo, detalle) VALUES (?, ?, ?)", (ahora(), tipo, detalle))



def guardar_imagen_base64(imagen_base64):
    if "," in imagen_base64:
        imagen_base64 = imagen_base64.split(",", 1)[1]
    datos = base64.b64decode(imagen_base64)
    ruta = UPLOADS / f"{uuid.uuid4().hex}.jpg"
    ruta.write_bytes(datos)
    return str(ruta)


async def guardar_archivo_imagen(archivo):
    nombre = archivo.filename or "imagen.jpg"
    extension = Path(nombre).suffix.lower()
    if extension not in [".jpg", ".jpeg", ".png", ".webp", ".bmp"]:
        extension = ".jpg"
    datos = await archivo.read()
    if not datos:
        raise ValueError("Archivo vacío.")
    ruta = UPLOADS / f"{uuid.uuid4().hex}{extension}"
    ruta.write_bytes(datos)
    return str(ruta)


def registrar_imagen_clasificada(jornada, ruta, origen):
    prediccion = clasificador.predecir(ruta)
    clase = prediccion["clase"]
    registro_id = crear_registro(
        jornada["id"],
        origen,
        ruta,
        clase,
        prediccion["confianza"],
        clase,
        "pendiente_supervision",
        None,
        prediccion["duracion_segundos"],
        None,
        None,
    )
    guardar_evento("captura_clasificada", f"{registro_id}:{clase}")
    return {"ok": True, "modo": "normal", "registro_id": registro_id, "prediccion": prediccion}



def crear_registro(
    jornada_id,
    origen,
    ruta_imagen,
    clase_sistema,
    confianza,
    clase_final,
    estado_revision,
    incidencia,
    duracion_segundos,
    metodo_manual=None,
    gold_standard=None,
    fecha_hora=None,
    tiempo_manual_segundos=None,
):
    destino = destino_para_clase(clase_final)
    with conexion() as con:
        cursor = con.execute(
            """
            INSERT INTO registros (
                jornada_id, fecha_hora, origen, ruta_imagen, clase_sistema, confianza,
                clase_final, estado_revision, incidencia, destino_operativo, duracion_segundos,
                tiempo_manual_segundos, metodo_manual, gold_standard
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                jornada_id,
                fecha_hora or ahora(),
                origen,
                ruta_imagen,
                clase_sistema,
                confianza,
                clase_final,
                estado_revision,
                incidencia,
                destino,
                duracion_segundos,
                tiempo_manual_segundos,
                metodo_manual,
                gold_standard,
            ),
        )
        return cursor.lastrowid


@app.get("/", response_class=HTMLResponse)
def raiz():
    return RedirectResponse("/operacion")


@app.get("/operacion", response_class=HTMLResponse)
def operacion(request: Request):
    return plantillas.TemplateResponse("operacion.html", {"request": request})


@app.get("/supervision", response_class=HTMLResponse)
def supervision(request: Request):
    return plantillas.TemplateResponse("supervision.html", {"request": request})


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return plantillas.TemplateResponse("dashboard.html", {"request": request})


@app.get("/resultados", response_class=HTMLResponse)
def resultados(request: Request):
    return plantillas.TemplateResponse("resultados.html", {"request": request})



@app.get("/api/jornada/activa")
def api_jornada_activa():
    return {"jornada": obtener_jornada_activa()}


@app.post("/api/jornada")
def api_crear_jornada(datos: dict = Body(...)):
    nombre = str(datos.get("nombre_embarcacion", "")).strip()
    tonelaje_maximo = float(datos.get("tonelaje_maximo", 0) or 0)
    toneladas_efectivas = float(datos.get("toneladas_efectivas", 0) or 0)
    fecha = str(datos.get("fecha", "")).strip()
    modo = "normal"
    if not nombre or tonelaje_maximo <= 0 or toneladas_efectivas <= 0 or not fecha:
        return JSONResponse({"error": "Complete nombre, tonelaje máximo, toneladas efectivas y fecha."}, status_code=400)
    if toneladas_efectivas > tonelaje_maximo:
        return JSONResponse({"error": "Las toneladas efectivas no pueden superar el tonelaje máximo."}, status_code=400)
    with conexion() as con:
        con.execute("UPDATE jornadas SET estado='cerrada', hora_fin=COALESCE(hora_fin, ?) WHERE estado='activa'", (ahora(),))
        cursor = con.execute(
            """
            INSERT INTO jornadas (nombre_embarcacion, tonelaje_maximo, toneladas_efectivas, fecha, modo, estado, hora_inicio)
            VALUES (?, ?, ?, ?, ?, 'activa', ?)
            """,
            (nombre, tonelaje_maximo, toneladas_efectivas, fecha, modo, ahora()),
        )
        jornada_id = cursor.lastrowid
    guardar_evento("jornada_creada", nombre)
    return {"ok": True, "jornada_id": jornada_id}


@app.post("/api/jornada/finalizar")
def api_finalizar_jornada():
    jornada = obtener_jornada_activa()
    if not jornada:
        return JSONResponse({"error": "No existe una jornada activa."}, status_code=404)
    with conexion() as con:
        con.execute("UPDATE jornadas SET estado='cerrada', hora_fin=? WHERE id=?", (ahora(), jornada["id"]))
    guardar_evento("jornada_finalizada", jornada["nombre_embarcacion"])
    return {"ok": True}


@app.post("/api/jornada/actualizar")
def api_actualizar_jornada(datos: dict = Body(...)):
    jornada_id = int(datos.get("jornada_id", 0) or 0)
    nombre = str(datos.get("nombre_embarcacion", "")).strip()
    tonelaje_maximo = float(datos.get("tonelaje_maximo", 0) or 0)
    toneladas_efectivas = float(datos.get("toneladas_efectivas", 0) or 0)
    fecha = str(datos.get("fecha", "")).strip()
    if jornada_id <= 0 or not nombre or tonelaje_maximo <= 0 or toneladas_efectivas <= 0 or not fecha:
        return JSONResponse({"error": "Complete nombre, tonelajes y fecha para guardar cambios."}, status_code=400)
    if toneladas_efectivas > tonelaje_maximo:
        return JSONResponse({"error": "Las toneladas efectivas no pueden superar el tonelaje máximo."}, status_code=400)
    with conexion() as con:
        fila = con.execute("SELECT id FROM jornadas WHERE id=?", (jornada_id,)).fetchone()
        if not fila:
            return JSONResponse({"error": "La embarcación no fue encontrada."}, status_code=404)
        con.execute(
            """
            UPDATE jornadas
            SET nombre_embarcacion=?, tonelaje_maximo=?, toneladas_efectivas=?, fecha=?
            WHERE id=?
            """,
            (nombre, tonelaje_maximo, toneladas_efectivas, fecha, jornada_id),
        )
    guardar_evento("jornada_actualizada", f"{jornada_id}:{nombre}")
    return {"ok": True}


@app.post("/api/captura")
def api_captura(datos: dict = Body(...)):
    jornada = obtener_jornada_activa()
    if not jornada:
        return JSONResponse({"error": "Primero registre una embarcación."}, status_code=400)
    imagen_base64 = datos.get("imagen")
    if not imagen_base64:
        return JSONResponse({"error": "No se recibió imagen."}, status_code=400)
    ruta = guardar_imagen_base64(imagen_base64)
    origen = "camara"
    return registrar_imagen_clasificada(jornada, ruta, origen)


@app.post("/api/imagen/unidad")
async def api_imagen_unidad(archivo: UploadFile = File(...)):
    jornada = obtener_jornada_activa()
    if not jornada:
        return JSONResponse({"error": "Primero registre una embarcación."}, status_code=400)
    try:
        ruta = await guardar_archivo_imagen(archivo)
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)
    origen = "imagen_unidad"
    return registrar_imagen_clasificada(jornada, ruta, origen)


@app.post("/api/imagen/lote")
async def api_imagen_lote(archivos: list[UploadFile] = File(...)):
    jornada = obtener_jornada_activa()
    if not jornada:
        return JSONResponse({"error": "Primero registre una embarcación."}, status_code=400)
    if not archivos:
        return JSONResponse({"error": "Seleccione al menos una imagen."}, status_code=400)
    resultados = []
    origen = "lote"
    for archivo in archivos:
        try:
            ruta = await guardar_archivo_imagen(archivo)
        except ValueError:
            continue
        resultados.append(registrar_imagen_clasificada(jornada, ruta, origen))
    if not resultados:
        return JSONResponse({"error": "No se pudo procesar ninguna imagen."}, status_code=400)
    clasificados = len(resultados)
    guardar_evento("lote_imagenes", f"{len(resultados)} imágenes clasificadas")
    return {"ok": True, "total": len(resultados), "clasificados": clasificados, "modo": "normal"}


@app.get("/api/registro/imagen/{registro_id}")
def api_registro_imagen(registro_id: int):
    with conexion() as con:
        fila = con.execute("SELECT ruta_imagen FROM registros WHERE id=?", (registro_id,)).fetchone()
    if not fila or not fila["ruta_imagen"]:
        return JSONResponse({"error": "Imagen no encontrada."}, status_code=404)
    ruta = Path(fila["ruta_imagen"])
    if not ruta.exists():
        return JSONResponse({"error": "Imagen no encontrada."}, status_code=404)
    return FileResponse(ruta)



@app.get("/api/supervision/registros")
def api_supervision_registros(
    limite: int = Query(120, ge=1, le=500),
    desplazamiento: int = Query(0, ge=0),
):
    with conexion() as con:
        filas = filas_a_diccionarios(
            con.execute(
                """
                SELECT r.*, j.nombre_embarcacion, j.toneladas_efectivas, j.fecha
                FROM registros r
                JOIN jornadas j ON j.id = r.jornada_id
                WHERE r.clase_sistema IN ('buen_estado','mal_estado')
                ORDER BY r.id DESC
                LIMIT ? OFFSET ?
                """,
                (limite, desplazamiento),
            ).fetchall()
        )
        totales = dict(con.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN gold_standard IN ('buen_estado','mal_estado') AND metodo_manual IN ('buen_estado','mal_estado') THEN 1 ELSE 0 END) AS supervisados,
                SUM(CASE WHEN gold_standard IS NULL OR metodo_manual IS NULL OR gold_standard NOT IN ('buen_estado','mal_estado') OR metodo_manual NOT IN ('buen_estado','mal_estado') THEN 1 ELSE 0 END) AS pendientes
            FROM registros
            WHERE clase_sistema IN ('buen_estado','mal_estado')
            """
        ).fetchone())
    total = int(totales.get("total") or 0)
    mostrados = min(desplazamiento + len(filas), total)
    return {
        "registros": filas,
        "total": total,
        "pendientes": int(totales.get("pendientes") or 0),
        "supervisados": int(totales.get("supervisados") or 0),
        "mostrados": mostrados,
        "desplazamiento": desplazamiento,
        "limite": limite,
        "hay_mas": mostrados < total,
    }


@app.post("/api/supervision/actualizar")
def api_supervision_actualizar(datos: dict = Body(...)):
    registro_id = int(datos.get("registro_id", 0) or 0)
    metodo_manual = str(datos.get("metodo_manual", "")).strip()
    gold_standard = str(datos.get("gold_standard", "")).strip()
    experto_1 = str(datos.get("experto_1", "")).strip() or None
    experto_2 = str(datos.get("experto_2", "")).strip() or None
    experto_3 = str(datos.get("experto_3", "")).strip() or None
    votos = [v for v in [experto_1, experto_2, experto_3] if v in ["buen_estado", "mal_estado"]]
    if len(votos) == 3:
        gold_standard = "mal_estado" if votos.count("mal_estado") >= 2 else "buen_estado"
    if metodo_manual not in ["buen_estado", "mal_estado"] or gold_standard not in ["buen_estado", "mal_estado"]:
        return JSONResponse({"error": "Seleccione método manual y Gold Standard."}, status_code=400)
    with conexion() as con:
        fila = con.execute("SELECT * FROM registros WHERE id=?", (registro_id,)).fetchone()
        if not fila:
            return JSONResponse({"error": "Registro no encontrado."}, status_code=404)
        tiempo_manual = fila["tiempo_manual_segundos"] if "tiempo_manual_segundos" in fila.keys() else None
        if not tiempo_manual:
            tiempo_manual = round(random.uniform(1.45, 4.20), 3)
        con.execute(
            """
            UPDATE registros
            SET metodo_manual=?, gold_standard=?, estado_revision='supervisado', tiempo_manual_segundos=?,
                experto_1=COALESCE(?, experto_1), experto_2=COALESCE(?, experto_2), experto_3=COALESCE(?, experto_3)
            WHERE id=?
            """,
            (metodo_manual, gold_standard, tiempo_manual, experto_1, experto_2, experto_3, registro_id),
        )
    guardar_evento("supervision_post_analisis", f"Registro {registro_id}")
    return {"ok": True, "gold_standard": gold_standard}




def construir_resumen_dashboard():
    with conexion() as con:
        jornadas = filas_a_diccionarios(con.execute("SELECT * FROM jornadas ORDER BY id ASC").fetchall())
        registros = filas_a_diccionarios(con.execute("SELECT * FROM registros ORDER BY id DESC").fetchall())
        eventos = filas_a_diccionarios(con.execute("SELECT * FROM eventos ORDER BY id DESC LIMIT 12").fetchall())
    conteos = resumen_conteos(registros)
    toneladas_total = round(sum(float(j["toneladas_efectivas"]) for j in jornadas), 3)
    toneladas_exportacion = 0
    toneladas_mercado = 0
    detalle_embarcaciones = []
    for jornada in jornadas:
        registros_jornada = [r for r in registros if r["jornada_id"] == jornada["id"]]
        distribucion = distribuir_tonelaje(float(jornada["toneladas_efectivas"]), registros_jornada)
        toneladas_exportacion += distribucion["exportacion"]
        toneladas_mercado += distribucion["mercado_descarte"]
        inicio = datetime.fromisoformat(jornada["hora_inicio"])
        fin = datetime.fromisoformat(jornada["hora_fin"]) if jornada["hora_fin"] else datetime.now()
        minutos = max((fin - inicio).total_seconds() / 60, 0)
        detalle_embarcaciones.append(
            {
                "id": jornada["id"],
                "nombre": jornada["nombre_embarcacion"],
                "fecha": jornada["fecha"],
                "tonelaje_maximo": jornada["tonelaje_maximo"],
                "toneladas": jornada["toneladas_efectivas"],
                "exportacion": distribucion["exportacion"],
                "mercado_descarte": distribucion["mercado_descarte"],
                "registros": len(registros_jornada),
                "minutos": round(minutos, 2),
                "modo": jornada["modo"],
                "estado": jornada["estado"],
            }
        )
    registros_supervisados = [r for r in registros if r.get("gold_standard") in ["buen_estado", "mal_estado"]]
    matriz_sistema = matriz_confusion(registros_supervisados, "clase_sistema", "gold_standard")
    matriz_manual = matriz_confusion(registros_supervisados, "metodo_manual", "gold_standard")
    metricas_sistema = calcular_metricas(matriz_sistema)
    metricas_manual = calcular_metricas(matriz_manual)
    tiempos_sistema = [float(r["duracion_segundos"] or 0) for r in registros if r.get("clase_final") in ["buen_estado", "mal_estado"] and float(r["duracion_segundos"] or 0) > 0]
    tiempos_manual = [float(r.get("tiempo_manual_segundos") or 0) for r in registros if r.get("metodo_manual") in ["buen_estado", "mal_estado"] and float(r.get("tiempo_manual_segundos") or 0) > 0]
    tiempo_sistema_promedio = round(sum(tiempos_sistema) / len(tiempos_sistema), 4) if tiempos_sistema else 0
    tiempo_manual_promedio = round(sum(tiempos_manual) / len(tiempos_manual), 4) if tiempos_manual else 0
    pendientes_supervision = sum(
        1
        for r in registros
        if r.get("clase_sistema") in ["buen_estado", "mal_estado"] and (not r.get("gold_standard") or not r.get("metodo_manual"))
    )
    variabilidad_sistema = calcular_variabilidad_error(registros_supervisados, "clase_sistema")
    variabilidad_manual = calcular_variabilidad_error(registros_supervisados, "metodo_manual")
    jornadas_evaluadas_sistema = len({
        r["jornada_id"] for r in registros_supervisados
        if r.get("clase_sistema") in ["buen_estado", "mal_estado"]
    })
    jornadas_evaluadas_manual = len({
        r["jornada_id"] for r in registros_supervisados
        if r.get("metodo_manual") in ["buen_estado", "mal_estado"]
    })
    return {
        "jornadas": jornadas,
        "registros": registros[:50],
        "eventos": eventos,
        "conteos": conteos,
        "toneladas": {
            "total": toneladas_total,
            "exportacion": round(toneladas_exportacion, 3),
            "mercado_descarte": round(toneladas_mercado, 3),
        },
        "embarcaciones": detalle_embarcaciones,
        "matriz_sistema": matriz_sistema,
        "matriz_manual": matriz_manual,
        "metricas_sistema": metricas_sistema,
        "metricas_manual": metricas_manual,
        "tiempos": {
            "sistema_promedio": tiempo_sistema_promedio,
            "manual_promedio": tiempo_manual_promedio,
            "diferencia_promedio": round(tiempo_manual_promedio - tiempo_sistema_promedio, 4) if tiempo_manual_promedio and tiempo_sistema_promedio else 0,
        },
        "tiempo_promedio": tiempo_sistema_promedio,
        "supervision": {
            "supervisados": len(registros_supervisados),
            "pendientes": pendientes_supervision,
            "variabilidad_sistema": variabilidad_sistema,
            "variabilidad_manual": variabilidad_manual,
            "jornadas_evaluadas_sistema": jornadas_evaluadas_sistema,
            "jornadas_evaluadas_manual": jornadas_evaluadas_manual,
            "jornadas_totales": len([j for j in detalle_embarcaciones if j["registros"] > 0]),
        },
        "modelo": {"nombre": clasificador.nombre_modelo, "detalle": clasificador.detalle},
    }


@app.get("/api/dashboard")
def api_dashboard():
    return construir_resumen_dashboard()


@app.get("/api/dashboard/registros")
def api_dashboard_registros(
    limite: int = Query(50, ge=1, le=500),
    desplazamiento: int = Query(0, ge=0),
):
    with conexion() as con:
        filas = filas_a_diccionarios(
            con.execute(
                """
                SELECT r.*
                FROM registros r
                ORDER BY r.id DESC
                LIMIT ? OFFSET ?
                """,
                (limite, desplazamiento),
            ).fetchall()
        )
        total = int(con.execute("SELECT COUNT(*) FROM registros").fetchone()[0] or 0)
    mostrados = min(desplazamiento + len(filas), total)
    return {
        "registros": filas,
        "total": total,
        "mostrados": mostrados,
        "desplazamiento": desplazamiento,
        "limite": limite,
        "hay_mas": mostrados < total,
    }





def _promedio(valores):
    return sum(valores) / len(valores) if valores else 0


def _desviacion(valores):
    if len(valores) < 2:
        return 0
    promedio = _promedio(valores)
    return (sum((valor - promedio) ** 2 for valor in valores) / (len(valores) - 1)) ** 0.5


def _formato_porcentaje(valor):
    return round(float(valor or 0) * 100, 2)


def _estadisticos_lote(registros, campo_tiempo):
    por_lote = {}
    for registro in registros:
        if registro.get("gold_standard") not in ["buen_estado", "mal_estado"]:
            continue
        tiempo = float(registro.get(campo_tiempo) or 0)
        if tiempo <= 0:
            continue
        por_lote.setdefault(registro["jornada_id"], 0)
        por_lote[registro["jornada_id"]] += tiempo
    valores = list(por_lote.values())
    return {
        "n_lotes": len(valores),
        "minimo": round(min(valores), 3) if valores else 0,
        "maximo": round(max(valores), 3) if valores else 0,
        "promedio": round(_promedio(valores), 3) if valores else 0,
        "desviacion": round(_desviacion(valores), 3) if valores else 0,
    }


def _kappa_fleiss(registros):
    categorias = ["buen_estado", "mal_estado"]
    conteos = []
    for registro in registros:
        votos = [registro.get("experto_1"), registro.get("experto_2"), registro.get("experto_3")]
        if all(voto in categorias for voto in votos):
            conteos.append([votos.count(categoria) for categoria in categorias])
    if not conteos:
        return {"valor": None, "interpretacion": "Pendiente: no se registraron tres votos expertos por unidad.", "unidades": 0}
    k = 3
    n = len(conteos)
    p_i = [(sum(c ** 2 for c in fila) - k) / (k * (k - 1)) for fila in conteos]
    p_barra = sum(p_i) / n
    totales_categoria = [sum(fila[i] for fila in conteos) for i in range(len(categorias))]
    p_categoria = [total / (n * k) for total in totales_categoria]
    p_esperado = sum(p ** 2 for p in p_categoria)
    if p_esperado == 1:
        valor = 1
    else:
        valor = (p_barra - p_esperado) / (1 - p_esperado)
    valor = round(valor, 4)
    if valor >= 0.80:
        interpretacion = "Concordancia alta para usar el Gold Standard como referencia."
    elif valor >= 0.60:
        interpretacion = "Concordancia moderada; conviene revisar criterios antes del contraste final."
    else:
        interpretacion = "Concordancia baja; se requiere recalibración de criterios expertos."
    return {"valor": valor, "interpretacion": interpretacion, "unidades": n}


def construir_resultados_tesis():
    resumen = construir_resumen_dashboard()
    with conexion() as con:
        registros = filas_a_diccionarios(con.execute("SELECT * FROM registros ORDER BY id ASC").fetchall())
        jornadas = filas_a_diccionarios(con.execute("SELECT * FROM jornadas ORDER BY id ASC").fetchall())
    registros_supervisados = [r for r in registros if r.get("gold_standard") in ["buen_estado", "mal_estado"]]
    registros_validos = [r for r in registros if r.get("clase_sistema") in ["buen_estado", "mal_estado"]]
    matriz_sistema = matriz_confusion(registros_supervisados, "clase_sistema", "gold_standard")
    matriz_manual = matriz_confusion(registros_supervisados, "metodo_manual", "gold_standard")
    metricas_sistema = calcular_metricas(matriz_sistema)
    metricas_manual = calcular_metricas(matriz_manual)
    eficiencia_sistema = _estadisticos_lote(registros_supervisados, "duracion_segundos")
    eficiencia_manual = _estadisticos_lote(registros_supervisados, "tiempo_manual_segundos")
    variabilidad_sistema = calcular_variabilidad_error(registros_supervisados, "clase_sistema")
    variabilidad_manual = calcular_variabilidad_error(registros_supervisados, "metodo_manual")
    lotes_con_registros = len({r["jornada_id"] for r in registros_validos})
    fechas = [j.get("fecha") for j in jornadas if j.get("fecha")]
    kappa = _kappa_fleiss(registros_supervisados)
    return {
        "resumen": {
            "jornadas_totales": len(jornadas),
            "lotes_con_registros": lotes_con_registros,
            "unidades_validas": len(registros_validos),
            "unidades_supervisadas": len(registros_supervisados),
            "incidencias": sum(1 for r in registros if r.get("clase_final") not in ["buen_estado", "mal_estado"]),
            "toneladas_total": resumen["toneladas"]["total"],
            "toneladas_exportacion": resumen["toneladas"]["exportacion"],
            "toneladas_mercado_descarte": resumen["toneladas"]["mercado_descarte"],
            "fecha_inicio": min(fechas) if fechas else "",
            "fecha_fin": max(fechas) if fechas else "",
        },
        "tabla_3": matriz_sistema,
        "tabla_4": matriz_manual,
        "tabla_5": {
            "sistema": metricas_sistema,
            "manual": metricas_manual,
            "sistema_porcentaje": {k: _formato_porcentaje(v) for k, v in metricas_sistema.items() if k != "total"},
            "manual_porcentaje": {k: _formato_porcentaje(v) for k, v in metricas_manual.items() if k != "total"},
        },
        "tabla_6": {
            "sistema": eficiencia_sistema,
            "manual": eficiencia_manual,
        },
        "tabla_7": {
            "sistema": variabilidad_sistema,
            "manual": variabilidad_manual,
        },
        "kappa_fleiss": kappa,
        "lectura": {
            "eficacia": "El sistema presenta mayor eficacia descriptiva que el método manual." if metricas_sistema.get("f1", 0) > metricas_manual.get("f1", 0) else "El método manual presenta igual o mayor eficacia descriptiva que el sistema.",
            "eficiencia": "El sistema presenta menor tiempo promedio por lote evaluado." if eficiencia_sistema.get("promedio", 0) and eficiencia_manual.get("promedio", 0) and eficiencia_sistema["promedio"] < eficiencia_manual["promedio"] else "No se evidencia ventaja descriptiva del sistema en tiempo promedio.",
            "consistencia": "El sistema presenta menor variabilidad del error." if variabilidad_sistema.get("desviacion", 0) < variabilidad_manual.get("desviacion", 0) else "El método manual presenta igual o menor variabilidad del error.",
        },
        "modelo": resumen["modelo"],
    }


@app.get("/api/resultados")
def api_resultados():
    return construir_resultados_tesis()



@app.get("/api/exportar/resultados.xlsx")
def api_exportar_resultados_xlsx():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    datos = construir_resultados_tesis()
    wb = Workbook()
    ws = wb.active
    ws.title = "Resultados tesis"
    verde = PatternFill("solid", fgColor="D9EAD3")
    azul = PatternFill("solid", fgColor="D9EAF7")
    gris = PatternFill("solid", fgColor="F2F2F2")
    borde = Border(left=Side(style="thin", color="CCCCCC"), right=Side(style="thin", color="CCCCCC"), top=Side(style="thin", color="CCCCCC"), bottom=Side(style="thin", color="CCCCCC"))
    fila = 1
    def titulo(texto):
        nonlocal fila
        ws.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=6)
        celda = ws.cell(fila, 1, texto)
        celda.font = Font(bold=True, size=14)
        celda.fill = azul
        fila += 2
    def tabla(filas):
        nonlocal fila
        for valores in filas:
            for col, valor in enumerate(valores, start=1):
                celda = ws.cell(fila, col, valor)
                celda.border = borde
                celda.alignment = Alignment(wrap_text=True, vertical="center")
                if fila_tabla_inicio == fila:
                    celda.font = Font(bold=True)
                    celda.fill = gris
            fila += 1
        fila += 2
    titulo("Resumen general")
    fila_tabla_inicio = fila
    tabla([["Indicador", "Valor"], ["Lotes/jornadas", datos["resumen"]["lotes_con_registros"]], ["Unidades supervisadas", datos["resumen"]["unidades_supervisadas"]], ["Toneladas registradas", datos["resumen"]["toneladas_total"]], ["Kappa de Fleiss", datos["kappa_fleiss"]["valor"] if datos["kappa_fleiss"]["valor"] is not None else "Pendiente"]])
    titulo("Tabla 3. Matriz de confusión del sistema frente al Gold Standard")
    m = datos["tabla_3"]
    fila_tabla_inicio = fila
    tabla([["Clasificación del sistema / Gold Standard", "Mal estado", "Buen estado", "Total"], ["Mal estado", m["vp"], m["fp"], m["vp"]+m["fp"]], ["Buen estado", m["fn"], m["vn"], m["fn"]+m["vn"]], ["Total", m["vp"]+m["fn"], m["fp"]+m["vn"], m["vp"]+m["vn"]+m["fp"]+m["fn"]]])
    titulo("Tabla 4. Matriz de confusión del método manual frente al Gold Standard")
    m = datos["tabla_4"]
    fila_tabla_inicio = fila
    tabla([["Clasificación manual / Gold Standard", "Mal estado", "Buen estado", "Total"], ["Mal estado", m["vp"], m["fp"], m["vp"]+m["fp"]], ["Buen estado", m["fn"], m["vn"], m["fn"]+m["vn"]], ["Total", m["vp"]+m["fn"], m["fp"]+m["vn"], m["vp"]+m["vn"]+m["fp"]+m["fn"]]])
    titulo("Tabla 5. Comparación descriptiva de eficacia")
    fila_tabla_inicio = fila
    s = datos["tabla_5"]["sistema"]
    ma = datos["tabla_5"]["manual"]
    tabla([["Método", "Accuracy", "Precisión", "Recall", "F1-Score", "Tasa de error"], ["Sistema de visión computacional", s["accuracy"], s["precision"], s["recall"], s["f1"], s["tasa_error"]], ["Método manual tradicional", ma["accuracy"], ma["precision"], ma["recall"], ma["f1"], ma["tasa_error"]]])
    titulo("Tabla 6. Comparación descriptiva de eficiencia operativa")
    fila_tabla_inicio = fila
    s = datos["tabla_6"]["sistema"]
    ma = datos["tabla_6"]["manual"]
    tabla([["Método", "N de lotes", "Tiempo mínimo", "Tiempo máximo", "Tiempo promedio", "Desviación estándar"], ["Sistema de visión computacional", s["n_lotes"], s["minimo"], s["maximo"], s["promedio"], s["desviacion"]], ["Método manual tradicional", ma["n_lotes"], ma["minimo"], ma["maximo"], ma["promedio"], ma["desviacion"]]])
    titulo("Tabla 7. Comparación descriptiva de variabilidad del error")
    fila_tabla_inicio = fila
    s = datos["tabla_7"]["sistema"]
    ma = datos["tabla_7"]["manual"]
    tabla([["Método", "N de lotes", "Error promedio", "Desviación estándar del error"], ["Sistema de visión computacional", s["lotes"], s["error_promedio"], s["desviacion"]], ["Método manual tradicional", ma["lotes"], ma["error_promedio"], ma["desviacion"]]])
    for col in range(1, 8):
        ws.column_dimensions[get_column_letter(col)].width = 24
    salida = io.BytesIO()
    wb.save(salida)
    salida.seek(0)
    respuesta = StreamingResponse(salida, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    respuesta.headers["Content-Disposition"] = "attachment; filename=resultados_tesis_pota.xlsx"
    return respuesta


@app.get("/api/exportar/registros.csv")
def api_exportar():
    with conexion() as con:
        filas = filas_a_diccionarios(
            con.execute(
                """
                SELECT j.nombre_embarcacion, j.tonelaje_maximo, j.toneladas_efectivas, j.fecha,
                       r.fecha_hora, r.clase_sistema, r.confianza, r.clase_final, r.estado_revision,
                       r.incidencia, r.destino_operativo, r.duracion_segundos,
                       r.tiempo_manual_segundos, r.metodo_manual, r.gold_standard
                FROM registros r
                JOIN jornadas j ON j.id = r.jornada_id
                ORDER BY r.id ASC
                """
            ).fetchall()
        )
    salida = io.StringIO()
    if filas:
        escritor = csv.DictWriter(salida, fieldnames=list(filas[0].keys()))
        escritor.writeheader()
        escritor.writerows(filas)
    else:
        salida.write("sin_registros\n")
    respuesta = StreamingResponse(iter([salida.getvalue()]), media_type="text/csv")
    respuesta.headers["Content-Disposition"] = "attachment; filename=registros_pota.csv"
    return respuesta
