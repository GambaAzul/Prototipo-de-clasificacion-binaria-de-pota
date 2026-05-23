import math
from collections import defaultdict


def destino_para_clase(clase):
    if clase == "buen_estado":
        return "exportacion"
    if clase == "mal_estado":
        return "mercado_descarte"
    return "incidencia"


def matriz_confusion(registros, campo_prediccion, campo_referencia="gold_standard"):
    vp = vn = fp = fn = 0
    for registro in registros:
        prediccion = registro.get(campo_prediccion)
        referencia = registro.get(campo_referencia)
        if prediccion not in ["buen_estado", "mal_estado"] or referencia not in ["buen_estado", "mal_estado"]:
            continue
        if referencia == "mal_estado" and prediccion == "mal_estado":
            vp += 1
        elif referencia == "buen_estado" and prediccion == "buen_estado":
            vn += 1
        elif referencia == "buen_estado" and prediccion == "mal_estado":
            fp += 1
        elif referencia == "mal_estado" and prediccion == "buen_estado":
            fn += 1
    return {"vp": vp, "vn": vn, "fp": fp, "fn": fn}


def calcular_metricas(matriz):
    vp = matriz["vp"]
    vn = matriz["vn"]
    fp = matriz["fp"]
    fn = matriz["fn"]
    total = vp + vn + fp + fn
    accuracy = (vp + vn) / total if total else 0
    precision = vp / (vp + fp) if (vp + fp) else 0
    recall = vp / (vp + fn) if (vp + fn) else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0
    error = (fp + fn) / total if total else 0
    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tasa_error": round(error, 4),
        "total": total
    }


def resumen_conteos(registros):
    buenos = sum(1 for r in registros if r.get("clase_final") == "buen_estado")
    malos = sum(1 for r in registros if r.get("clase_final") == "mal_estado")
    incidencias = sum(1 for r in registros if r.get("clase_final") not in ["buen_estado", "mal_estado"])
    total_validos = buenos + malos
    return {"buenos": buenos, "malos": malos, "incidencias": incidencias, "total_validos": total_validos}


def distribuir_tonelaje(toneladas, registros):
    conteos = resumen_conteos(registros)
    total_validos = conteos["total_validos"]
    if total_validos == 0:
        return {"exportacion": 0, "mercado_descarte": 0, "sin_clasificar": toneladas}
    exportacion = toneladas * conteos["buenos"] / total_validos
    mercado_descarte = toneladas * conteos["malos"] / total_validos
    return {
        "exportacion": round(exportacion, 3),
        "mercado_descarte": round(mercado_descarte, 3),
        "sin_clasificar": 0
    }


def calcular_variabilidad_error(registros, campo_prediccion):
    errores_por_lote = defaultdict(list)
    for registro in registros:
        referencia = registro.get("gold_standard")
        prediccion = registro.get(campo_prediccion)
        if referencia not in ["buen_estado", "mal_estado"] or prediccion not in ["buen_estado", "mal_estado"]:
            continue
        errores_por_lote[registro.get("jornada_id")].append(0 if prediccion == referencia else 1)
    tasas = []
    for errores in errores_por_lote.values():
        if errores:
            tasas.append(sum(errores) / len(errores))
    if len(tasas) < 2:
        return {"desviacion": 0, "lotes": len(tasas), "error_promedio": round(tasas[0], 4) if tasas else 0}
    promedio = sum(tasas) / len(tasas)
    varianza = sum((tasa - promedio) ** 2 for tasa in tasas) / (len(tasas) - 1)
    return {"desviacion": round(math.sqrt(varianza), 4), "lotes": len(tasas), "error_promedio": round(promedio, 4)}
